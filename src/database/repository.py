"""Repository factory and public database API.

MongoDB Atlas is tried first. If it is not configured, forced off, or
unreachable, the local JSON fallback is used so the application keeps working.
The chosen backend is cached for the process lifetime.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from config import settings
from src.database.local_store import LocalRepository
from src.database.mongo import DatabaseUnavailableError, MongoRepository, ping
from src.utilities.logger import get_logger

logger = get_logger("database")

_CACHED = None
_STATUS: dict[str, Any] = {"mode": "unknown", "message": "not initialised"}


@lru_cache(maxsize=1)
def _choose_backend():
    global _STATUS
    if settings.FORCE_LOCAL_STORE:
        _STATUS = {"mode": "local", "message": "Local fallback store forced via CROPSENSE_FORCE_LOCAL."}
        return LocalRepository()

    if not settings.MONGODB_URI:
        _STATUS = {
            "mode": "local",
            "message": "MONGODB_URI not configured - using local fallback store. "
            "Copy .env.example to .env and add your MongoDB Atlas URI.",
        }
        return LocalRepository()

    reachable, message = ping()
    if not reachable:
        _STATUS = {
            "mode": "local",
            "message": f"{message} Using local fallback store instead.",
        }
        return LocalRepository()

    try:
        repository = MongoRepository()
    except Exception as exc:  # noqa: BLE001
        logger.exception("MongoDB initialisation failed; falling back to local store")
        _STATUS = {"mode": "local", "message": f"MongoDB init failed ({exc}). Using local fallback."}
        return LocalRepository()

    _STATUS = {"mode": "mongodb", "message": f"Connected to MongoDB Atlas ({settings.DATABASE_NAME})."}
    return repository


def get_repository():
    """Return the active repository (MongoDB Atlas or local fallback)."""
    return _choose_backend()


def database_status() -> dict[str, Any]:
    """Return backend information for display in the UI."""
    get_repository()
    return dict(_STATUS)


def is_using_mongodb() -> bool:
    return get_repository().name == "mongodb"


def reset_backend() -> None:
    """Clear the cached backend (used by tests)."""
    global _STATUS
    _choose_backend.cache_clear()
    _STATUS = {"mode": "unknown", "message": "not initialised"}
