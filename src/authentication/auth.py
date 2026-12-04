"""User registration, login and Streamlit session management."""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from src.authentication.security import hash_password, verify_password
from src.database.repository import get_repository
from src.utilities.logger import get_logger
from src.utilities.validators import (
    ValidationError,
    validate_email,
    validate_password,
    validate_phone,
    validate_username,
)

logger = get_logger("auth")

SESSION_USER_KEY = "user"


def register_user(
    *,
    full_name: str,
    email: str,
    username: str,
    password: str,
    confirm_password: str,
    phone: str = "",
    state: str = "",
    district: str = "",
    language: str = "English",
) -> dict:
    """Validate and persist a new user. Raises ValidationError on bad input."""
    full_name = (full_name or "").strip()
    if len(full_name) < 3:
        raise ValidationError("Please enter your full name (at least 3 characters).")

    email = validate_email(email)
    username = validate_username(username)
    validate_password(password)
    if password != confirm_password:
        raise ValidationError("Passwords do not match.")
    phone = validate_phone(phone)

    repository = get_repository()
    if repository.get_user_by_login(username):
        raise ValidationError("That username is already taken.")
    if repository.get_user_by_login(email):
        raise ValidationError("An account with that email already exists.")

    user = {
        "full_name": full_name,
        "email": email,
        "username": username,
        "password_hash": hash_password(password),
        "phone": phone,
        "state": (state or "").strip(),
        "district": (district or "").strip(),
        "language": (language or "English").strip(),
        "status": "active",
        "created_at": datetime.now(timezone.utc),
    }
    user_id = repository.create_user(user)
    user["id"] = user_id
    user["user_id"] = user_id

    try:
        repository.upsert_preferences(
            user_id,
            {
                "preferred_location": {"state": user["state"], "district": user["district"]},
                "preferred_language": user["language"],
                "dashboard": {"default_season": "Kharif"},
                "settings": {"theme": "green"},
            },
        )
    except Exception:  # noqa: BLE001 - preferences are non-critical
        logger.warning("Could not create default preferences for %s", username, exc_info=True)

    logger.info("New user registered: %s", username)
    return user


def authenticate_user(login: str, password: str) -> dict | None:
    """Return the user document when credentials are valid, else None."""
    if not login or not password:
        return None
    repository = get_repository()
    user = repository.get_user_by_login(login)
    if not user:
        return None
    if user.get("status") == "disabled":
        raise ValidationError("This account has been disabled. Please contact support.")
    if not verify_password(password, user.get("password_hash", "")):
        return None
    return user


def reset_password(login: str, new_password: str, confirm_password: str) -> None:
    """Reset a password for an existing account.

    Note: without an outbound email service this is an in-app reset that
    requires the account identifier. A production deployment should add a
    verified email token flow.
    """
    if new_password != confirm_password:
        raise ValidationError("Passwords do not match.")
    validate_password(new_password)
    repository = get_repository()
    user = repository.get_user_by_login(login)
    if not user:
        raise ValidationError("No account found for that username or email.")
    repository.update_user(user["id"], {"password_hash": hash_password(new_password)})
    logger.info("Password reset for user id %s", user["id"])


# --------------------------------------------------------------------------
# Streamlit session helpers
# --------------------------------------------------------------------------
def login_session(user: dict) -> None:
    """Store a sanitised user object in the Streamlit session."""
    st.session_state[SESSION_USER_KEY] = {
        "id": user.get("id") or user.get("user_id"),
        "full_name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "username": user.get("username", ""),
        "phone": user.get("phone", ""),
        "state": user.get("state", ""),
        "district": user.get("district", ""),
        "language": user.get("language", "English"),
    }


def current_user() -> dict | None:
    return st.session_state.get(SESSION_USER_KEY)


def is_authenticated() -> bool:
    return current_user() is not None


def logout_session() -> None:
    """Clear user-specific session state."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state["page"] = "dashboard"
