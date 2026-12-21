"""Simple equal-weight allocation baseline."""
import pandas as pd


def target_weights(tickers: list[str]) -> pd.Series:
    """Return fully invested equal weights."""
    if not tickers:
        raise ValueError("Cannot allocate an empty universe")
    if len(set(tickers)) != len(tickers):
        raise ValueError("Tickers must be unique")
    return pd.Series(1.0 / len(tickers), index=tickers, dtype=float)
