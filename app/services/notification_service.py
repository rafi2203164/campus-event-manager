class NotificationService:
    def __init__(self, repository):
        self.repository = repository

    def register(self, publisher):
        """Observer: subscribe to everything users should be told about."""
        publisher.subscribe("booking_confirmed", self._on_booking_confirmed)
        publisher.subscribe("booking_cancelled", self._on_booking_cancelled)
        publisher.subscribe("event_approved", self._on_event_approved)
        publisher.subscribe("event_rejected", self._on_event_rejected)

    def notify(self, user_id, message):
        self.repository.save({"user_id": user_id, "message": message})

    def list_for_user(self, user_id):
        return self.repository.list_for_user(user_id)

    def _on_booking_confirmed(self, payload):
        booking, event = payload["booking"], payload["event"]
        self.notify(
            booking["user_id"],
            "Your booking #" + str(booking["id"]) + " for '" + event["title"]
            + "' is confirmed.",
        )

    def _on_booking_cancelled(self, payload):
        booking, event = payload["booking"], payload["event"]
        self.notify(
            booking["user_id"],
            "Your booking #" + str(booking["id"]) + " for '" + event["title"]
            + "' was cancelled. " + payload["reason"] + ".",
        )

    def _on_event_approved(self, payload):
        event = payload["event"]
        self.notify(
            event["organizer_id"],
            "Your event '" + event["title"] + "' was approved and is now public.",
        )

    def _on_event_rejected(self, payload):
        event = payload["event"]
        self.notify(
            event["organizer_id"],
            "Your event '" + event["title"] + "' was rejected by the admin.",
        )
