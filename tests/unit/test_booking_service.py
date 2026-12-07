from datetime import date
from unittest.mock import Mock

import pytest

from app.services.booking_service import BookingService

TODAY = date(2026, 12, 1)


def make_event(**changes):
    event = {
        "id": 1,
        "title": "Tech Seminar",
        "event_date": "2026-12-10",
        "seats": 2,
        "price": 200.0,
        "status": "approved",
        "organizer_id": 9,
    }
    event.update(changes)
    return event


def make_service(event=None, holding=0, existing=None):
    repo = Mock()
    repo.count_holding.return_value = holding
    repo.find_holding_for_user_event.return_value = existing
    repo.save.return_value = 11
    event_service = Mock()
    event_service.get_event.return_value = event
    publisher = Mock()
    service = BookingService(repo, event_service, publisher, clock=lambda: TODAY)
    return service, repo, publisher


def make_booking(**changes):
    booking = {
        "id": 11,
        "event_id": 1,
        "user_id": 3,
        "ticket_type": "standard",
        "price": 200.0,
        "discount": "No discount",
        "status": "pending_payment",
    }
    booking.update(changes)
    return booking


# ---------- booking ----------
def test_book_creates_pending_booking_with_ticket_price():
    service, repo, _ = make_service(make_event())

    booking = service.book(3, 1, "vip")

    assert booking["status"] == "pending_payment"
    assert booking["price"] == 300.0
    assert booking["id"] == 11
    repo.save.assert_called_once()


def test_book_applies_coupon_discount():
    service, repo, _ = make_service(make_event())

    booking = service.book(3, 1, "standard", "RUET15")

    assert booking["price"] == 170.0
    assert "RUET15" in booking["discount"]


def test_book_free_ticket_costs_nothing():
    service, repo, _ = make_service(make_event())

    assert service.book(3, 1, "free")["price"] == 0.0


def test_book_rejects_event_that_is_not_approved():
    service, repo, _ = make_service(make_event(status="pending"))

    with pytest.raises(ValueError, match="not available"):
        service.book(3, 1, "standard")

    repo.save.assert_not_called()


def test_book_rejects_missing_event():
    service, repo, _ = make_service(None)

    with pytest.raises(ValueError, match="not available"):
        service.book(3, 1, "standard")


def test_book_rejects_event_in_the_past():
    service, repo, _ = make_service(make_event(event_date="2026-11-20"))

    with pytest.raises(ValueError, match="already taken place"):
        service.book(3, 1, "standard")


def test_book_rejects_full_event():
    service, repo, _ = make_service(make_event(seats=2), holding=2)

    with pytest.raises(ValueError, match="full"):
        service.book(3, 1, "standard")

    repo.save.assert_not_called()


def test_book_rejects_second_booking_for_same_event():
    service, repo, _ = make_service(make_event(), existing=make_booking())

    with pytest.raises(ValueError, match="already have a booking"):
        service.book(3, 1, "standard")


def test_book_rejects_unknown_ticket_type():
    service, repo, _ = make_service(make_event())

    with pytest.raises(ValueError, match="Unknown ticket type"):
        service.book(3, 1, "gold")


def test_seats_left_is_total_minus_held_seats():
    service, repo, _ = make_service(make_event(seats=5), holding=2)

    assert service.seats_left(1) == 3


# ---------- confirm and payment failure ----------
def test_confirm_sets_confirmed_and_publishes_event():
    service, repo, publisher = make_service(make_event())
    repo.find_by_id.return_value = make_booking()

    service.confirm(11)

    repo.update_status.assert_called_once_with(11, "confirmed")
    name, payload = publisher.publish.call_args[0]
    assert name == "booking_confirmed"
    assert payload["booking"]["status"] == "confirmed"


def test_confirm_rejects_booking_that_is_not_waiting_for_payment():
    service, repo, publisher = make_service(make_event())
    repo.find_by_id.return_value = make_booking(status="confirmed")

    with pytest.raises(ValueError, match="not waiting"):
        service.confirm(11)

    publisher.publish.assert_not_called()


def test_mark_payment_failed_releases_the_seat():
    service, repo, _ = make_service(make_event())
    repo.find_by_id.return_value = make_booking()

    service.mark_payment_failed(11)

    repo.update_status.assert_called_once_with(11, "payment_failed")


# ---------- cancelling ----------
def test_cancel_confirmed_booking_publishes_cancellation_with_was_confirmed():
    service, repo, publisher = make_service(make_event())
    repo.find_by_id.return_value = make_booking(status="confirmed")

    service.cancel(3, 11)

    repo.update_status.assert_called_once_with(11, "cancelled")
    name, payload = publisher.publish.call_args[0]
    assert name == "booking_cancelled"
    assert payload["was_confirmed"] is True


def test_cancel_by_other_user_is_forbidden():
    service, repo, publisher = make_service(make_event())
    repo.find_by_id.return_value = make_booking(user_id=3)

    with pytest.raises(PermissionError):
        service.cancel(99, 11)

    repo.update_status.assert_not_called()


def test_cancel_for_past_event_is_rejected():
    service, repo, publisher = make_service(make_event(event_date="2026-11-20"))
    repo.find_by_id.return_value = make_booking(status="confirmed")

    with pytest.raises(ValueError, match="Past events"):
        service.cancel(3, 11)


def test_cancel_already_cancelled_booking_is_rejected():
    service, repo, publisher = make_service(make_event())
    repo.find_by_id.return_value = make_booking(status="cancelled")

    with pytest.raises(ValueError, match="cannot be cancelled"):
        service.cancel(3, 11)


def test_event_cancelled_cancels_every_holding_booking():
    service, repo, publisher = make_service(make_event())
    repo.list_holding_for_event.return_value = [
        make_booking(id=1, status="confirmed"),
        make_booking(id=2, status="pending_payment"),
    ]

    service._on_event_cancelled({"event": make_event()})

    assert repo.update_status.call_count == 2
    assert publisher.publish.call_count == 2
