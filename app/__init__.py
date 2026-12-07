import os
from datetime import date

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-change-me"
    app.config["DATABASE"] = os.path.abspath(
        os.path.join(app.root_path, "..", "events.db")
    )
    app.config["CLOCK"] = date.today
    if test_config:
        app.config.update(test_config)

    from app.repositories.booking_repository import BookingRepository
    from app.repositories.event_repository import EventRepository
    from app.repositories.notification_repository import NotificationRepository
    from app.repositories.payment_repository import PaymentRepository
    from app.repositories.user_repository import UserRepository
    from app.routes.auth import auth_bp
    from app.routes.api import api_bp
    from app.routes.bookings import bookings_bp
    from app.routes.events import events_bp
    from app.services.booking_service import BookingService
    from app.services.event_service import EventService
    from app.services.notification_service import NotificationService
    from app.services.payment_service import FakePaymentGateway, PaymentService
    from app.services.publisher import EventPublisher
    from app.services.user_service import UserService

    database = app.config["DATABASE"]
    publisher = EventPublisher()

    event_service = EventService(EventRepository(database), publisher)
    booking_service = BookingService(
        BookingRepository(database), event_service, publisher, app.config["CLOCK"]
    )
    payment_service = PaymentService(
        PaymentRepository(database),
        booking_service,
        app.config.get("PAYMENT_GATEWAY") or FakePaymentGateway(),
        publisher,
    )
    notification_service = NotificationService(NotificationRepository(database))

    # Observers subscribe to the publisher
    booking_service.register(publisher)
    payment_service.register(publisher)
    notification_service.register(publisher)

    app.extensions["user_service"] = UserService(UserRepository(database))
    app.extensions["event_service"] = event_service
    app.extensions["booking_service"] = booking_service
    app.extensions["payment_service"] = payment_service
    app.extensions["notification_service"] = notification_service

    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(api_bp)

    from flasgger import Swagger

    Swagger(app)

    return app
