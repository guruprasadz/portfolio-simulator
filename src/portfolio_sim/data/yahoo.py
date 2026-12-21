"""Yahoo Finance historical data downloader."""
from collections.abc import Iterable
from pathlib import Path

import pandas as pd
import yfinance as yf


def download_history(
    tickers: Iterable[str],
    start: str = "2006-01-01",
    end: str | None = None,
    output_dir: str | Path = "data/raw",
) -> dict[str, pd.DataFrame]:
    """Download unadjusted OHLCV plus corporate actions for each ticker.

    Files are stored separately per symbol. No missing observations are filled.
    """
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    results: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        frame = yf.Ticker(ticker).history(
            start=start,
            end=end,
            interval="1d",
            auto_adjust=False,
            actions=True,
            repair=False,
            keepna=True,
        )
        if frame.empty:
            raise RuntimeError(f"No Yahoo Finance history returned for {ticker}")
        frame.index.name = "Date"
        frame.to_csv(destination / f"{ticker.upper()}.csv")
        results[ticker.upper()] = frame
    return results


def load_history(ticker: str, data_dir: str | Path = "data/raw") -> pd.DataFrame:
    """Load a previously downloaded ticker CSV."""
    path = Path(data_dir) / f"{ticker.upper()}.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    frame = pd.read_csv(path, index_col="Date", parse_dates=True)
    frame.index = pd.DatetimeIndex(frame.index).tz_localize(None).normalize()
    return frame.sort_index()
