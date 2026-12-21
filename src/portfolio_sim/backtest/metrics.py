"""Performance statistics for portfolio NAV series."""
import numpy as np
import pandas as pd


def performance_metrics(nav: pd.Series, risk_free_rate: float = 0.0) -> dict[str, float]:
    """Compute annualized return, volatility, Sharpe and maximum drawdown."""
    nav = nav.dropna().astype(float)
    if len(nav) < 2 or (nav <= 0).any():
        raise ValueError("NAV must contain at least two positive observations")
    daily = nav.pct_change().dropna()
    years = len(daily) / 252.0
    cagr = float((nav.iloc[-1] / nav.iloc[0]) ** (1.0 / years) - 1.0) if years > 0 else 0.0
    volatility = float(daily.std(ddof=1) * np.sqrt(252)) if len(daily) > 1 else 0.0
    excess = daily - risk_free_rate / 252.0
    sharpe = float(excess.mean() / daily.std(ddof=1) * np.sqrt(252)) if len(daily) > 1 and daily.std(ddof=1) > 0 else 0.0
    drawdown = nav / nav.cummax() - 1.0
    return {
        "cagr": cagr,
        "annualized_volatility": volatility,
        "sharpe_ratio": sharpe,
        "max_drawdown": float(drawdown.min()),
        "total_return": float(nav.iloc[-1] / nav.iloc[0] - 1.0),
    }
