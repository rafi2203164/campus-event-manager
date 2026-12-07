from app.repositories.booking_repository import BookingRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.payment_repository import PaymentRepository


def make_booking(**changes):
    booking = {
        "event_id": 1,
        "user_id": 3,
        "ticket_type": "standard",
        "price": 200.0,
        "discount": "No discount",
        "status": "pending_payment",
    }
    booking.update(changes)
    return booking


def test_booking_save_find_and_update_status(tmp_path):
    repo = BookingRepository(str(tmp_path / "t.db"))
    booking_id = repo.save(make_booking())

    repo.update_status(booking_id, "confirmed")

    assert repo.find_by_id(booking_id)["status"] == "confirmed"
    assert repo.find_by_id(999) is None


def test_count_holding_counts_only_pending_and_confirmed(tmp_path):
    repo = BookingRepository(str(tmp_path / "t.db"))
    repo.save(make_booking(user_id=1, status="pending_payment"))
    repo.save(make_booking(user_id=2, status="confirmed"))
    repo.save(make_booking(user_id=3, status="cancelled"))
    repo.save(make_booking(user_id=4, status="payment_failed"))

    assert repo.count_holding(1) == 2


def test_find_holding_for_user_event_ignores_cancelled(tmp_path):
    repo = BookingRepository(str(tmp_path / "t.db"))
    repo.save(make_booking(status="cancelled"))

    assert repo.find_holding_for_user_event(3, 1) is None

    repo.save(make_booking(status="confirmed"))
    assert repo.find_holding_for_user_event(3, 1) is not None


def test_list_by_user_and_list_holding_for_event(tmp_path):
    repo = BookingRepository(str(tmp_path / "t.db"))
    repo.save(make_booking(user_id=3, event_id=1, status="confirmed"))
    repo.save(make_booking(user_id=3, event_id=2, status="cancelled"))
    repo.save(make_booking(user_id=4, event_id=1, status="pending_payment"))

    assert len(repo.list_by_user(3)) == 2
    assert len(repo.list_holding_for_event(1)) == 2


def test_payment_save_find_and_update(tmp_path):
    repo = PaymentRepository(str(tmp_path / "t.db"))
    payment_id = repo.save(
        {"booking_id": 11, "amount": 200.0, "status": "success", "reference": "TXN-1"}
    )

    repo.update_status(payment_id, "refunded")

    assert repo.find_by_booking(11)["status"] == "refunded"
    assert repo.find_by_booking(999) is None


def test_notification_save_and_list_newest_first(tmp_path):
    repo = NotificationRepository(str(tmp_path / "t.db"))
    repo.save({"user_id": 3, "message": "first"})
    repo.save({"user_id": 3, "message": "second"})
    repo.save({"user_id": 4, "message": "other user"})

    messages = [n["message"] for n in repo.list_for_user(3)]

    assert messages == ["second", "first"]
