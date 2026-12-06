from app import create_app
from app.routes.decorators import role_required

USER = {"name": "Rafi", "email": "rafi@example.com", "password": "secret123"}


def make_app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})


def register_and_login(client):
    client.post("/register", data=USER)
    return client.post(
        "/login",
        data={"email": USER["email"], "password": USER["password"]},
        follow_redirects=True,
    )


def test_login_page_loads(tmp_path):
    client = make_app(tmp_path).test_client()

    response = client.get("/login")

    assert response.status_code == 200
    assert b"Login" in response.data


def test_login_with_correct_password_shows_dashboard(tmp_path):
    client = make_app(tmp_path).test_client()

    response = register_and_login(client)

    assert response.status_code == 200
    assert b"Dashboard" in response.data
    assert b"Rafi" in response.data


def test_login_with_wrong_password_shows_error(tmp_path):
    client = make_app(tmp_path).test_client()
    client.post("/register", data=USER)

    response = client.post(
        "/login", data={"email": USER["email"], "password": "wrong-password"}
    )

    assert b"Invalid email or password" in response.data


def test_dashboard_requires_login(tmp_path):
    client = make_app(tmp_path).test_client()

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_ends_the_session(tmp_path):
    client = make_app(tmp_path).test_client()
    register_and_login(client)

    client.get("/logout")
    response = client.get("/dashboard")

    assert response.status_code == 302


def test_register_form_rejects_admin_role(tmp_path):
    client = make_app(tmp_path).test_client()

    response = client.post("/register", data={**USER, "role": "admin"})

    assert b"Invalid role" in response.data


def test_role_required_blocks_wrong_role(tmp_path):
    app = make_app(tmp_path)

    @app.route("/_admin_only")
    @role_required("admin")
    def admin_only():
        return "secret admin page"

    client = app.test_client()
    register_and_login(client)

    response = client.get("/_admin_only")

    assert response.status_code == 403


def test_role_required_allows_right_role(tmp_path):
    app = make_app(tmp_path)

    @app.route("/_admin_only")
    @role_required("admin")
    def admin_only():
        return "secret admin page"

    client = app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "name": "Admin", "email": "a@b.com", "role": "admin"}

    response = client.get("/_admin_only")

    assert response.status_code == 200
