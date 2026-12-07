from werkzeug.security import generate_password_hash

from app import create_app
from app.repositories.user_repository import UserRepository

EVENT = {
    "title": "Tech Seminar",
    "category": "Seminar",
    "event_date": "2030-01-15",
    "venue": "Auditorium",
    "seats": "2",
    "price": "200",
}


def make_app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


def add_event(app, approve):
    organizer = app.test_client()
    organizer.post("/register", data={"name": "Org", "email": "o@x.com", "password": "secret123", "role": "organizer"})
    organizer.post("/login", data={"email": "o@x.com", "password": "secret123"})
    organizer.post("/events/new", data=EVENT)
    event_id = app.extensions["event_service"].list_pending()[0]["id"]
    if approve:
        app.extensions["event_service"].approve_event(event_id)
    return event_id


def test_api_lists_only_approved_events(tmp_path):
    app = make_app(tmp_path)
    add_event(app, approve=True)

    response = app.test_client().get("/api/events")

    assert response.status_code == 200
    assert response.get_json()[0]["title"] == "Tech Seminar"


def test_api_hides_pending_events(tmp_path):
    app = make_app(tmp_path)
    event_id = add_event(app, approve=False)

    client = app.test_client()

    assert client.get("/api/events").get_json() == []
    assert client.get(f"/api/events/{event_id}").status_code == 404


def test_api_returns_one_approved_event(tmp_path):
    app = make_app(tmp_path)
    event_id = add_event(app, approve=True)

    response = app.test_client().get(f"/api/events/{event_id}")

    assert response.get_json()["venue"] == "Auditorium"


def test_swagger_documentation_page_and_spec_are_available(tmp_path):
    client = make_app(tmp_path).test_client()

    page = client.get("/apidocs/")
    spec = client.get("/apispec_1.json")

    assert page.status_code == 200
    assert "/api/events" in spec.get_json()["paths"]
