from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.routes.decorators import role_required
from app.services.event_service import CATEGORIES
from app.services.tickets import TicketFactory

events_bp = Blueprint("events", __name__)

FORM_FIELDS = ("title", "category", "event_date", "venue", "seats", "price")


def event_service():
    return current_app.extensions["event_service"]


def form_values():
    return {name: request.form.get(name, "") for name in FORM_FIELDS}


# ---------- public pages ----------
@events_bp.route("/events")
def list_events():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    event_date = request.args.get("date", "").strip()

    events = event_service().list_public(
        title=q or None, category=category or None, event_date=event_date or None
    )
    return render_template(
        "events_list.html",
        events=events,
        categories=CATEGORIES,
        q=q,
        category=category,
        event_date=event_date,
    )


@events_bp.route("/events/<int:event_id>")
def event_detail(event_id):
    event = event_service().get_event(event_id)
    if event is None:
        abort(404)

    user = session.get("user")
    is_owner = user is not None and user["id"] == event["organizer_id"]
    is_admin = user is not None and user["role"] == "admin"
    if event["status"] != "approved" and not (is_owner or is_admin):
        abort(404)

    seats_left = current_app.extensions["booking_service"].seats_left(event_id)
    ticket_options = [
        (name, TicketFactory.create(name).price(event["price"]))
        for name in TicketFactory.available_types()
    ]
    return render_template(
        "event_detail.html",
        event=event,
        is_owner=is_owner,
        is_admin=is_admin,
        seats_left=seats_left,
        ticket_options=ticket_options,
    )


# ---------- organizer pages ----------
@events_bp.route("/events/new", methods=["GET", "POST"])
@role_required("organizer")
def create_event():
    if request.method == "POST":
        values = form_values()
        try:
            event_service().create_event(session["user"]["id"], **values)
        except ValueError as error:
            flash(str(error))
            return render_template(
                "event_form.html",
                heading="Create event",
                values=values,
                categories=CATEGORIES,
            )
        flash("Event submitted for approval")
        return redirect(url_for("events.my_events"))

    return render_template(
        "event_form.html", heading="Create event", values={}, categories=CATEGORIES
    )


@events_bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@role_required("organizer")
def edit_event(event_id):
    event = event_service().get_event(event_id)
    if event is None:
        abort(404)
    if event["organizer_id"] != session["user"]["id"]:
        abort(403)

    if request.method == "POST":
        values = form_values()
        try:
            event_service().edit_event(session["user"]["id"], event_id, **values)
        except PermissionError:
            abort(403)
        except ValueError as error:
            flash(str(error))
            return render_template(
                "event_form.html",
                heading="Edit event",
                values=values,
                categories=CATEGORIES,
            )
        flash("Event updated")
        return redirect(url_for("events.my_events"))

    return render_template(
        "event_form.html", heading="Edit event", values=event, categories=CATEGORIES
    )


@events_bp.route("/events/<int:event_id>/cancel", methods=["POST"])
@role_required("organizer")
def cancel_event(event_id):
    try:
        event_service().cancel_event(session["user"]["id"], event_id)
    except PermissionError:
        abort(403)
    except ValueError as error:
        flash(str(error))
    else:
        flash("Event cancelled")
    return redirect(url_for("events.my_events"))


@events_bp.route("/organizer/events")
@role_required("organizer")
def my_events():
    events = event_service().list_by_organizer(session["user"]["id"])
    return render_template("my_events.html", events=events)


# ---------- admin pages ----------
@events_bp.route("/admin/events")
@role_required("admin")
def pending_events():
    return render_template("admin_events.html", events=event_service().list_pending())


@events_bp.route("/admin/events/<int:event_id>/approve", methods=["POST"])
@role_required("admin")
def approve_event(event_id):
    return review(event_id, approve=True)


@events_bp.route("/admin/events/<int:event_id>/reject", methods=["POST"])
@role_required("admin")
def reject_event(event_id):
    return review(event_id, approve=False)


def review(event_id, approve):
    try:
        if approve:
            event_service().approve_event(event_id)
            flash("Event approved")
        else:
            event_service().reject_event(event_id)
            flash("Event rejected")
    except ValueError as error:
        flash(str(error))
    return redirect(url_for("events.pending_events"))
