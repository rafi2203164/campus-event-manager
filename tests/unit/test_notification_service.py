from unittest.mock import Mock

from app.services.notification_service import NotificationService
from app.services.publisher import EventPublisher


def make_service():
    repo = Mock()
    return NotificationService(repo), repo


def test_booking_confirmed_notifies_the_student():
    service, repo = make_service()

    service._on_booking_confirmed(
        {"booking": {"id": 11, "user_id": 3}, "event": {"title": "Tech Seminar"}}
    )

    saved = repo.save.call_args[0][0]
    assert saved["user_id"] == 3
    assert "confirmed" in saved["message"]
    assert "Tech Seminar" in saved["message"]


def test_booking_cancelled_notifies_with_reason():
    service, repo = make_service()

    service._on_booking_cancelled(
        {
            "booking": {"id": 11, "user_id": 3},
            "event": {"title": "Tech Seminar"},
            "reason": "The organizer cancelled the event",
        }
    )

    saved = repo.save.call_args[0][0]
    assert "cancelled" in saved["message"]
    assert "organizer cancelled" in saved["message"]


def test_event_approved_notifies_the_organizer():
    service, repo = make_service()

    service._on_event_approved({"event": {"title": "Tech Seminar", "organizer_id": 9}})

    saved = repo.save.call_args[0][0]
    assert saved["user_id"] == 9
    assert "approved" in saved["message"]


def test_event_rejected_notifies_the_organizer():
    service, repo = make_service()

    service._on_event_rejected({"event": {"title": "Tech Seminar", "organizer_id": 9}})

    saved = repo.save.call_args[0][0]
    assert saved["user_id"] == 9
    assert "rejected" in saved["message"]


def test_register_subscribes_to_the_publisher():
    service, repo = make_service()
    publisher = EventPublisher()
    service.register(publisher)

    publisher.publish("event_approved", {"event": {"title": "T", "organizer_id": 1}})

    repo.save.assert_called_once()


def test_list_for_user_reads_from_repository():
    service, repo = make_service()
    repo.list_for_user.return_value = [{"message": "hello"}]

    assert service.list_for_user(3) == [{"message": "hello"}]
    repo.list_for_user.assert_called_once_with(3)
