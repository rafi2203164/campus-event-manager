from unittest.mock import Mock

import pytest
from werkzeug.security import generate_password_hash

from app.services.user_service import UserService


def test_register_saves_user_with_hashed_password():
    repo = Mock()
    repo.find_by_email.return_value = None
    service = UserService(repo)

    user = service.register("Rafi", "rafi@example.com", "secret123")

    assert user["email"] == "rafi@example.com"
    assert user["password_hash"] != "secret123"
    repo.save.assert_called_once()


def test_register_rejects_duplicate_email():
    repo = Mock()
    repo.find_by_email.return_value = {"email": "rafi@example.com"}
    service = UserService(repo)

    with pytest.raises(ValueError):
        service.register("Rafi", "rafi@example.com", "secret123")

    repo.save.assert_not_called()


def test_register_rejects_short_password():
    repo = Mock()
    repo.find_by_email.return_value = None
    service = UserService(repo)

    with pytest.raises(ValueError, match="at least 8"):
        service.register("Rafi", "rafi@example.com", "short")

    repo.save.assert_not_called()


def test_register_organizer_role():
    repo = Mock()
    repo.find_by_email.return_value = None
    service = UserService(repo)

    user = service.register("Org", "org@example.com", "secret123", role="organizer")

    assert user["role"] == "organizer"


def test_register_rejects_admin_role():
    repo = Mock()
    repo.find_by_email.return_value = None
    service = UserService(repo)

    with pytest.raises(ValueError, match="Invalid role"):
        service.register("Eve", "eve@example.com", "secret123", role="admin")

    repo.save.assert_not_called()


def test_authenticate_returns_user_for_correct_password():
    repo = Mock()
    repo.find_by_email.return_value = {
        "id": 1,
        "email": "rafi@example.com",
        "password_hash": generate_password_hash("secret123"),
    }
    service = UserService(repo)

    user = service.authenticate("rafi@example.com", "secret123")

    assert user["id"] == 1


def test_authenticate_returns_none_for_wrong_password():
    repo = Mock()
    repo.find_by_email.return_value = {
        "id": 1,
        "email": "rafi@example.com",
        "password_hash": generate_password_hash("secret123"),
    }
    service = UserService(repo)

    assert service.authenticate("rafi@example.com", "wrong-password") is None


def test_authenticate_returns_none_for_unknown_email():
    repo = Mock()
    repo.find_by_email.return_value = None
    service = UserService(repo)

    assert service.authenticate("nobody@example.com", "secret123") is None
