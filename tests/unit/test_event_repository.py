from app.repositories.event_repository import EventRepository


def make_event(**changes):
    event = {
        "title": "Tech Seminar",
        "category": "Seminar",
        "event_date": "2026-12-20",
        "venue": "Auditorium",
        "seats": 50,
        "price": 200.0,
        "organizer_id": 5,
        "status": "approved",
    }
    event.update(changes)
    return event


def make_repo(tmp_path):
    return EventRepository(str(tmp_path / "test.db"))


def test_save_and_find_event(tmp_path):
    repo = make_repo(tmp_path)

    event_id = repo.save(make_event())
    found = repo.find_by_id(event_id)

    assert found["title"] == "Tech Seminar"
    assert found["seats"] == 50
    assert found["status"] == "approved"


def test_find_missing_event_returns_none(tmp_path):
    repo = make_repo(tmp_path)

    assert repo.find_by_id(999) is None


def test_update_changes_only_given_fields(tmp_path):
    repo = make_repo(tmp_path)
    event_id = repo.save(make_event())

    repo.update(event_id, {"title": "New Title", "status": "cancelled"})
    found = repo.find_by_id(event_id)

    assert found["title"] == "New Title"
    assert found["status"] == "cancelled"
    assert found["venue"] == "Auditorium"


def test_update_rejects_unknown_column(tmp_path):
    repo = make_repo(tmp_path)
    event_id = repo.save(make_event())

    import pytest

    with pytest.raises(ValueError):
        repo.update(event_id, {"organizer_id": 99})


def test_search_filters_by_status_title_category_and_date(tmp_path):
    repo = make_repo(tmp_path)
    repo.save(make_event(title="Tech Seminar"))
    repo.save(make_event(title="Cultural Night", category="Cultural", event_date="2026-12-25"))
    repo.save(make_event(title="Secret Draft", status="pending"))

    approved = repo.search(status="approved")
    by_title = repo.search(title="Tech")
    by_category = repo.search(category="Cultural")
    by_date = repo.search(event_date="2026-12-25")

    assert len(approved) == 2
    assert [e["title"] for e in by_title] == ["Tech Seminar"]
    assert [e["title"] for e in by_category] == ["Cultural Night"]
    assert [e["title"] for e in by_date] == ["Cultural Night"]


def test_search_by_organizer(tmp_path):
    repo = make_repo(tmp_path)
    repo.save(make_event(organizer_id=5))
    repo.save(make_event(organizer_id=6))

    mine = repo.search(organizer_id=5)

    assert len(mine) == 1
