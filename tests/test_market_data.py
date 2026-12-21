from datetime import date

import pandas as pd
import pytest

from portfolio_sim.data import yahoo
from portfolio_sim.data.schemas import RetrievalRequest
from portfolio_sim.data.validation import audit_history


def yahoo_fixture() -> pd.DataFrame:
    index = pd.DatetimeIndex(
        ["2020-01-02 00:00:00", "2020-01-03 00:00:00"],
        tz="America/New_York",
    )
    return pd.DataFrame(
        {
            "Open": [100.0, 101.0],
            "High": [102.0, 103.0],
            "Low": [99.0, 100.0],
            "Close": [101.0, 102.0],
            "Adj Close": [100.5, 101.5],
            "Volume": [1000, 1200],
            "Dividends": [0.0, 0.5],
            "Stock Splits": [0.0, 2.0],
        },
        index=index,
    )


def test_retrieval_request_normalizes_tickers_and_rejects_duplicates() -> None:
    request = RetrievalRequest(
        tickers=(" spy ", "agg"),
        start=date(2020, 1, 1),
    )
    assert request.tickers == ("SPY", "AGG")

    with pytest.raises(ValueError, match="duplicates"):
        RetrievalRequest(tickers=("SPY", "spy"), start=date(2020, 1, 1))


def test_yahoo_normalization_preserves_session_date_and_corporate_actions() -> None:
    bars, distributions, splits = yahoo.normalize_yahoo_history(
        yahoo_fixture(), "spy", "snapshot-1"
    )

    assert bars["session_date"].tolist() == [
        pd.Timestamp("2020-01-02"),
        pd.Timestamp("2020-01-03"),
    ]
    assert bars.loc[0, "close"] == 101.0
    assert bars.loc[0, "adj_close"] == 100.5
    assert distributions[["ex_date", "amount"]].iloc[0].tolist() == [
        pd.Timestamp("2020-01-03"),
        0.5,
    ]
    assert splits[["effective_date", "split_ratio"]].iloc[0].tolist() == [
        pd.Timestamp("2020-01-03"),
        2.0,
    ]


def test_yahoo_normalization_rejects_duplicate_session_dates() -> None:
    frame = yahoo_fixture()
    frame.index = pd.DatetimeIndex(
        ["2020-01-02 10:00", "2020-01-02 15:00"],
        tz="America/New_York",
    )

    with pytest.raises(ValueError, match="duplicate session dates"):
        yahoo.normalize_yahoo_history(frame, "SPY", "snapshot-1")


def test_audit_reports_invalid_ohlc_and_expected_session_gap() -> None:
    frame = yahoo_fixture().copy()
    frame.index = pd.DatetimeIndex(
        ["2020-01-02", "2020-01-06"], tz="America/New_York"
    )
    frame.loc[frame.index[0], "High"] = 98.0
    expected = pd.date_range("2020-01-02", "2020-01-06", freq="B")

    result = audit_history(frame, "spy", expected_sessions=expected)

    assert result["invalid_ohlc_rows"] == 1
    assert result["missing_expected_sessions"] == 1
    assert result["missing_expected_session_dates"] == "2020-01-03"
    assert result["dividend_events"] == 1
    assert result["split_events"] == 1


def test_audit_does_not_count_weekends_as_missing_sessions() -> None:
    frame = yahoo_fixture()
    expected = pd.date_range("2020-01-02", "2020-01-03", freq="B")

    result = audit_history(frame, "SPY", expected_sessions=expected)

    assert result["missing_expected_sessions"] == 0


def test_yahoo_provider_writes_raw_snapshot_without_network(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(yahoo, "_download_one", lambda ticker, start, end: yahoo_fixture())

    bundles = yahoo.YahooFinanceProvider(
        raw_directory=tmp_path,
        normalized_directory=tmp_path / "normalized",
    ).fetch_daily(("SPY",), date(2020, 1, 1))

    assert set(bundles) == {"SPY"}
    bundle = bundles["SPY"]
    assert bundle.snapshot.provider == "yahoo"
    assert bundle.snapshot.status == "success"
    assert len(bundle.snapshot.source_hashes["SPY"]) == 64
    assert len(list((tmp_path / "snapshots").glob("SPY_*.csv"))) == 1
    assert len(list((tmp_path / "snapshots").glob("snapshot_*.json"))) == 1
    assert (tmp_path / "SPY.csv").exists()
    parquet_files = list((tmp_path / "normalized").rglob("*.parquet"))
    assert len(parquet_files) == 3



def test_audit_directory_preserves_local_dates_across_dst_offsets(tmp_path) -> None:
    csv_path = tmp_path / "SPY.csv"
    csv_path.write_text(
        "Date,Open,High,Low,Close,Adj Close,Volume,Dividends,Stock Splits\\n"
        "2020-03-06 00:00:00-05:00,100,102,99,101,100.5,1000,0,0\\n"
        "2020-03-09 00:00:00-04:00,101,103,100,102,101.5,1200,0,0\\n",
        encoding="utf-8",
    )

    from portfolio_sim.data.validation import audit_directory

    report = audit_directory(tmp_path, calendar_name="XNYS")

    assert report.loc[0, "first_date"] == "2020-03-06"
    assert report.loc[0, "last_date"] == "2020-03-09"
    assert report.loc[0, "missing_expected_sessions"] == 0
