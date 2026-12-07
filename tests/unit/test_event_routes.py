from werkzeug.security import generate_password_hash

from app import create_app
from app.repositories.user_repository import UserRepository

EVENT = {
    "title": "Tech Seminar",
    "category": "Seminar",
    "event_date": "2026-12-20",
    "venue": "Auditorium",
    "seats": "50",
    "price": "200",
}


def make_app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


def login_as(app, name, email, role):
    """Return a test client logged in with the given role."""
    client = app.test_client()
    if role == "admin":
        UserRepository(app.config["DATABASE"]).save(
            {
                "name": name,
                "email": email,
                "password_hash": generate_password_hash("secret123"),
                "role": "admin",
            }
        )
    else:
        client.post(
            "/register",
            data={"name": name, "email": email, "password": "secret123", "role": role},
        )
    client.post("/login", data={"email": email, "password": "secret123"})
    return client


def create_event(client, **changes):
    return client.post("/events/new", data={**EVENT, **changes}, follow_redirects=True)


def create_approved_event(app, organizer, admin, **changes):
    create_event(organizer, **changes)
    pending = app.extensions["event_service"].list_pending()
    event_id = pending[-1]["id"]
    admin.post(f"/admin/events/{event_id}/approve")
    return event_id


def test_organizer_creates_event_and_sees_it_in_my_events(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")

    response = create_event(organizer)

    assert b"Event submitted for approval" in response.data
    assert b"Tech Seminar" in response.data
    assert b"pending" in response.data


def test_pending_event_is_not_in_public_list(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    create_event(organizer)

    response = app.test_client().get("/events")

    assert b"Tech Seminar" not in response.data


def test_admin_approves_event_and_it_becomes_public(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    admin = login_as(app, "Admin", "admin@example.com", "admin")
    create_event(organizer)

    response = admin.get("/admin/events")
    assert b"Tech Seminar" in response.data

    event_id = app.extensions["event_service"].list_pending()[0]["id"]
    admin.post(f"/admin/events/{event_id}/approve")
    public = app.test_client().get("/events")

    assert b"Tech Seminar" in public.data


def test_admin_rejects_event_and_it_stays_hidden(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    admin = login_as(app, "Admin", "admin@example.com", "admin")
    create_event(organizer)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]

    admin.post(f"/admin/events/{event_id}/reject")
    public = app.test_client().get("/events")

    assert b"Tech Seminar" not in public.data


def test_student_cannot_open_create_event_page(tmp_path):
    app = make_app(tmp_path)
    student = login_as(app, "Stu", "stu@example.com", "student")

    response = student.get("/events/new")

    assert response.status_code == 403


def test_student_cannot_open_admin_page(tmp_path):
    app = make_app(tmp_path)
    student = login_as(app, "Stu", "stu@example.com", "student")

    response = student.get("/admin/events")

    assert response.status_code == 403


def test_anonymous_user_is_sent_to_login_for_create_page(tmp_path):
    app = make_app(tmp_path)

    response = app.test_client().get("/events/new")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_search_by_title_filters_events(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    admin = login_as(app, "Admin", "admin@example.com", "admin")
    create_approved_event(app, organizer, admin, title="Tech Seminar")
    create_approved_event(
        app, organizer, admin, title="Cultural Night", category="Cultural"
    )

    response = app.test_client().get("/events?q=Cultural")

    assert b"Cultural Night" in response.data
    assert b"Tech Seminar" not in response.data


def test_search_by_category_filters_events(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    admin = login_as(app, "Admin", "admin@example.com", "admin")
    create_approved_event(app, organizer, admin, title="Tech Seminar")
    create_approved_event(
        app, organizer, admin, title="Football Day", category="Sports"
    )

    response = app.test_client().get("/events?category=Sports")

    assert b"Football Day" in response.data
    assert b"Tech Seminar" not in response.data


def test_invalid_seats_show_error_and_save_nothing(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")

    response = create_event(organizer, seats="0")

    assert b"Seats must be greater than 0" in response.data
    assert app.extensions["event_service"].list_pending() == []


def test_pending_event_detail_is_hidden_from_public(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    create_event(organizer)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]

    public = app.test_client().get(f"/events/{event_id}")
    owner = organizer.get(f"/events/{event_id}")

    assert public.status_code == 404
    assert owner.status_code == 200


def test_other_organizer_cannot_edit_event(tmp_path):
    app = make_app(tmp_path)
    owner = login_as(app, "Org", "org@example.com", "organizer")
    other = login_as(app, "Other", "other@example.com", "organizer")
    create_event(owner)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]

    response = other.post(f"/events/{event_id}/edit", data={**EVENT, "title": "Hacked"})

    assert response.status_code == 403


def test_organizer_edits_own_event(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    create_event(organizer)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]

    response = organizer.post(
        f"/events/{event_id}/edit",
        data={**EVENT, "title": "Updated Seminar"},
        follow_redirects=True,
    )

    assert b"Event updated" in response.data
    assert b"Updated Seminar" in response.data


def test_organizer_cancels_own_event(tmp_path):
    app = make_app(tmp_path)
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    create_event(organizer)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]

    response = organizer.post(f"/events/{event_id}/cancel", follow_redirects=True)

    assert b"Event cancelled" in response.data
    assert b"cancelled" in response.data
