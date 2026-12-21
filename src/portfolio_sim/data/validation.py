"""Data coverage and quality checks."""
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]


def audit_history(frame: pd.DataFrame, ticker: str) -> dict[str, object]:
    """Summarize coverage and common quality issues for one ticker."""
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    numeric = frame.reindex(columns=[c for c in REQUIRED_COLUMNS if c in frame.columns])
    return {
        "ticker": ticker,
        "rows": len(frame),
        "first_date": str(frame.index.min().date()) if len(frame) else None,
        "last_date": str(frame.index.max().date()) if len(frame) else None,
        "duplicate_dates": int(frame.index.duplicated().sum()),
        "missing_required_columns": ",".join(missing_columns),
        "missing_values": int(numeric.isna().sum().sum()),
        "dividend_events": int((frame.get("Dividends", pd.Series(dtype=float)) != 0).sum()),
        "split_events": int((frame.get("Stock Splits", pd.Series(dtype=float)) != 0).sum()),
    }


def audit_directory(data_dir: str | Path = "data/raw") -> pd.DataFrame:
    """Audit every CSV in a data directory and return a report table."""
    rows = []
    for path in sorted(Path(data_dir).glob("*.csv")):
        frame = pd.read_csv(path, index_col="Date", parse_dates=True)
        rows.append(audit_history(frame, path.stem))
    return pd.DataFrame(rows)
