"""Provider-independent market-data retrieval interface."""
from __future__ import annotations

from datetime import date
from typing import Protocol

from portfolio_sim.data.schemas import MarketDataBundle


class MarketDataProvider(Protocol):
    """Contract implemented by each external market-data adapter."""

    provider_name: str

    def fetch_daily(
        self,
        tickers: tuple[str, ...],
        start: date,
        end: date | None = None,
    ) -> dict[str, MarketDataBundle]:
        """Fetch and normalize daily observations for each requested ticker."""
        ...
