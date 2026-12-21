import numpy as np
import pandas as pd
import pytest

from portfolio_sim.backtest.metrics import performance_metrics
from portfolio_sim.portfolio.rebalance import twice_monthly_dates
from portfolio_sim.strategies.equal_weight import target_weights


def test_equal_weight_sums_to_one():
    weights = target_weights(["SPY", "AGG", "GLD"])
    assert weights.sum() == pytest.approx(1.0)
    assert np.allclose(weights.to_numpy(), np.full(3, 1 / 3))


def test_twice_monthly_schedule_uses_available_sessions():
    sessions = pd.bdate_range("2024-01-02", "2024-01-31")
    dates = twice_monthly_dates(sessions)
    assert dates[0] == pd.Timestamp("2024-01-02")
    assert dates[1] == pd.Timestamp("2024-01-15")


def test_metrics_for_constant_growth():
    nav = pd.Series([100.0, 101.0, 102.01], index=pd.bdate_range("2024-01-01", periods=3))
    metrics = performance_metrics(nav)
    assert metrics["max_drawdown"] == pytest.approx(0.0)
    assert metrics["total_return"] == pytest.approx(0.0201)
