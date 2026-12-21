"""Exchange-calendar utilities for coverage analysis.

The initial ETF universe uses the XNYS session calendar as the US-listed ETF
trading-session reference. This captures the common US equity-market holiday
schedule; it does not identify each fund's primary listing venue.
"""
from __future__ import annotations

import pandas as pd


def expected_sessions(
    start: pd.Timestamp | str,
    end: pd.Timestamp | str,
    calendar_name: str = "XNYS",
) -> pd.DatetimeIndex:
    """Return exchange sessions as timezone-naive normalized session dates."""
    if pd.Timestamp(end) < pd.Timestamp(start):
        raise ValueError("end must be on or after start")

    try:
        import exchange_calendars as exchange_calendars
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError(
            "Install project dependencies to use exchange-calendar coverage"
        ) from exc

    calendar = exchange_calendars.get_calendar(calendar_name)
    sessions = calendar.sessions_in_range(
        pd.Timestamp(start).normalize(),
        pd.Timestamp(end).normalize(),
    )
    if sessions.tz is not None:
        sessions = sessions.tz_localize(None)
    return pd.DatetimeIndex(sessions.normalize(), name="session_date")
