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

from app.routes.decorators import login_required, role_required

bookings_bp = Blueprint("bookings", __name__)


def booking_service():
    return current_app.extensions["booking_service"]


def payment_service():
    return current_app.extensions["payment_service"]


@bookings_bp.route("/events/<int:event_id>/book", methods=["POST"])
@role_required("student")
def book_event(event_id):
    ticket_type = request.form.get("ticket_type", "")
    coupon = request.form.get("coupon", "")
    try:
        booking = booking_service().book(
            session["user"]["id"], event_id, ticket_type, coupon
        )
    except ValueError as error:
        flash(str(error))
        return redirect(url_for("events.event_detail", event_id=event_id))
    return redirect(url_for("bookings.pay", booking_id=booking["id"]))


@bookings_bp.route("/bookings/<int:booking_id>/pay", methods=["GET", "POST"])
@role_required("student")
def pay(booking_id):
    booking = booking_service().get_booking(booking_id)
    if booking is None:
        abort(404)
    if booking["user_id"] != session["user"]["id"]:
        abort(403)
    if booking["status"] != "pending_payment":
        flash("This booking is not waiting for payment")
        return redirect(url_for("bookings.my_bookings"))

    if request.method == "POST":
        card_number = request.form.get("card_number", "")
        try:
            payment = payment_service().pay(
                session["user"]["id"], booking_id, card_number
            )
        except PermissionError:
            abort(403)
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("bookings.my_bookings"))

        if payment["status"] == "success":
            flash("Payment successful. Your booking is confirmed.")
        else:
            flash("Payment failed. Your seat was released. Please book again.")
        return redirect(url_for("bookings.my_bookings"))

    return render_template("pay.html", booking=booking)


@bookings_bp.route("/my-bookings")
@role_required("student")
def my_bookings():
    bookings = booking_service().list_for_user(session["user"]["id"])
    return render_template("my_bookings.html", bookings=bookings)


@bookings_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@role_required("student")
def cancel_booking(booking_id):
    try:
        booking_service().cancel(session["user"]["id"], booking_id)
    except PermissionError:
        abort(403)
    except ValueError as error:
        flash(str(error))
    else:
        flash("Booking cancelled")
    return redirect(url_for("bookings.my_bookings"))


@bookings_bp.route("/notifications")
@login_required
def notifications():
    service = current_app.extensions["notification_service"]
    items = service.list_for_user(session["user"]["id"])
    return render_template("notifications.html", notifications=items)
