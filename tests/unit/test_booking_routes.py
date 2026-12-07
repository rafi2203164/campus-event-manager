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
GOOD_CARD = "4111111111111111"
DECLINED_CARD = "4111111111110000"


def make_app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


def login_as(app, name, email, role):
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


def setup_event(app, **changes):
    """Organizer creates an event and the admin approves it. Returns the event id."""
    organizer = login_as(app, "Org", "org@example.com", "organizer")
    admin = login_as(app, "Admin", "admin@example.com", "admin")
    organizer.post("/events/new", data={**EVENT, **changes})
    event_id = app.extensions["event_service"].list_pending()[0]["id"]
    admin.post(f"/admin/events/{event_id}/approve")
    return event_id, organizer, admin


def book(client, event_id, ticket_type="standard", coupon=""):
    return client.post(
        f"/events/{event_id}/book",
        data={"ticket_type": ticket_type, "coupon": coupon},
        follow_redirects=True,
    )


def pay(client, booking_id, card=GOOD_CARD):
    return client.post(
        f"/bookings/{booking_id}/pay", data={"card_number": card}, follow_redirects=True
    )


def first_booking_id(app, user_id=None):
    repo = app.extensions["booking_service"].repository
    return repo.list_by_user(user_id or 3)[0]["id"]


def test_student_books_ticket_and_reaches_payment_page(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")

    response = book(student, event_id)

    assert b"Payment" in response.data
    assert b"Amount to pay" in response.data
    assert b"Early bird 10%" in response.data
    assert b"180.0" in response.data


def test_successful_payment_confirms_booking_and_sends_notification(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id)

    response = pay(student, first_booking_id(app))

    assert b"Payment successful" in response.data
    assert b"confirmed" in response.data
    notifications = student.get("/notifications")
    assert b"is confirmed" in notifications.data


def test_declined_card_fails_and_releases_the_seat(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app, seats="1")
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id)

    response = pay(student, first_booking_id(app), DECLINED_CARD)

    assert b"Payment failed" in response.data
    assert app.extensions["booking_service"].seats_left(event_id) == 1


def test_full_event_cannot_be_booked(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app, seats="1")
    first = login_as(app, "One", "one@example.com", "student")
    second = login_as(app, "Two", "two@example.com", "student")
    book(first, event_id)
    pay(first, first_booking_id(app))

    detail = second.get(f"/events/{event_id}")
    response = book(second, event_id)

    assert b"This event is full" in detail.data
    assert b"This event is full" in response.data


def test_cancel_confirmed_booking_refunds_payment(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id)
    booking_id = first_booking_id(app)
    pay(student, booking_id)

    response = student.post(f"/bookings/{booking_id}/cancel", follow_redirects=True)

    assert b"Booking cancelled" in response.data
    payment = app.extensions["payment_service"].get_payment(booking_id)
    assert payment["status"] == "refunded"
    assert app.extensions["booking_service"].seats_left(event_id) == 2


def test_coupon_is_applied_to_the_price(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")

    response = book(student, event_id, coupon="RUET15")

    assert b"Coupon RUET15" in response.data
    assert b"170.0" in response.data


def test_invalid_coupon_shows_error(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")

    response = book(student, event_id, coupon="FAKE")

    assert b"Invalid coupon code" in response.data


def test_free_ticket_is_confirmed_without_card(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id, ticket_type="free")

    response = pay(student, first_booking_id(app), card="")

    assert b"Payment successful" in response.data


def test_organizer_cannot_book_a_ticket(tmp_path):
    app = make_app(tmp_path)
    event_id, organizer, _ = setup_event(app)

    response = organizer.post(
        f"/events/{event_id}/book", data={"ticket_type": "standard"}
    )

    assert response.status_code == 403


def test_anonymous_user_is_sent_to_login_when_booking(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)

    response = app.test_client().post(
        f"/events/{event_id}/book", data={"ticket_type": "standard"}
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_cannot_pay_for_another_students_booking(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    owner = login_as(app, "One", "one@example.com", "student")
    other = login_as(app, "Two", "two@example.com", "student")
    book(owner, event_id)

    response = other.post(
        f"/bookings/{first_booking_id(app)}/pay", data={"card_number": GOOD_CARD}
    )

    assert response.status_code == 403


def test_organizer_cancelling_event_cancels_and_refunds_bookings(tmp_path):
    app = make_app(tmp_path)
    event_id, organizer, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id)
    booking_id = first_booking_id(app)
    pay(student, booking_id)

    organizer.post(f"/events/{event_id}/cancel")

    booking = app.extensions["booking_service"].get_booking(booking_id)
    payment = app.extensions["payment_service"].get_payment(booking_id)
    notifications = student.get("/notifications")
    assert booking["status"] == "cancelled"
    assert payment["status"] == "refunded"
    assert b"The organizer cancelled the event" in notifications.data


def test_admin_approval_notifies_the_organizer(tmp_path):
    app = make_app(tmp_path)
    event_id, organizer, _ = setup_event(app)

    response = organizer.get("/notifications")

    assert b"was approved" in response.data


def test_my_bookings_lists_the_students_bookings(tmp_path):
    app = make_app(tmp_path)
    event_id, _, _ = setup_event(app)
    student = login_as(app, "Stu", "stu@example.com", "student")
    book(student, event_id)

    response = student.get("/my-bookings")

    assert b"Tech Seminar" in response.data
    assert b"pending_payment" in response.data
