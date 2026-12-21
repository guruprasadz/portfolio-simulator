"""Twice-monthly rebalance schedule utilities."""
import pandas as pd


def twice_monthly_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Choose the first available session on/after the 1st and 15th per month."""
    sessions = pd.DatetimeIndex(index).sort_values().unique()
    if sessions.empty:
        return sessions
    selected = []
    months = pd.PeriodIndex(sessions, freq="M").unique()
    for month in months:
        month_sessions = sessions[sessions.to_period("M") == month]
        for day in (1, 15):
            candidates = month_sessions[month_sessions.day >= day]
            if len(candidates):
                selected.append(candidates[0])
    return pd.DatetimeIndex(sorted(set(selected)))
