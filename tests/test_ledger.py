"""Tests for deterministic event-ledger accounting."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from portfolio_sim.portfolio.ledger import (
    DistributionDeclaration,
    DistributionEntitlement,
    DistributionSettlement,
    Fee,
    Fill,
    Funding,
    OrderIntent,
    PayableAccrual,
    PayableSettlement,
    PortfolioState,
    Side,
    Split,
    ValuationMark,
    apply_event,
    replay,
)

D = Decimal
START = datetime(2024, 1, 2, 16, 0, tzinfo=UTC)


def event_time(sequence: int) -> datetime:
    return START + timedelta(minutes=sequence)


def funding(sequence: int = 1, amount: str = "1000") -> Funding:
    return Funding(f"event-{sequence}", sequence, event_time(sequence), D(amount))


def buy_order(sequence: int = 2, quantity: str = "5") -> OrderIntent:
    return OrderIntent(
        f"event-{sequence}", sequence, event_time(sequence),
        "order-1", "SPY", Side.BUY, D(quantity),
    )


def buy_fill(sequence: int = 3, quantity: str = "5", price: str = "100") -> Fill:
    return Fill(
        f"event-{sequence}", sequence, event_time(sequence),
        "order-1", "SPY", Side.BUY, D(quantity), D(price),
    )


def test_replay_builds_cash_positions_and_nav() -> None:
    events = [
        funding(),
        buy_order(),
        buy_fill(),
        Fee("event-4", 4, event_time(4), D("2.50")),
        ValuationMark("event-5", 5, event_time(5), "SPY", D("110")),
    ]

    state = replay(events)

    assert state.cash == D("497.50")
    assert state.positions == {"SPY": D("5")}
    assert state.nav() == D("1047.50")


def test_replay_is_deterministic_and_does_not_mutate_input_state() -> None:
    events = [funding(), buy_order(), buy_fill()]
    first = replay(events)
    second = replay(events)

    assert first.cash == second.cash
    assert first.positions == second.positions
    assert first.processed_event_ids == second.processed_event_ids
    assert PortfolioState().cash == D("0")


def test_sell_fill_reduces_position_and_increases_cash() -> None:
    events = [
        funding(),
        buy_order(),
        buy_fill(),
        OrderIntent("event-4", 4, event_time(4), "order-2", "SPY", Side.SELL, D("2")),
        Fill("event-5", 5, event_time(5), "order-2", "SPY", Side.SELL, D("2"), D("105")),
    ]

    state = replay(events)

    assert state.positions["SPY"] == D("3")
    assert state.cash == D("710")


def test_distribution_receivable_is_in_nav_but_not_cash_until_settled() -> None:
    events = [
        funding(),
        buy_order(),
        buy_fill(),
        DistributionEntitlement(
            "event-4", 4, event_time(4), "dist-1", "SPY", D("12.50")
        ),
        ValuationMark("event-5", 5, event_time(5), "SPY", D("100")),
    ]
    unsettled = replay(events)

    assert unsettled.cash == D("500")
    assert unsettled.total_receivables == D("12.50")
    assert unsettled.nav() == D("1012.50")

    settled = replay(
        [*events, DistributionSettlement(
            "event-6", 6, event_time(6) + timedelta(days=30), "dist-1", D("12.50")
        )]
    )
    assert settled.cash == D("512.50")
    assert settled.total_receivables == D("0")
    assert settled.nav() == D("1012.50")


def test_split_changes_quantity_without_changing_nav_at_adjusted_mark() -> None:
    before = replay([
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        ValuationMark("event-4", 4, event_time(4), "SPY", D("100")),
    ])
    after = apply_event(
        before,
        Split("event-5", 5, event_time(5), "SPY", D("2")),
    )
    after = apply_event(
        after,
        ValuationMark("event-6", 6, event_time(6), "SPY", D("50")),
    )

    assert before.nav() == D("1000")
    assert after.positions["SPY"] == D("4")
    assert after.nav() == D("1000")


# Corporate-action accounting regression coverage.

def test_distribution_declaration_uses_shares_held_at_ex_date_boundary() -> None:
    events = [
        funding(),
        buy_order(quantity="5"),
        buy_fill(quantity="5", price="100"),
        DistributionDeclaration(
            "event-4", 4, event_time(4), "dist-ex-1", "SPY", D("2.50")
        ),
        OrderIntent(
            "event-5", 5, event_time(5), "order-2", "SPY", Side.SELL, D("2")
        ),
        Fill(
            "event-6", 6, event_time(6), "order-2", "SPY", Side.SELL, D("2"), D("100")
        ),
    ]

    state = replay(events)

    assert state.positions["SPY"] == D("3")
    assert state.total_receivables == D("12.50")
    assert state.cash == D("700")


def test_distribution_settlement_must_follow_ex_date() -> None:
    events = [
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        DistributionDeclaration(
            "event-4", 4, event_time(4), "dist-ex-1", "SPY", D("1")
        ),
        DistributionSettlement(
            "event-5", 5, event_time(5), "dist-ex-1", D("2")
        ),
    ]

    with pytest.raises(ValueError, match="after its ex-date"):
        replay(events)


def test_split_preserves_total_cost_basis_and_adjusts_average_basis() -> None:
    state = replay([
        funding(),
        buy_order(quantity="5"),
        buy_fill(quantity="5", price="100"),
        OrderIntent(
            "event-4", 4, event_time(4), "order-2", "SPY", Side.SELL, D("2")
        ),
        Fill(
            "event-5", 5, event_time(5), "order-2", "SPY", Side.SELL, D("2"), D("105")
        ),
    ])

    assert state.cost_basis["SPY"] == D("300")
    split_state = apply_event(
        state, Split("event-6", 6, event_time(6), "SPY", D("2"))
    )

    assert split_state.positions["SPY"] == D("6")
    assert split_state.cost_basis["SPY"] == D("300")
    assert state.average_cost("SPY") == D("100")
    assert split_state.average_cost("SPY") == D("50")


def test_payables_reduce_nav_and_settlement_does_not_change_nav() -> None:
    accrued = replay([
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        ValuationMark("event-4", 4, event_time(4), "SPY", D("110")),
        PayableAccrual("event-5", 5, event_time(5), "vendor-fee-1", D("15")),
    ])

    assert accrued.nav() == D("1005")
    assert accrued.nav_components() == {
        "cash": D("800"),
        "market_value": D("220"),
        "receivables": D("0"),
        "payables": D("15"),
        "nav": D("1005"),
    }

    settled = apply_event(
        accrued,
        PayableSettlement("event-6", 6, event_time(6), "vendor-fee-1", D("15")),
    )

    assert settled.cash == accrued.cash - D("15")
    assert settled.total_payables == D("0")
    assert settled.nav() == accrued.nav()


def test_partial_distribution_settlement_retains_remaining_receivable() -> None:
    state = replay([
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        DistributionDeclaration(
            "event-4", 4, event_time(4), "dist-ex-1", "SPY", D("1")
        ),
        DistributionSettlement(
            "event-5", 5, event_time(5) + timedelta(days=30), "dist-ex-1", D("1")
        ),
    ])

    assert state.total_receivables == D("1")
    assert state.cash == D("801")




def test_combined_split_and_distribution_preserve_accounting_invariants() -> None:
    state = replay([
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        Split("event-4", 4, event_time(4), "SPY", D("2")),
        DistributionDeclaration(
            "event-5", 5, event_time(5), "dist-ex-1", "SPY", D("0.50")
        ),
        ValuationMark("event-6", 6, event_time(6), "SPY", D("50")),
    ])

    assert state.positions["SPY"] == D("4")
    assert state.average_cost("SPY") == D("50")
    assert state.total_receivables == D("2")
    assert state.nav() == D("1002")
    assert state.nav_by_timestamp[event_time(6)] == D("1002")


def test_nav_snapshot_is_recorded_after_all_holdings_are_marked() -> None:
    timestamp = event_time(8)
    state = replay([
        funding(),
        buy_order(quantity="2"),
        buy_fill(quantity="2", price="100"),
        OrderIntent(
            "event-4", 4, event_time(4), "order-2", "AGG", Side.BUY, D("1")
        ),
        Fill(
            "event-5", 5, event_time(5), "order-2", "AGG", Side.BUY, D("1"), D("100")
        ),
        ValuationMark("event-6", 6, timestamp, "SPY", D("101")),
        ValuationMark("event-7", 7, timestamp, "AGG", D("99")),
    ])

    assert state.nav_by_timestamp == {timestamp: D("1001")}


def test_nav_requires_a_mark_for_every_held_position():
    state = replay([funding(), buy_order(), buy_fill()])
    with pytest.raises(ValueError, match="Missing valuation marks"):
        state.nav()


@pytest.mark.parametrize(
    "events, message",
    [
        ([funding(), Funding("event-x", 1, event_time(1), D("100"))], "strictly increasing"),
        ([funding(), buy_order(), buy_fill(), buy_fill()], "Duplicate event_id"),
    ],
)
def test_replay_rejects_invalid_event_order_or_duplicate_ids(events, message) -> None:
    with pytest.raises(ValueError, match=message):
        replay(events)


def test_fill_cannot_exceed_order_quantity() -> None:
    with pytest.raises(ValueError, match="exceeds the order"):
        replay([funding(), buy_order(), buy_fill(quantity="6")])


def test_fill_cannot_create_short_position() -> None:
    events = [
        funding(),
        OrderIntent("event-2", 2, event_time(2), "sell-1", "SPY", Side.SELL, D("1")),
        Fill("event-3", 3, event_time(3), "sell-1", "SPY", Side.SELL, D("1"), D("100")),
    ]
    with pytest.raises(ValueError, match="short position"):
        replay(events)


def test_fill_cannot_borrow_cash() -> None:
    events = [
        funding(amount="100"),
        buy_order(quantity="5"),
        buy_fill(quantity="5", price="100"),
    ]
    with pytest.raises(ValueError, match="negative cash"):
        replay(events)


def test_fee_cannot_exceed_available_cash() -> None:
    with pytest.raises(ValueError, match="negative cash"):
        replay([funding(amount="1"), Fee("event-2", 2, event_time(2), D("2"))])


def test_naive_event_timestamp_is_rejected() -> None:
    event = Funding("event-1", 1, datetime(2024, 1, 2), D("100"))
    with pytest.raises(ValueError, match="timezone-aware"):
        replay([event])


def test_invalid_event_does_not_mutate_previous_state() -> None:
    state = replay([funding()])
    with pytest.raises(ValueError, match="negative cash"):
        apply_event(state, Fee("event-2", 2, event_time(2), D("2000")))

    assert state.cash == D("1000")
    assert state.last_sequence == 1
    assert "event-2" not in state.processed_event_ids
