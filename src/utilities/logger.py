"""Application-wide logging.

Technical errors are always written to a rotating log file so the UI can show a
friendly message while the full traceback remains available for debugging.
"""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from config import settings

_LOGGER_NAME = "cropsense"
_configured = False


def _configure() -> None:
    global _configured
    if _configured:
        return

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )

    file_handler = RotatingFileHandler(
        settings.LOG_DIR / "cropsense.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    _configured = True


def get_logger(name: str = "app") -> logging.Logger:
    """Return a child logger that writes to the shared rotating log file."""
    _configure()
    return logging.getLogger(f"{_LOGGER_NAME}.{name}")
