import os

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-change-me"
    app.config["DATABASE"] = os.path.abspath(
        os.path.join(app.root_path, "..", "events.db")
    )
    if test_config:
        app.config.update(test_config)

    from app.repositories.event_repository import EventRepository
    from app.repositories.user_repository import UserRepository
    from app.routes.auth import auth_bp
    from app.routes.events import events_bp
    from app.services.event_service import EventService
    from app.services.user_service import UserService

    database = app.config["DATABASE"]
    app.extensions["user_service"] = UserService(UserRepository(database))
    app.extensions["event_service"] = EventService(EventRepository(database))

    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)

    return app
