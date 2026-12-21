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
    start_date = pd.Timestamp(start).normalize()
    end_date = pd.Timestamp(end).normalize()
    if end_date < start_date:
        raise ValueError("end must be on or after start")

    try:
        import exchange_calendars
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError(
            "Install project dependencies to use exchange-calendar coverage"
        ) from exc

    # Calendar instances have finite default bounds. Construct the instance
    # for the requested range so older ETF histories are not rejected merely
    # because they predate the library's default calendar start date.
    calendar = exchange_calendars.get_calendar(
        calendar_name,
        start=start_date,
        end=end_date,
    )
    sessions = calendar.sessions_in_range(start_date, end_date)
    if sessions.tz is not None:
        sessions = sessions.tz_localize(None)
    return pd.DatetimeIndex(sessions.normalize(), name="session_date")
