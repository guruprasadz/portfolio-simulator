"""Deterministic market-data validation and coverage reporting."""
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.data.calendar import expected_sessions as calendar_sessions

REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def _session_date_index(index: pd.Index) -> pd.DatetimeIndex:
    """Normalize provider session labels without converting local dates to UTC."""
    if isinstance(index, pd.DatetimeIndex):
        values = index.tz_localize(None) if index.tz is not None else index
        return pd.DatetimeIndex(values.normalize(), name="session_date")

    # CSV exports can contain mixed UTC offsets across daylight-saving changes.
    # Parse the date portion of the provider's local session label instead.
    labels = pd.Index(index).astype(str).str.slice(0, 10)
    dates = pd.to_datetime(labels, errors="raise")
    return pd.DatetimeIndex(dates, name="session_date")


def _canonical_column_map(frame: pd.DataFrame) -> dict[str, str]:
    return {
        str(column).strip().lower().replace("_", " "): str(column)
        for column in frame.columns
    }


def audit_history(
    frame: pd.DataFrame,
    ticker: str,
    expected_sessions: Iterable[pd.Timestamp] | None = None,
    calendar_name: str | None = None,
) -> dict[str, object]:
    """Summarize schema, price, corporate-action, and optional calendar gaps.

    Calendar coverage is evaluated only between the first and last observed
    sessions. Dates before the instrument's first observation are not gaps.
    """
    columns = _canonical_column_map(frame)
    missing_columns = [
        column for column in REQUIRED_COLUMNS if column.lower() not in columns
    ]
    required_actual = [
        columns[column.lower()]
        for column in REQUIRED_COLUMNS
        if column.lower() in columns
    ]
    numeric = frame[required_actual].apply(pd.to_numeric, errors="coerce")
    session_index = _session_date_index(pd.Index(frame.index))
    ordered = session_index.is_monotonic_increasing
    duplicates = int(session_index.duplicated().sum())

    invalid_ohlc = pd.Series(False, index=frame.index)
    if all(name in columns for name in ["open", "high", "low", "close"]):
        open_values = pd.to_numeric(frame[columns["open"]], errors="coerce")
        high_values = pd.to_numeric(frame[columns["high"]], errors="coerce")
        low_values = pd.to_numeric(frame[columns["low"]], errors="coerce")
        close_values = pd.to_numeric(frame[columns["close"]], errors="coerce")
        invalid_ohlc = (
            high_values
            < pd.concat([open_values, close_values, low_values], axis=1).max(axis=1)
        ) | (
            low_values
            > pd.concat([open_values, close_values, high_values], axis=1).min(axis=1)
        )
        invalid_ohlc = invalid_ohlc.fillna(False)

    price_columns = [
        columns[name]
        for name in ["open", "high", "low", "close"]
        if name in columns
    ]
    prices = (
        frame[price_columns].apply(pd.to_numeric, errors="coerce")
        if price_columns else pd.DataFrame()
    )
    non_positive_prices = int((prices <= 0).sum().sum()) if not prices.empty else 0
    non_finite_prices = (
        int((~np.isfinite(prices)).sum().sum()) if not prices.empty else 0
    )

    volume_column = columns.get("volume")
    volume_values = (
        pd.to_numeric(frame[volume_column], errors="coerce")
        if volume_column else pd.Series(dtype=float)
    )
    negative_volume = int((volume_values < 0).sum())
    missing_volume = int(volume_values.isna().sum())

    dividends_column = columns.get("dividends")
    splits_column = columns.get("stock splits")
    dividends = (
        pd.to_numeric(frame[dividends_column], errors="coerce").fillna(0)
        if dividends_column else pd.Series(0.0, index=frame.index)
    )
    splits = (
        pd.to_numeric(frame[splits_column], errors="coerce").fillna(0)
        if splits_column else pd.Series(0.0, index=frame.index)
    )

    missing_expected: list[str] = []
    sessions_checked = 0
    if expected_sessions is None and calendar_name and len(session_index):
        expected_sessions = calendar_sessions(
            session_index.min(), session_index.max(), calendar_name
        )
    if expected_sessions is not None and len(session_index):
        expected = pd.DatetimeIndex(expected_sessions)
        expected = (
            expected.tz_localize(None).normalize()
            if expected.tz is not None else expected.normalize()
        )
        expected = expected[
            (expected >= session_index.min()) & (expected <= session_index.max())
        ]
        sessions_checked = len(expected)
        missing_expected = [
            value.date().isoformat()
            for value in expected.difference(session_index).sort_values()
        ]

    missing_by_field = {
        str(column): int(frame[column].isna().sum())
        for column in frame.columns
        if frame[column].isna().any()
    }
    adjusted_close_column = columns.get("adj close")
    missing_adjusted_close = (
        int(frame[adjusted_close_column].isna().sum())
        if adjusted_close_column else len(frame)
    )

    return {
        "ticker": ticker.upper(),
        "rows": len(frame),
        "first_date": session_index.min().date().isoformat() if len(frame) else None,
        "last_date": session_index.max().date().isoformat() if len(frame) else None,
        "duplicate_dates": duplicates,
        "dates_sorted": bool(ordered),
        "missing_required_columns": ",".join(missing_columns),
        "missing_values_required_fields": int(numeric.isna().sum().sum()),
        "missing_values_adj_close": missing_adjusted_close,
        "missing_values_volume": missing_volume,
        "missing_values_by_field": json.dumps(missing_by_field, sort_keys=True),
        "invalid_ohlc_rows": int(invalid_ohlc.sum()),
        "non_positive_prices": non_positive_prices,
        "non_finite_prices": non_finite_prices,
        "negative_volume_rows": negative_volume,
        "dividend_events": int((dividends != 0).sum()),
        "split_events": int((splits != 0).sum()),
        "calendar_name": calendar_name or ("provided_sessions" if expected_sessions is not None else ""),
        "calendar_sessions_checked": sessions_checked,
        "missing_expected_sessions": len(missing_expected),
        "missing_expected_session_dates": ",".join(missing_expected),
    }


def audit_directory(
    data_dir: str | Path = "data/raw",
    calendar_name: str = "XNYS",
) -> pd.DataFrame:
    """Audit legacy per-ticker CSV files against an explicit exchange calendar."""
    rows = []
    for path in sorted(Path(data_dir).glob("*.csv")):
        frame = pd.read_csv(path, index_col=0)
        frame.index = _session_date_index(pd.Index(frame.index))
        rows.append(
            audit_history(
                frame,
                path.stem,
                calendar_name=calendar_name,
            )
        )
    return pd.DataFrame(rows)
