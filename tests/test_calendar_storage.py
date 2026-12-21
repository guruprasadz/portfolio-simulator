from datetime import date

import pandas as pd

from portfolio_sim.data.calendar import expected_sessions
from portfolio_sim.data.schemas import MarketDataBundle, RetrievalRequest, RetrievalSnapshot
from portfolio_sim.data.storage import persist_bundle


def test_xnys_calendar_excludes_weekends_and_market_holidays() -> None:
    sessions = expected_sessions("2020-01-17", "2020-01-21", "XNYS")
    assert sessions.tolist() == [
        pd.Timestamp("2020-01-17"),
        pd.Timestamp("2020-01-21"),
    ]


def test_xnys_calendar_supports_historical_dates_before_default_range() -> None:
    sessions = expected_sessions("2006-01-03", "2006-01-10", "XNYS")
    assert sessions.tolist() == [
        pd.Timestamp("2006-01-03"),
        pd.Timestamp("2006-01-04"),
        pd.Timestamp("2006-01-05"),
        pd.Timestamp("2006-01-06"),
        pd.Timestamp("2006-01-09"),
        pd.Timestamp("2006-01-10"),
    ]


def test_parquet_persistence_round_trips_each_dataset(tmp_path) -> None:
    request = RetrievalRequest(tickers=("SPY",), start=date(2020, 1, 1))
    snapshot = RetrievalSnapshot.create(
        request=request,
        provider="test",
        adapter_version="test",
        source_hashes={"SPY": "abc"},
    )
    bars = pd.DataFrame(
        {
            "ticker": ["SPY"],
            "session_date": [pd.Timestamp("2020-01-02")],
            "close": [100.0],
        }
    )
    distributions = pd.DataFrame(
        columns=["ticker", "ex_date", "amount", "currency", "provider", "snapshot_id"]
    )
    splits = pd.DataFrame(
        columns=["ticker", "effective_date", "split_ratio", "provider", "snapshot_id"]
    )
    bundle = MarketDataBundle(bars, distributions, splits, snapshot)

    paths = persist_bundle(bundle, "SPY", tmp_path)
    restored = pd.read_parquet(paths["bars"], engine="pyarrow")

    pd.testing.assert_frame_equal(restored, bars)
    assert paths["distributions"].exists()
    assert paths["splits"].exists()
    assert paths["metadata"].exists()
    assert paths["metadata"].read_text(encoding="utf-8").find(snapshot.snapshot_id) >= 0
