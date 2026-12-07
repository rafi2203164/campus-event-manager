from datetime import datetime

CATEGORIES = ("Seminar", "Workshop", "Cultural", "Sports")
FIELDS = ("title", "category", "event_date", "venue", "seats", "price")


class EventService:
    def __init__(self, repository, publisher=None):
        self.repository = repository
        self.publisher = publisher

    # ---------- creating and editing ----------
    def create_event(self, organizer_id, **data):
        cleaned = self._clean(data)
        if set(cleaned) != set(FIELDS):
            raise ValueError("All fields are required")

        event = dict(cleaned)
        event["organizer_id"] = organizer_id
        event["status"] = "pending"
        event["id"] = self.repository.save(event)
        return event

    def edit_event(self, organizer_id, event_id, **data):
        event = self._get_owned(organizer_id, event_id)
        if event["status"] == "cancelled":
            raise ValueError("A cancelled event cannot be edited")
        cleaned = self._clean(data)
        self.repository.update(event_id, cleaned)
        return cleaned

    def cancel_event(self, organizer_id, event_id):
        event = self._get_owned(organizer_id, event_id)
        if event["status"] == "cancelled":
            raise ValueError("Event is already cancelled")
        self.repository.update(event_id, {"status": "cancelled"})
        event["status"] = "cancelled"
        self._publish("event_cancelled", {"event": event})

    # ---------- admin review ----------
    def approve_event(self, event_id):
        self._review(event_id, "approved")

    def reject_event(self, event_id):
        self._review(event_id, "rejected")

    def _review(self, event_id, new_status):
        event = self.repository.find_by_id(event_id)
        if event is None:
            raise ValueError("Event not found")
        if event["status"] != "pending":
            raise ValueError("Only pending events can be reviewed")
        self.repository.update(event_id, {"status": new_status})
        event["status"] = new_status
        self._publish("event_" + new_status, {"event": event})

    # ---------- reading ----------
    def get_event(self, event_id):
        return self.repository.find_by_id(event_id)

    def list_public(self, title=None, category=None, event_date=None):
        return self.repository.search(
            status="approved", title=title, category=category, event_date=event_date
        )

    def list_by_organizer(self, organizer_id):
        return self.repository.search(organizer_id=organizer_id)

    def list_pending(self):
        return self.repository.search(status="pending")

    # ---------- helpers ----------
    def _publish(self, name, payload):
        if self.publisher is not None:
            self.publisher.publish(name, payload)

    def _get_owned(self, organizer_id, event_id):
        event = self.repository.find_by_id(event_id)
        if event is None:
            raise ValueError("Event not found")
        if event["organizer_id"] != organizer_id:
            raise PermissionError("This is not your event")
        return event

    def _clean(self, data):
        cleaned = {}
        for key, value in data.items():
            if key not in FIELDS:
                raise ValueError("Unknown field: " + key)
            if key in ("title", "venue"):
                value = str(value).strip()
                if not value:
                    raise ValueError("All fields are required")
            elif key == "category":
                if value not in CATEGORIES:
                    raise ValueError("Invalid category")
            elif key == "event_date":
                try:
                    datetime.strptime(str(value), "%Y-%m-%d")
                except ValueError:
                    raise ValueError("Date must be in YYYY-MM-DD format")
            elif key == "seats":
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    raise ValueError("Seats must be a whole number")
                if value <= 0:
                    raise ValueError("Seats must be greater than 0")
            elif key == "price":
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    raise ValueError("Price must be a number")
                if value < 0:
                    raise ValueError("Price cannot be negative")
            cleaned[key] = value
        return cleaned
