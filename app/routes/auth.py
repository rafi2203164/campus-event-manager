from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.routes.decorators import login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    return render_template("index.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")

        if not name or not email or not password:
            flash("All fields are required")
            return render_template("register.html")

        service = current_app.extensions["user_service"]
        try:
            service.register(name, email, password, role)
        except ValueError as error:
            flash(str(error))
            return render_template("register.html")

        flash("Registration successful. Please log in.")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        service = current_app.extensions["user_service"]
        user = service.authenticate(email, password)
        if user is None:
            flash("Invalid email or password")
            return render_template("login.html")

        session["user"] = {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
        }
        return redirect(url_for("auth.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out")
    return redirect(url_for("auth.index"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")
