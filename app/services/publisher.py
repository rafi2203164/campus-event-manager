"""Observer pattern: the publisher (subject) tells every subscribed observer."""


class EventPublisher:
    def __init__(self):
        self._observers = {}

    def subscribe(self, event_name, observer):
        self._observers.setdefault(event_name, []).append(observer)

    def publish(self, event_name, payload):
        for observer in list(self._observers.get(event_name, [])):
            observer(payload)
