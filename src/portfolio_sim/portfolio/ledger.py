"""Deterministic event ledger for portfolio state.

The ledger is deliberately independent of market-data providers and backtest
scheduling. Events are immutable facts; the reducer derives portfolio state.
All monetary amounts, prices, and quantities use Decimal.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

ZERO = Decimal(0)


class Side(StrEnum):
    """Direction of an order."""

    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True, slots=True)
class LedgerEvent:
    """Common identity and ordering metadata for every ledger event."""

    event_id: str
    sequence: int
    timestamp: datetime


@dataclass(frozen=True, slots=True)
class Funding(LedgerEvent):
    """Capital deposited into the simulated portfolio."""

    amount: Decimal


@dataclass(frozen=True, slots=True)
class OrderIntent(LedgerEvent):
    """An instruction to acquire or dispose of a quantity of an instrument."""

    order_id: str
    ticker: str
    side: Side
    quantity: Decimal


@dataclass(frozen=True, slots=True)
class Fill(LedgerEvent):
    """An executed quantity at an explicit execution price."""

    order_id: str
    ticker: str
    side: Side
    quantity: Decimal
    price: Decimal


@dataclass(frozen=True, slots=True)
class Fee(LedgerEvent):
    """A cash expense associated with trading or portfolio operation."""

    amount: Decimal
    description: str = "transaction_cost"


@dataclass(frozen=True, slots=True)
class DistributionEntitlement(LedgerEvent):
    """A distribution receivable recognized for an entitled position."""

    entitlement_id: str
    ticker: str
    amount: Decimal


@dataclass(frozen=True, slots=True)
class DistributionSettlement(LedgerEvent):
    """Cash settlement of an existing distribution receivable."""

    entitlement_id: str
    amount: Decimal


@dataclass(frozen=True, slots=True)
class DistributionDeclaration(LedgerEvent):
    """Recognize a per-share distribution for shares held at the ex-date boundary.

    The event must be sequenced before any ex-date fills. Its receivable is
    calculated from the position quantity immediately before this event.
    """

    entitlement_id: str
    ticker: str
    amount_per_share: Decimal


@dataclass(frozen=True, slots=True)
class PayableAccrual(LedgerEvent):
    """Recognize an accrued portfolio liability."""

    payable_id: str
    amount: Decimal


@dataclass(frozen=True, slots=True)
class PayableSettlement(LedgerEvent):
    """Pay down an existing liability from portfolio cash."""

    payable_id: str
    amount: Decimal


@dataclass(frozen=True, slots=True)
class Split(LedgerEvent):
    """A split ratio, expressed as new shares per old share."""

    ticker: str
    ratio: Decimal


@dataclass(frozen=True, slots=True)
class ValuationMark(LedgerEvent):
    """A valuation price for an instrument at a particular timestamp."""

    ticker: str
    price: Decimal


@dataclass(frozen=True, slots=True)
class OrderState:
    """Cumulative execution state for an order intent."""

    ticker: str
    side: Side
    requested_quantity: Decimal
    filled_quantity: Decimal = ZERO


@dataclass
class PortfolioState:
    """State reconstructed from the ordered event stream."""

    cash: Decimal = ZERO
    positions: dict[str, Decimal] = field(default_factory=dict)
    orders: dict[str, OrderState] = field(default_factory=dict)
    receivables: dict[str, Decimal] = field(default_factory=dict)
    receivable_timestamps: dict[str, datetime] = field(default_factory=dict)
    processed_entitlement_ids: set[str] = field(default_factory=set)
    payables: dict[str, Decimal] = field(default_factory=dict)
    processed_payable_ids: set[str] = field(default_factory=set)
    cost_basis: dict[str, Decimal] = field(default_factory=dict)
    marks: dict[str, Decimal] = field(default_factory=dict)
    mark_timestamps: dict[str, datetime] = field(default_factory=dict)
    nav_by_timestamp: dict[datetime, Decimal] = field(default_factory=dict)
    processed_event_ids: set[str] = field(default_factory=set)
    last_sequence: int = 0

    @property
    def total_receivables(self) -> Decimal:
        """Return all unsettled distribution receivables."""

        return sum(self.receivables.values(), start=ZERO)

    @property
    def total_payables(self) -> Decimal:
        """Return all outstanding portfolio liabilities."""

        return sum(self.payables.values(), start=ZERO)

    def average_cost(self, ticker: str) -> Decimal:
        """Return the weighted-average per-share cost basis for a position."""

        quantity = self.positions.get(ticker, ZERO)
        if quantity == ZERO:
            return ZERO
        return self.cost_basis.get(ticker, ZERO) / quantity

    def nav_components(self) -> dict[str, Decimal]:
        """Return independently inspectable components of portfolio NAV."""

        missing = sorted(
            ticker
            for ticker, quantity in self.positions.items()
            if quantity != ZERO and ticker not in self.marks
        )
        if missing:
            raise ValueError(f"Missing valuation marks for held positions: {missing}")
        market_value = sum(
            (
                quantity * self.marks[ticker]
                for ticker, quantity in self.positions.items()
                if quantity != ZERO
            ),
            start=ZERO,
        )
        components = {
            "cash": self.cash,
            "market_value": market_value,
            "receivables": self.total_receivables,
            "payables": self.total_payables,
        }
        components["nav"] = (
            components["cash"]
            + components["market_value"]
            + components["receivables"]
            - components["payables"]
        )
        return components

    def nav(self) -> Decimal:
        """Calculate NAV from cash, marked positions, receivables and payables."""

        return self.nav_components()["nav"]


def _require_positive(value: Decimal, field_name: str) -> None:
    if not isinstance(value, Decimal) or not value.is_finite() or value <= ZERO:
        raise ValueError(f"{field_name} must be a finite positive Decimal")


def _validate_event(event: LedgerEvent, state: PortfolioState) -> None:
    if not event.event_id.strip():
        raise ValueError("event_id must not be empty")
    if event.event_id in state.processed_event_ids:
        raise ValueError(f"Duplicate event_id: {event.event_id}")
    if event.sequence <= state.last_sequence:
        raise ValueError("Event sequence must be strictly increasing")
    if event.timestamp.tzinfo is None or event.timestamp.utcoffset() is None:
        raise ValueError("Event timestamp must be timezone-aware")


def apply_event(state: PortfolioState, event: LedgerEvent) -> PortfolioState:
    """Return a new state after applying one valid event.

    The input state is not mutated. Invalid events raise ValueError and leave
    the caller's state unchanged.
    """

    _validate_event(event, state)
    next_state = deepcopy(state)

    if isinstance(event, Funding):
        _require_positive(event.amount, "Funding amount")
        next_state.cash += event.amount

    elif isinstance(event, OrderIntent):
        _require_positive(event.quantity, "Order quantity")
        if not event.order_id.strip() or event.order_id in next_state.orders:
            raise ValueError("Order ID must be non-empty and unique")
        if not event.ticker or event.ticker != event.ticker.upper():
            raise ValueError("Ticker must be a non-empty uppercase symbol")
        if not isinstance(event.side, Side):
            raise TypeError("Order side must be a Side value")
        next_state.orders[event.order_id] = OrderState(
            ticker=event.ticker,
            side=event.side,
            requested_quantity=event.quantity,
        )

    elif isinstance(event, Fill):
        _require_positive(event.quantity, "Fill quantity")
        _require_positive(event.price, "Fill price")
        order = next_state.orders.get(event.order_id)
        if order is None:
            raise ValueError(f"Fill references unknown order: {event.order_id}")
        if event.ticker != order.ticker or event.side != order.side:
            raise ValueError("Fill instrument and side must match its order")
        if order.filled_quantity + event.quantity > order.requested_quantity:
            raise ValueError("Fill quantity exceeds the order's remaining quantity")
        signed_quantity = event.quantity if event.side is Side.BUY else -event.quantity
        new_quantity = next_state.positions.get(event.ticker, ZERO) + signed_quantity
        if new_quantity < ZERO:
            raise ValueError("Fill would create a short position")
        notional = event.quantity * event.price
        new_cash = (
            next_state.cash - notional
            if event.side is Side.BUY
            else next_state.cash + notional
        )
        if new_cash < ZERO:
            raise ValueError("Fill would create a negative cash balance")
        current_quantity = next_state.positions.get(event.ticker, ZERO)
        current_basis = next_state.cost_basis.get(event.ticker, ZERO)
        if event.side is Side.BUY:
            next_state.cost_basis[event.ticker] = current_basis + notional
        elif new_quantity == ZERO:
            next_state.cost_basis[event.ticker] = ZERO
        else:
            basis_removed = current_basis * event.quantity / current_quantity
            next_state.cost_basis[event.ticker] = current_basis - basis_removed

        next_state.cash = new_cash
        next_state.positions[event.ticker] = new_quantity
        next_state.orders[event.order_id] = OrderState(
            ticker=order.ticker,
            side=order.side,
            requested_quantity=order.requested_quantity,
            filled_quantity=order.filled_quantity + event.quantity,
        )

    elif isinstance(event, Fee):
        _require_positive(event.amount, "Fee amount")
        if next_state.cash < event.amount:
            raise ValueError("Fee would create a negative cash balance")
        next_state.cash -= event.amount

    elif isinstance(event, DistributionEntitlement):
        _require_positive(event.amount, "Distribution amount")
        if not event.entitlement_id.strip():
            raise ValueError("Entitlement ID must not be empty")
        if event.entitlement_id in next_state.processed_entitlement_ids:
            raise ValueError("Distribution entitlement ID must be unique")
        if not event.ticker or event.ticker != event.ticker.upper():
            raise ValueError("Ticker must be a non-empty uppercase symbol")
        if next_state.positions.get(event.ticker, ZERO) <= ZERO:
            raise ValueError("Distribution entitlement requires a long position")
        next_state.receivables[event.entitlement_id] = event.amount
        next_state.receivable_timestamps[event.entitlement_id] = event.timestamp
        next_state.processed_entitlement_ids.add(event.entitlement_id)

    elif isinstance(event, DistributionDeclaration):
        _require_positive(event.amount_per_share, "Distribution amount per share")
        if not event.entitlement_id.strip():
            raise ValueError("Entitlement ID must not be empty")
        if event.entitlement_id in next_state.processed_entitlement_ids:
            raise ValueError("Distribution entitlement ID must be unique")
        if not event.ticker or event.ticker != event.ticker.upper():
            raise ValueError("Ticker must be a non-empty uppercase symbol")
        entitled_quantity = next_state.positions.get(event.ticker, ZERO)
        if entitled_quantity <= ZERO:
            raise ValueError("Distribution declaration requires an entitled long position")
        next_state.receivables[event.entitlement_id] = (
            entitled_quantity * event.amount_per_share
        )
        next_state.receivable_timestamps[event.entitlement_id] = event.timestamp
        next_state.processed_entitlement_ids.add(event.entitlement_id)

    elif isinstance(event, DistributionSettlement):
        _require_positive(event.amount, "Settlement amount")
        outstanding = next_state.receivables.get(event.entitlement_id)
        if outstanding is None:
            raise ValueError("Settlement references an unknown entitlement")
        if event.amount > outstanding:
            raise ValueError("Settlement exceeds the outstanding receivable")
        recognized_at = next_state.receivable_timestamps[event.entitlement_id]
        if event.timestamp.date() <= recognized_at.date():
            raise ValueError("Distribution settlement must occur after its ex-date")
        remaining = outstanding - event.amount
        if remaining == ZERO:
            del next_state.receivables[event.entitlement_id]
            del next_state.receivable_timestamps[event.entitlement_id]
        else:
            next_state.receivables[event.entitlement_id] = remaining
        next_state.cash += event.amount

    elif isinstance(event, PayableAccrual):
        _require_positive(event.amount, "Payable amount")
        if (
            not event.payable_id.strip()
            or event.payable_id in next_state.processed_payable_ids
        ):
            raise ValueError("Payable ID must be non-empty and unique")
        next_state.payables[event.payable_id] = event.amount
        next_state.processed_payable_ids.add(event.payable_id)

    elif isinstance(event, PayableSettlement):
        _require_positive(event.amount, "Payable settlement amount")
        outstanding = next_state.payables.get(event.payable_id)
        if outstanding is None:
            raise ValueError("Settlement references an unknown payable")
        if event.amount > outstanding:
            raise ValueError("Settlement exceeds the outstanding payable")
        if next_state.cash < event.amount:
            raise ValueError("Payable settlement would create a negative cash balance")
        remaining = outstanding - event.amount
        if remaining == ZERO:
            del next_state.payables[event.payable_id]
        else:
            next_state.payables[event.payable_id] = remaining
        next_state.cash -= event.amount

    elif isinstance(event, Split):
        _require_positive(event.ratio, "Split ratio")
        if not event.ticker or event.ticker != event.ticker.upper():
            raise ValueError("Ticker must be a non-empty uppercase symbol")
        quantity = next_state.positions.get(event.ticker, ZERO)
        if quantity <= ZERO:
            raise ValueError("Split requires an existing long position")
        next_state.positions[event.ticker] = quantity * event.ratio
        # Total cost basis is unchanged; the implied per-share basis adjusts
        # inversely with the split ratio.

    elif isinstance(event, ValuationMark):
        _require_positive(event.price, "Valuation price")
        if not event.ticker:
            raise ValueError("Ticker must not be empty")
        next_state.marks[event.ticker] = event.price
        next_state.mark_timestamps[event.ticker] = event.timestamp
        held_tickers = [
            ticker
            for ticker, quantity in next_state.positions.items()
            if quantity != ZERO
        ]
        if held_tickers and all(
            next_state.mark_timestamps.get(ticker) == event.timestamp
            for ticker in held_tickers
        ):
            next_state.nav_by_timestamp[event.timestamp] = next_state.nav()

    else:
        raise TypeError(f"Unsupported ledger event type: {type(event).__name__}")

    next_state.processed_event_ids.add(event.event_id)
    next_state.last_sequence = event.sequence
    return next_state


def replay(events: list[LedgerEvent] | tuple[LedgerEvent, ...]) -> PortfolioState:
    """Reconstruct portfolio state by applying events in supplied order."""

    state = PortfolioState()
    for event in events:
        state = apply_event(state, event)
    return state
