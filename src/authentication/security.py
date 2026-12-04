"""Password hashing utilities (bcrypt).

Passwords are never stored in plain text and are never logged.
"""
from __future__ import annotations

import bcrypt

from config import settings
from src.utilities.validators import ValidationError, validate_password

_BCRYPT_MAX_BYTES = 72


def _prepare(password: str) -> bytes:
    if not isinstance(password, str):
        raise ValidationError("Password must be text.")
    return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]


def hash_password(password: str) -> str:
    """Return a bcrypt hash for the given password."""
    validate_password(password)
    rounds = 12 if settings.PBKDF2_ITERATIONS >= 260000 else 10
    return bcrypt.hashpw(_prepare(password), bcrypt.gensalt(rounds=rounds)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Constant-time verification of a password against its hash."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(_prepare(password), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False
