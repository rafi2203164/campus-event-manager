from unittest.mock import Mock

from app.services.publisher import EventPublisher


def test_publish_calls_every_subscribed_observer():
    publisher = EventPublisher()
    first, second = Mock(), Mock()
    publisher.subscribe("booking_confirmed", first)
    publisher.subscribe("booking_confirmed", second)

    publisher.publish("booking_confirmed", {"id": 1})

    first.assert_called_once_with({"id": 1})
    second.assert_called_once_with({"id": 1})


def test_observers_only_hear_the_events_they_subscribed_to():
    publisher = EventPublisher()
    observer = Mock()
    publisher.subscribe("event_cancelled", observer)

    publisher.publish("booking_confirmed", {"id": 1})

    observer.assert_not_called()


def test_publish_without_observers_does_nothing():
    EventPublisher().publish("anything", {})
