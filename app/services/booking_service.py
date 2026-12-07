from datetime import date, datetime

from app.services.discounts import select_discount
from app.services.tickets import TicketFactory


class BookingService:
    def __init__(self, repository, event_service, publisher=None, clock=date.today):
        self.repository = repository
        self.event_service = event_service
        self.publisher = publisher
        self.clock = clock

    def register(self, publisher):
        """Observer: when an event is cancelled, cancel every booking for it."""
        publisher.subscribe("event_cancelled", self._on_event_cancelled)

    # ---------- booking ----------
    def seats_left(self, event_id):
        event = self.event_service.get_event(event_id)
        return event["seats"] - self.repository.count_holding(event_id)

    def book(self, user_id, event_id, ticket_type, coupon_code=None):
        event = self.event_service.get_event(event_id)
        if event is None or event["status"] != "approved":
            raise ValueError("Event is not available for booking")

        today = self.clock()
        if self._event_day(event) < today:
            raise ValueError("This event has already taken place")

        ticket = TicketFactory.create(ticket_type)

        if self.repository.find_holding_for_user_event(user_id, event_id):
            raise ValueError("You already have a booking for this event")
        if self.seats_left(event_id) <= 0:
            raise ValueError("This event is full")

        discount = select_discount(event["event_date"], coupon_code, today)
        final_price = discount.apply(ticket.price(event["price"]))

        booking = {
            "event_id": event_id,
            "user_id": user_id,
            "ticket_type": ticket_type,
            "price": final_price,
            "discount": discount.label,
            "status": "pending_payment",
        }
        booking["id"] = self.repository.save(booking)
        return booking

    def get_booking(self, booking_id):
        return self.repository.find_by_id(booking_id)

    def list_for_user(self, user_id):
        bookings = self.repository.list_by_user(user_id)
        for booking in bookings:
            event = self.event_service.get_event(booking["event_id"])
            booking["event_title"] = event["title"] if event else "(deleted event)"
            booking["event_date"] = event["event_date"] if event else ""
        return bookings

    # ---------- payment results ----------
    def confirm(self, booking_id):
        booking = self._get(booking_id)
        if booking["status"] != "pending_payment":
            raise ValueError("Booking is not waiting for payment")
        self.repository.update_status(booking_id, "confirmed")
        booking["status"] = "confirmed"
        event = self.event_service.get_event(booking["event_id"])
        self._publish("booking_confirmed", {"booking": booking, "event": event})
        return booking

    def mark_payment_failed(self, booking_id):
        self._get(booking_id)
        self.repository.update_status(booking_id, "payment_failed")

    # ---------- cancelling ----------
    def cancel(self, user_id, booking_id):
        booking = self._get(booking_id)
        if booking["user_id"] != user_id:
            raise PermissionError("This is not your booking")
        if booking["status"] not in ("pending_payment", "confirmed"):
            raise ValueError("This booking cannot be cancelled")

        event = self.event_service.get_event(booking["event_id"])
        if self._event_day(event) < self.clock():
            raise ValueError("Past events cannot be cancelled")

        self._cancel(booking, event, reason="You cancelled it")
        return booking

    def _cancel(self, booking, event, reason):
        was_confirmed = booking["status"] == "confirmed"
        self.repository.update_status(booking["id"], "cancelled")
        booking["status"] = "cancelled"
        self._publish(
            "booking_cancelled",
            {
                "booking": booking,
                "event": event,
                "was_confirmed": was_confirmed,
                "reason": reason,
            },
        )

    def _on_event_cancelled(self, payload):
        event = payload["event"]
        for booking in self.repository.list_holding_for_event(event["id"]):
            self._cancel(booking, event, reason="The organizer cancelled the event")

    # ---------- helpers ----------
    def _get(self, booking_id):
        booking = self.repository.find_by_id(booking_id)
        if booking is None:
            raise ValueError("Booking not found")
        return booking

    def _event_day(self, event):
        return datetime.strptime(event["event_date"], "%Y-%m-%d").date()

    def _publish(self, name, payload):
        if self.publisher is not None:
            self.publisher.publish(name, payload)
