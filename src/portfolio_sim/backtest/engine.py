"""High-level baseline backtest orchestration."""
import pandas as pd

from portfolio_sim.backtest.metrics import performance_metrics
from portfolio_sim.portfolio.accounting import simulate
from portfolio_sim.portfolio.rebalance import twice_monthly_dates
from portfolio_sim.strategies.equal_weight import target_weights


def run_equal_weight(
    adjusted_prices: pd.DataFrame,
    initial_capital: float = 10_000_000,
    transaction_cost_bps: float = 5.0,
    rebalance: bool = True,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Run equal-weight buy-and-hold or twice-monthly rebalanced simulation."""
    dates = twice_monthly_dates(adjusted_prices.index) if rebalance else pd.DatetimeIndex([])
    weights = target_weights(list(adjusted_prices.columns))
    result = simulate(adjusted_prices, weights, initial_capital, dates, transaction_cost_bps)
    metrics = performance_metrics(result["nav"])
    metrics["total_turnover"] = float(result["turnover"].sum())
    metrics["total_transaction_cost"] = float(result["transaction_cost"].sum())
    return result, metrics
