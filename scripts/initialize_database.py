"""Initialise the CropSense AI database.

Creates the required MongoDB collections/indexes and verifies connectivity.
Usage:
    python scripts/initialize_database.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings  # noqa: E402
from src.database.repository import database_status, get_repository  # noqa: E402


def main() -> int:
    print("CropSense AI - database initialisation")
    print(f"Configured database name: {settings.DATABASE_NAME}")

    repository = get_repository()  # triggers connection + index creation
    status = database_status()

    print(f"Backend: {status['mode']}")
    print(f"Status : {status['message']}")

    if status["mode"] == "mongodb":
        print("Collections ensured: users, predictions, reports, user_preferences")
        print("Indexes ensured: unique username/email, prediction/report lookups")
    else:
        print("Local fallback store initialised at:", settings.LOCAL_STORE_PATH)
        print("To use MongoDB Atlas, set MONGODB_URI in your .env file.")

    # Sanity check that the model is present.
    if settings.MODEL_PATH.exists():
        print(f"Model present: {settings.MODEL_PATH}")
    else:
        print("Model missing - run: python scripts/train_model.py")

    print("\nDatabase initialisation complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
