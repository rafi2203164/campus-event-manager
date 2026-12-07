from datetime import date

import pytest

from app.services.discounts import (
    CouponDiscount,
    EarlyBirdDiscount,
    NoDiscount,
    select_discount,
)
from app.services.tickets import (
    FreeTicket,
    StandardTicket,
    Ticket,
    TicketFactory,
    VIPTicket,
)

TODAY = date(2026, 12, 1)


# ---------- Factory pattern ----------
def test_factory_creates_the_right_ticket_class():
    assert isinstance(TicketFactory.create("free"), FreeTicket)
    assert isinstance(TicketFactory.create("standard"), StandardTicket)
    assert isinstance(TicketFactory.create("vip"), VIPTicket)


def test_ticket_prices():
    assert TicketFactory.create("free").price(200) == 0.0
    assert TicketFactory.create("standard").price(200) == 200.0
    assert TicketFactory.create("vip").price(200) == 300.0


def test_factory_rejects_unknown_type():
    with pytest.raises(ValueError, match="Unknown ticket type"):
        TicketFactory.create("gold")


def test_new_ticket_type_can_be_added_without_changing_existing_code():
    class StudentTicket(Ticket):
        def price(self, base_price):
            return base_price / 2

    TicketFactory.register("student", StudentTicket)
    try:
        assert TicketFactory.create("student").price(200) == 100
    finally:
        del TicketFactory._types["student"]


# ---------- Strategy pattern ----------
def test_no_discount_for_event_soon_without_coupon():
    strategy = select_discount("2026-12-10", "", TODAY)

    assert isinstance(strategy, NoDiscount)
    assert strategy.apply(200) == 200


def test_early_bird_discount_when_event_is_14_days_away():
    strategy = select_discount("2026-12-15", None, TODAY)

    assert isinstance(strategy, EarlyBirdDiscount)
    assert strategy.apply(200) == 180.0


def test_valid_coupon_gives_15_percent_and_beats_early_bird():
    strategy = select_discount("2026-12-30", "ruet15", TODAY)

    assert isinstance(strategy, CouponDiscount)
    assert strategy.apply(200) == 170.0


def test_invalid_coupon_is_rejected():
    with pytest.raises(ValueError, match="Invalid coupon"):
        select_discount("2026-12-30", "FAKE", TODAY)
