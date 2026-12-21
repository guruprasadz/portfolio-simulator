"""Provider-independent records for market data and retrieval provenance.

The records deliberately keep executable OHLC prices, vendor-adjusted close,
and corporate-action events separate. Provider adapters are responsible for
mapping source-specific semantics into these records.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass(frozen=True)
class RetrievalRequest:
    """A reproducible description of a market-data retrieval request."""

    tickers: tuple[str, ...]
    start: date
    end: date | None = None
    interval: str = "1d"

    def __post_init__(self) -> None:
        normalized = tuple(ticker.strip().upper() for ticker in self.tickers)
        if not normalized or any(not ticker for ticker in normalized):
            raise ValueError("At least one non-empty ticker is required")
        if len(set(normalized)) != len(normalized):
            raise ValueError("Ticker list must not contain duplicates")
        if self.end is not None and self.end <= self.start:
            raise ValueError("end must be later than start")
        if self.interval != "1d":
            raise ValueError("Only daily interval is currently supported")
        object.__setattr__(self, "tickers", normalized)


@dataclass(frozen=True)
class RetrievalSnapshot:
    """Provenance for one provider retrieval operation."""

    snapshot_id: str
    provider: str
    requested_tickers: tuple[str, ...]
    requested_start: date
    requested_end: date | None
    interval: str
    retrieved_at: datetime
    adapter_version: str
    source_hashes: dict[str, str]
    status: str
    warnings: tuple[str, ...] = ()

    @classmethod
    def create(
        cls,
        request: RetrievalRequest,
        provider: str,
        adapter_version: str,
        source_hashes: dict[str, str],
        warnings: tuple[str, ...] = (),
    ) -> "RetrievalSnapshot":
        return cls(
            snapshot_id=str(uuid4()),
            provider=provider,
            requested_tickers=request.tickers,
            requested_start=request.start,
            requested_end=request.end,
            interval=request.interval,
            retrieved_at=datetime.now(timezone.utc),
            adapter_version=adapter_version,
            source_hashes=source_hashes,
            status="success",
            warnings=warnings,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-serializable metadata."""
        payload = asdict(self)
        payload["requested_start"] = self.requested_start.isoformat()
        payload["requested_end"] = (
            self.requested_end.isoformat() if self.requested_end else None
        )
        payload["retrieved_at"] = self.retrieved_at.isoformat()
        return payload


@dataclass(frozen=True)
class MarketDataBundle:
    """Normalized daily bars and corporate-action events for one retrieval."""

    bars: Any
    distributions: Any
    splits: Any
    snapshot: RetrievalSnapshot
