"""Input validation helpers shared by the UI and the service layer."""
from __future__ import annotations

import re

# Feature ranges derived from the training dataset (see model_metadata.json).
FEATURE_RANGES = {
    "N": (0.0, 140.0),
    "P": (0.0, 145.0),
    "K": (0.0, 205.0),
    "temperature": (0.0, 50.0),
    "humidity": (0.0, 100.0),
    "ph": (0.0, 14.0),
    "rainfall": (0.0, 500.0),
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,32}$")
PHONE_RE = re.compile(r"^[0-9+\-\s]{6,20}$")


class ValidationError(ValueError):
    """Raised when user supplied data fails validation."""


def validate_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ValidationError("Please enter a valid email address.")
    return email


def validate_username(username: str) -> str:
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise ValidationError(
            "Username must be 3-32 characters and use only letters, numbers, '_' or '.'."
        )
    return username


def validate_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ValidationError("Password must be at least 8 characters long.")
    if password.isdigit() or password.isalpha():
        raise ValidationError("Password must contain both letters and numbers.")
    return password


def validate_phone(phone: str) -> str:
    phone = (phone or "").strip()
    if phone and not PHONE_RE.match(phone):
        raise ValidationError("Please enter a valid phone number or leave it blank.")
    return phone


def validate_feature(name: str, value: float) -> float:
    """Validate a numeric model feature against its documented training range."""
    low, high = FEATURE_RANGES[name]
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be a number.") from None
    if value < low or value > high:
        raise ValidationError(f"{name} must be between {low:g} and {high:g}.")
    return value


def out_of_range_features(values: dict) -> list[str]:
    """Return the list of feature names that fall outside the training range.

    Used to warn (not block) users when their inputs are unusual.
    """
    flagged = []
    for name, (low, high) in FEATURE_RANGES.items():
        if name in values and (values[name] < low or values[name] > high):
            flagged.append(name)
    return flagged
