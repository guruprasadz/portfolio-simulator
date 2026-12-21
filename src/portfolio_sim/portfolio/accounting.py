"""Daily portfolio accounting with proportional transaction costs."""
import pandas as pd


def simulate(
    prices: pd.DataFrame,
    weights: pd.Series,
    initial_capital: float,
    rebalance_dates: pd.DatetimeIndex | None = None,
    transaction_cost_bps: float = 0.0,
) -> pd.DataFrame:
    """Simulate a long-only portfolio using supplied price observations.

    This is an early scaffold, not yet the approved research accounting engine.
    Corporate actions, execution timing and price semantics are specified in
    docs/architecture and will be implemented in the accounting milestone.
    """
    if initial_capital <= 0 or transaction_cost_bps < 0:
        raise ValueError("Capital must be positive and costs non-negative")
    if prices.empty or prices.isna().any().any():
        raise ValueError("Prices must be non-empty and contain no missing values")
    if (prices <= 0).any().any():
        raise ValueError("Prices must be positive")
    target = weights.reindex(prices.columns)
    if target.isna().any() or (target < 0).any() or abs(target.sum() - 1.0) > 1e-8:
        raise ValueError("Weights must be non-negative, cover all assets and sum to one")

    schedule = set(rebalance_dates if rebalance_dates is not None else [])
    shares = pd.Series(0.0, index=prices.columns)
    cash = float(initial_capital)
    previous_nav = float(initial_capital)
    records = []

    for position, date in enumerate(prices.index):
        holdings_value = shares * prices.loc[date]
        nav_before_trade = cash + holdings_value.sum()
        turnover = 0.0
        cost = 0.0
        if position == 0 or date in schedule:
            desired_value = nav_before_trade * target
            traded_notional = (desired_value - holdings_value).abs().sum()
            turnover = float(traded_notional / nav_before_trade) if nav_before_trade else 0.0
            cost = float(traded_notional * transaction_cost_bps / 10000.0)
            cash = nav_before_trade - float(desired_value.sum()) - cost
            shares = desired_value / prices.loc[date]
        holdings_value = shares * prices.loc[date]
        nav = cash + holdings_value.sum()
        records.append({
            "date": date,
            "nav": nav,
            "daily_return": nav / previous_nav - 1.0 if position else 0.0,
            "turnover": turnover,
            "transaction_cost": cost,
            "cash": cash,
        })
        previous_nav = nav
    return pd.DataFrame(records).set_index("date")
