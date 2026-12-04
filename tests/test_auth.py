"""Authentication tests: registration, login, duplicates and hashing."""
from __future__ import annotations

import pytest

from src.authentication.auth import authenticate_user, register_user, reset_password
from src.database.repository import get_repository
from src.utilities.validators import ValidationError

GOOD_PASSWORD = "Farm12345"


def _register(**overrides):
    payload = {
        "full_name": "Ravi Kumar",
        "email": "ravi@example.com",
        "username": "ravi",
        "password": GOOD_PASSWORD,
        "confirm_password": GOOD_PASSWORD,
        "phone": "9876543210",
        "state": "Maharashtra",
        "district": "Pune",
        "language": "English",
    }
    payload.update(overrides)
    return register_user(**payload)


def test_registration_and_login_by_username():
    user = _register()
    assert user["username"] == "ravi"
    assert authenticate_user("ravi", GOOD_PASSWORD) is not None


def test_login_by_email():
    _register()
    assert authenticate_user("ravi@example.com", GOOD_PASSWORD) is not None


def test_password_is_hashed_not_plaintext():
    _register()
    stored = get_repository().get_user_by_login("ravi")
    assert stored["password_hash"] != GOOD_PASSWORD
    assert stored["password_hash"].startswith("$2")


def test_wrong_password_returns_none():
    _register()
    assert authenticate_user("ravi", "WrongPass123") is None


def test_unknown_user_returns_none():
    assert authenticate_user("nobody", GOOD_PASSWORD) is None


def test_duplicate_username_rejected():
    _register()
    with pytest.raises(ValidationError):
        _register(email="other@example.com")


def test_duplicate_email_rejected():
    _register()
    with pytest.raises(ValidationError):
        _register(username="other", email="ravi@example.com")


def test_weak_password_rejected():
    with pytest.raises(ValidationError):
        _register(password="short", confirm_password="short")


def test_mismatched_passwords_rejected():
    with pytest.raises(ValidationError):
        _register(confirm_password="Different123")


def test_invalid_email_rejected():
    with pytest.raises(ValidationError):
        _register(email="not-an-email")


def test_password_reset_flow():
    _register()
    reset_password("ravi", "NewPass123", "NewPass123")
    assert authenticate_user("ravi", "NewPass123") is not None
    assert authenticate_user("ravi", GOOD_PASSWORD) is None
