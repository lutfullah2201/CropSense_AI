"""MongoDB Atlas connection handling and repository implementation.

The connection is created lazily and validated with a ``ping``. Every failure
is logged and surfaced to the caller so the application never pretends that a
write succeeded when it did not.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

from config import settings
from src.utilities.logger import get_logger

logger = get_logger("database.mongo")

_client: Optional[MongoClient] = None


class DatabaseUnavailableError(RuntimeError):
    """Raised when MongoDB cannot be reached or used."""


def get_client() -> MongoClient:
    global _client
    if _client is None:
        if not settings.MONGODB_URI:
            raise DatabaseUnavailableError("MONGODB_URI is not configured.")
        _client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=8000,
            appname="CropSenseAI",
        )
    return _client


def get_database():
    return get_client()[settings.DATABASE_NAME]


def ping() -> tuple[bool, str]:
    """Return (reachable, message) without raising."""
    try:
        get_client().admin.command("ping")
        return True, "Connected to MongoDB Atlas."
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB ping failed: %s", exc)
        return False, f"MongoDB unavailable: {exc}"


def ensure_indexes() -> None:
    """Create indexes and unique constraints. Safe to call repeatedly."""
    db = get_database()
    db.users.create_index([("username", ASCENDING)], unique=True, name="uniq_username")
    db.users.create_index([("email", ASCENDING)], unique=True, name="uniq_email")
    db.predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.predictions.create_index([("prediction_id", ASCENDING)], unique=True)
    db.reports.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.reports.create_index([("report_id", ASCENDING)], unique=True)
    db.user_preferences.create_index([("user_id", ASCENDING)], unique=True)


def _oid(value: str) -> ObjectId:
    return ObjectId(value)


class MongoRepository:
    """User-scoped data access backed by MongoDB Atlas."""

    name = "mongodb"

    def __init__(self) -> None:
        ensure_indexes()

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _clean(document: Optional[dict]) -> Optional[dict]:
        if not document:
            return None
        document = dict(document)
        if "_id" in document:
            document["id"] = str(document.pop("_id"))
        return document

    # -- users -----------------------------------------------------------
    def create_user(self, user: dict) -> str:
        user = dict(user)
        user.setdefault("created_at", datetime.now(timezone.utc))
        try:
            result = self._users().insert_one(user)
        except PyMongoError as exc:
            logger.exception("create_user failed")
            raise DatabaseUnavailableError(str(exc)) from exc
        return str(result.inserted_id)

    def get_user_by_login(self, login: str) -> Optional[dict]:
        login = login.strip().lower()
        document = self._users().find_one(
            {"$or": [{"username": login}, {"email": login}]}
        )
        return self._clean(document)

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        try:
            document = self._users().find_one({"_id": _oid(user_id)})
        except Exception:  # noqa: BLE001 - invalid id format
            return None
        return self._clean(document)

    def update_user(self, user_id: str, changes: dict) -> bool:
        try:
            result = self._users().update_one({"_id": _oid(user_id)}, {"$set": changes})
        except PyMongoError as exc:
            logger.exception("update_user failed")
            raise DatabaseUnavailableError(str(exc)) from exc
        return result.modified_count > 0

    # -- predictions -----------------------------------------------------
    def insert_prediction(self, prediction: dict) -> str:
        prediction = dict(prediction)
        prediction.setdefault("created_at", datetime.now(timezone.utc))
        try:
            self._predictions().insert_one(prediction)
        except PyMongoError as exc:
            logger.exception("insert_prediction failed")
            raise DatabaseUnavailableError(str(exc)) from exc
        return prediction["prediction_id"]

    def list_predictions(
        self,
        user_id: str,
        *,
        search: str = "",
        crop: str = "",
        location: str = "",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        sort_desc: bool = True,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[dict], int]:
        query: dict[str, Any] = {"user_id": user_id}
        if crop:
            query["predicted_crop"] = crop
        if location:
            query["location.label"] = {"$regex": location, "$options": "i"}
        if start or end:
            date_query: dict[str, Any] = {}
            if start:
                date_query["$gte"] = start
            if end:
                date_query["$lte"] = end
            query["created_at"] = date_query
        if search:
            query["$or"] = [
                {"predicted_crop": {"$regex": search, "$options": "i"}},
                {"location.label": {"$regex": search, "$options": "i"}},
            ]

        cursor = self._predictions()
        total = cursor.count_documents(query)
        order = DESCENDING if sort_desc else ASCENDING
        documents = (
            cursor.find(query)
            .sort("created_at", order)
            .skip(max(0, (page - 1) * page_size))
            .limit(page_size)
        )
        return [self._clean(doc) for doc in documents], total

    def get_prediction(self, prediction_id: str, user_id: str) -> Optional[dict]:
        document = self._predictions().find_one(
            {"prediction_id": prediction_id, "user_id": user_id}
        )
        return self._clean(document)

    def delete_prediction(self, prediction_id: str, user_id: str) -> bool:
        result = self._predictions().delete_one(
            {"prediction_id": prediction_id, "user_id": user_id}
        )
        return result.deleted_count > 0

    def all_predictions(self, user_id: str) -> list[dict]:
        documents = self._predictions().find({"user_id": user_id}).sort("created_at", ASCENDING)
        return [self._clean(doc) for doc in documents]

    # -- reports ---------------------------------------------------------
    def insert_report(self, report: dict) -> str:
        report = dict(report)
        report.setdefault("created_at", datetime.now(timezone.utc))
        try:
            self._reports().insert_one(report)
        except PyMongoError as exc:
            logger.exception("insert_report failed")
            raise DatabaseUnavailableError(str(exc)) from exc
        return report["report_id"]

    def list_reports(self, user_id: str) -> list[dict]:
        documents = self._reports().find({"user_id": user_id}).sort("created_at", DESCENDING)
        return [self._clean(doc) for doc in documents]

    def get_report(self, report_id: str, user_id: str) -> Optional[dict]:
        document = self._reports().find_one({"report_id": report_id, "user_id": user_id})
        return self._clean(document)

    def delete_report(self, report_id: str, user_id: str) -> bool:
        result = self._reports().delete_one({"report_id": report_id, "user_id": user_id})
        return result.deleted_count > 0

    # -- preferences -----------------------------------------------------
    def get_preferences(self, user_id: str) -> Optional[dict]:
        document = self._preferences().find_one({"user_id": user_id})
        return self._clean(document)

    def upsert_preferences(self, user_id: str, data: dict) -> None:
        payload = dict(data)
        payload["user_id"] = user_id
        self._preferences().update_one(
            {"user_id": user_id}, {"$set": payload}, upsert=True
        )

    # -- collections -----------------------------------------------------
    def _users(self):
        return get_database().users

    def _predictions(self):
        return get_database().predictions

    def _reports(self):
        return get_database().reports

    def _preferences(self):
        return get_database().user_preferences
