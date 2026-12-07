from unittest.mock import Mock

import pytest

from app.services.event_service import EventService

VALID = {
    "title": "Tech Seminar",
    "category": "Seminar",
    "event_date": "2026-12-20",
    "venue": "Auditorium",
    "seats": "50",
    "price": "200",
}


def make_service(event=None):
    repo = Mock()
    repo.find_by_id.return_value = event
    repo.save.return_value = 7
    return EventService(repo), repo


def make_event(**changes):
    event = {
        "id": 1,
        "title": "Tech Seminar",
        "category": "Seminar",
        "event_date": "2026-12-20",
        "venue": "Auditorium",
        "seats": 50,
        "price": 200.0,
        "organizer_id": 5,
        "status": "pending",
    }
    event.update(changes)
    return event


def test_create_event_saves_pending_event():
    service, repo = make_service()

    event = service.create_event(5, **VALID)

    assert event["status"] == "pending"
    assert event["organizer_id"] == 5
    assert event["seats"] == 50
    assert event["id"] == 7
    repo.save.assert_called_once()


@pytest.mark.parametrize(
    "field, bad_value, message",
    [
        ("seats", "0", "greater than 0"),
        ("seats", "abc", "whole number"),
        ("price", "-5", "negative"),
        ("event_date", "20-12-2026", "YYYY-MM-DD"),
        ("category", "Party", "Invalid category"),
        ("title", "   ", "required"),
    ],
)
def test_create_event_rejects_invalid_data(field, bad_value, message):
    service, repo = make_service()
    data = {**VALID, field: bad_value}

    with pytest.raises(ValueError, match=message):
        service.create_event(5, **data)

    repo.save.assert_not_called()


def test_create_event_requires_all_fields():
    service, repo = make_service()
    data = {"title": "Only a title"}

    with pytest.raises(ValueError, match="required"):
        service.create_event(5, **data)

    repo.save.assert_not_called()


def test_edit_event_by_owner_updates_fields():
    service, repo = make_service(make_event())

    service.edit_event(5, 1, title="New Title", seats="80")

    repo.update.assert_called_once_with(1, {"title": "New Title", "seats": 80})


def test_edit_event_by_other_organizer_is_forbidden():
    service, repo = make_service(make_event())

    with pytest.raises(PermissionError):
        service.edit_event(99, 1, title="Hacked")

    repo.update.assert_not_called()


def test_edit_cancelled_event_is_rejected():
    service, repo = make_service(make_event(status="cancelled"))

    with pytest.raises(ValueError, match="cancelled"):
        service.edit_event(5, 1, title="Too late")


def test_cancel_event_by_owner_sets_status_cancelled():
    service, repo = make_service(make_event(status="approved"))

    service.cancel_event(5, 1)

    repo.update.assert_called_once_with(1, {"status": "cancelled"})


def test_cancel_event_by_other_organizer_is_forbidden():
    service, repo = make_service(make_event())

    with pytest.raises(PermissionError):
        service.cancel_event(99, 1)

    repo.update.assert_not_called()


def test_approve_pending_event():
    service, repo = make_service(make_event(status="pending"))

    service.approve_event(1)

    repo.update.assert_called_once_with(1, {"status": "approved"})


def test_reject_pending_event():
    service, repo = make_service(make_event(status="pending"))

    service.reject_event(1)

    repo.update.assert_called_once_with(1, {"status": "rejected"})


def test_approve_event_that_is_not_pending_is_rejected():
    service, repo = make_service(make_event(status="approved"))

    with pytest.raises(ValueError, match="pending"):
        service.approve_event(1)

    repo.update.assert_not_called()


def test_approve_missing_event_is_rejected():
    service, repo = make_service(None)

    with pytest.raises(ValueError, match="not found"):
        service.approve_event(1)


def test_list_public_asks_only_for_approved_events():
    service, repo = make_service()
    repo.search.return_value = []

    service.list_public(title="Tech", category="Seminar")

    repo.search.assert_called_once_with(
        status="approved", title="Tech", category="Seminar", event_date=None
    )


# ---------- Observer: events are published ----------
def make_service_with_publisher(event):
    repo = Mock()
    repo.find_by_id.return_value = event
    publisher = Mock()
    return EventService(repo, publisher), repo, publisher


def test_approve_publishes_event_approved():
    service, repo, publisher = make_service_with_publisher(make_event(status="pending"))

    service.approve_event(1)

    name, payload = publisher.publish.call_args[0]
    assert name == "event_approved"
    assert payload["event"]["status"] == "approved"


def test_reject_publishes_event_rejected():
    service, repo, publisher = make_service_with_publisher(make_event(status="pending"))

    service.reject_event(1)

    assert publisher.publish.call_args[0][0] == "event_rejected"


def test_cancel_publishes_event_cancelled():
    service, repo, publisher = make_service_with_publisher(make_event(status="approved"))

    service.cancel_event(5, 1)

    assert publisher.publish.call_args[0][0] == "event_cancelled"
