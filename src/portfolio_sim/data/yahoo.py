"""Yahoo Finance adapter for daily ETF history.

Yahoo access is unofficial through yfinance. This adapter preserves the
provider-shaped response separately and emits normalized records for research.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd

from portfolio_sim.data.schemas import (
    MarketDataBundle,
    RetrievalRequest,
    RetrievalSnapshot,
)
from portfolio_sim.data.storage import persist_bundle

ADAPTER_VERSION = "1"
PROVIDER_NAME = "yahoo"


def _session_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Convert provider timestamps to naive exchange-session dates.

    For aware values, preserve their local calendar date rather than converting
    to UTC first. Naive values are treated as already being session labels.
    """
    if index.tz is not None:
        dates = index.tz_localize(None).normalize()
    else:
        dates = index.normalize()
    return pd.DatetimeIndex(dates, name="session_date")


def normalize_yahoo_history(
    frame: pd.DataFrame,
    ticker: str,
    snapshot_id: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Map one Yahoo history frame to bars, distribution and split tables."""
    if frame.empty:
        raise ValueError(f"No Yahoo Finance history returned for {ticker}")

    source = frame.copy()
    if isinstance(source.columns, pd.MultiIndex):
        raise TypeError(
            f"Unexpected multi-level columns for single-ticker response: {ticker}"
        )
    source.index = _session_dates(pd.DatetimeIndex(source.index))
    source = source.sort_index()

    if source.index.has_duplicates:
        raise ValueError(f"Yahoo returned duplicate session dates for {ticker}")

    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in required if column not in source.columns]
    if missing:
        raise ValueError(f"Yahoo response for {ticker} is missing columns: {missing}")

    bars = pd.DataFrame(index=source.index)
    bars["ticker"] = ticker.upper()
    bars["session_date"] = source.index
    for column in ["Open", "High", "Low", "Close", "Adj Close", "Volume"]:
        normalized_name = column.lower().replace(" ", "_")
        if column in source.columns:
            bars[normalized_name] = source[column]
        elif column == "Adj Close":
            bars[normalized_name] = pd.Series(
                float("nan"), index=source.index, dtype="float64"
            )
        else:
            bars[normalized_name] = source[column]
    bars["currency"] = "USD"
    bars["exchange"] = pd.Series(
        [None] * len(source), index=source.index, dtype="string"
    )
    bars["provider"] = PROVIDER_NAME
    bars["snapshot_id"] = snapshot_id
    bars = bars.reset_index(drop=True)

    dividend_values = source.get("Dividends", pd.Series(0.0, index=source.index))
    distributions = pd.DataFrame(
        {
            "ticker": ticker.upper(),
            "ex_date": source.index,
            "amount": pd.to_numeric(dividend_values, errors="coerce").to_numpy(),
            "currency": "USD",
            "provider": PROVIDER_NAME,
            "snapshot_id": snapshot_id,
        }
    )
    distributions = distributions.loc[
        distributions["amount"].fillna(0) != 0
    ].reset_index(drop=True)

    split_values = source.get("Stock Splits", pd.Series(0.0, index=source.index))
    splits = pd.DataFrame(
        {
            "ticker": ticker.upper(),
            "effective_date": source.index,
            "split_ratio": pd.to_numeric(split_values, errors="coerce").to_numpy(),
            "provider": PROVIDER_NAME,
            "snapshot_id": snapshot_id,
        }
    )
    splits = splits.loc[splits["split_ratio"].fillna(0) != 0].reset_index(drop=True)
    return bars, distributions, splits


def _download_one(ticker: str, start: date, end: date | None) -> pd.DataFrame:
    """Perform the network request; kept separate to make adapter tests offline."""
    try:
        import yfinance as yf
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError("Install the project dependencies to use Yahoo Finance") from exc

    return yf.Ticker(ticker).history(
        start=start.isoformat(),
        end=end.isoformat() if end else None,
        interval="1d",
        auto_adjust=False,
        actions=True,
        repair=False,
        keepna=True,
    )


class YahooFinanceProvider:
    """Daily-history provider using yfinance as an unofficial Yahoo interface."""

    provider_name = PROVIDER_NAME

    def __init__(
        self,
        raw_directory: str | Path = "data/raw",
        normalized_directory: str | Path | None = None,
    ) -> None:
        self.raw_directory = Path(raw_directory)
        self.normalized_directory = (
            Path(normalized_directory)
            if normalized_directory is not None
            else self.raw_directory.parent / "normalized"
        )

    def fetch_daily(
        self,
        tickers: tuple[str, ...],
        start: date,
        end: date | None = None,
    ) -> dict[str, MarketDataBundle]:
        request = RetrievalRequest(tickers=tickers, start=start, end=end)
        self.raw_directory.mkdir(parents=True, exist_ok=True)
        snapshot_directory = self.raw_directory / "snapshots"
        snapshot_directory.mkdir(parents=True, exist_ok=True)
        downloaded: dict[str, pd.DataFrame] = {}
        hashes: dict[str, str] = {}

        for ticker in request.tickers:
            frame = _download_one(ticker, request.start, request.end)
            if frame.empty:
                raise RuntimeError(f"No Yahoo Finance history returned for {ticker}")
            raw_path = snapshot_directory / (
                f"{ticker}_{pd.Timestamp.now(tz='UTC'):%Y%m%dT%H%M%S%fZ}.csv"
            )
            frame.to_csv(raw_path, index=True)
            hashes[ticker] = hashlib.sha256(raw_path.read_bytes()).hexdigest()
            downloaded[ticker] = frame
            # Keep the existing CLI's latest-file convention during migration.
            frame.index.name = "Date"
            frame.to_csv(self.raw_directory / f"{ticker}.csv", index=True)

        snapshot = RetrievalSnapshot.create(
            request=request,
            provider=self.provider_name,
            adapter_version=ADAPTER_VERSION,
            source_hashes=hashes,
        )
        bundles: dict[str, MarketDataBundle] = {}
        for ticker, frame in downloaded.items():
            bars, distributions, splits = normalize_yahoo_history(
                frame, ticker, snapshot.snapshot_id
            )
            bundle = MarketDataBundle(
                bars=bars,
                distributions=distributions,
                splits=splits,
                snapshot=snapshot,
            )
            persist_bundle(bundle, ticker, self.normalized_directory)
            bundles[ticker] = bundle

        metadata_path = snapshot_directory / f"snapshot_{snapshot.snapshot_id}.json"
        metadata_path.write_text(
            json.dumps(snapshot.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return bundles


def download_history(
    tickers: tuple[str, ...] | list[str],
    start: str = "2006-01-01",
    end: str | None = None,
    output_dir: str | Path = "data/raw",
    normalized_dir: str | Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Backward-compatible downloader returning normalized bars by ticker."""
    provider = YahooFinanceProvider(
        raw_directory=output_dir,
        normalized_directory=normalized_dir,
    )
    bundles = provider.fetch_daily(
        tickers=tuple(tickers),
        start=date.fromisoformat(start),
        end=date.fromisoformat(end) if end else None,
    )
    return {
        ticker: bundle.bars.set_index("session_date")
        for ticker, bundle in bundles.items()
    }


def load_history(ticker: str, data_dir: str | Path = "data/raw") -> pd.DataFrame:
    """Load a legacy ticker CSV when present."""
    path = Path(data_dir) / f"{ticker.upper()}.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    frame = pd.read_csv(path, index_col="Date")
    # Yahoo CSV timestamps are exchange-local session labels. Extract the date
    # before any UTC conversion so daylight-saving offsets cannot shift a day.
    session_labels = pd.Index(frame.index).astype(str).str.slice(0, 10)
    frame.index = pd.DatetimeIndex(pd.to_datetime(session_labels, errors="raise"))
    frame.index.name = "session_date"
    return frame.sort_index()
