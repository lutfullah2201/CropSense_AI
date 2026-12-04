"""Local JSON fallback store.

MongoDB Atlas is the primary database. When it is not configured or is
temporarily unreachable the application falls back to this file-backed store so
that it remains fully usable (an explicit warning banner is shown in the UI).
The interface mirrors :class:`src.database.mongo.MongoRepository` exactly.
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from config import settings
from src.utilities.logger import get_logger

logger = get_logger("database.local")

_LOCK = threading.RLock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class LocalRepository:
    """JSON-file backed repository used as an offline fallback."""

    name = "local"

    def __init__(self, path=None) -> None:
        self.path = path or settings.LOCAL_STORE_PATH
        self._ensure_file()

    # -- storage ---------------------------------------------------------
    def _ensure_file(self) -> None:
        if not self.path.exists():
            self._write({"users": [], "predictions": [], "reports": [], "user_preferences": []})

    def _read(self) -> dict:
        with _LOCK:
            try:
                with open(self.path, "r", encoding="utf-8") as handle:
                    return json.load(handle)
            except (FileNotFoundError, json.JSONDecodeError):
                data = {"users": [], "predictions": [], "reports": [], "user_preferences": []}
                self._write(data)
                return data

    def _write(self, data: dict) -> None:
        with _LOCK:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, default=str)

    # -- users -----------------------------------------------------------
    def create_user(self, user: dict) -> str:
        data = self._read()
        user_id = str(uuid.uuid4())
        record = dict(user)
        record.update({"id": user_id, "user_id": user_id, "created_at": _now_iso()})
        data["users"].append(record)
        self._write(data)
        return user_id

    def get_user_by_login(self, login: str) -> Optional[dict]:
        login = login.strip().lower()
        for user in self._read()["users"]:
            if user.get("username", "").lower() == login or user.get("email", "").lower() == login:
                return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        for user in self._read()["users"]:
            if user.get("id") == user_id:
                return user
        return None

    def update_user(self, user_id: str, changes: dict) -> bool:
        data = self._read()
        updated = False
        for user in data["users"]:
            if user.get("id") == user_id:
                user.update(changes)
                updated = True
        if updated:
            self._write(data)
        return updated

    # -- predictions -----------------------------------------------------
    def insert_prediction(self, prediction: dict) -> str:
        data = self._read()
        record = dict(prediction)
        record.setdefault("prediction_id", str(uuid.uuid4()))
        record.setdefault("created_at", _now_iso())
        record["created_at"] = str(record["created_at"])
        data["predictions"].append(record)
        self._write(data)
        return record["prediction_id"]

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
        records = [r for r in self._read()["predictions"] if r.get("user_id") == user_id]
        if crop:
            records = [r for r in records if r.get("predicted_crop") == crop]
        if location:
            needle = location.lower()
            records = [
                r
                for r in records
                if needle in str(r.get("location", {}).get("label", "")).lower()
            ]
        if search:
            needle = search.lower()
            records = [
                r
                for r in records
                if needle in str(r.get("predicted_crop", "")).lower()
                or needle in str(r.get("location", {}).get("label", "")).lower()
            ]
        if start or end:
            filtered = []
            for record in records:
                created = _parse(record.get("created_at"))
                if start and created < start:
                    continue
                if end and created > end:
                    continue
                filtered.append(record)
            records = filtered

        records.sort(key=lambda r: str(r.get("created_at", "")), reverse=sort_desc)
        total = len(records)
        start_index = max(0, (page - 1) * page_size)
        return records[start_index : start_index + page_size], total

    def get_prediction(self, prediction_id: str, user_id: str) -> Optional[dict]:
        for record in self._read()["predictions"]:
            if record.get("prediction_id") == prediction_id and record.get("user_id") == user_id:
                return record
        return None

    def delete_prediction(self, prediction_id: str, user_id: str) -> bool:
        data = self._read()
        before = len(data["predictions"])
        data["predictions"] = [
            r
            for r in data["predictions"]
            if not (r.get("prediction_id") == prediction_id and r.get("user_id") == user_id)
        ]
        self._write(data)
        return len(data["predictions"]) < before

    def all_predictions(self, user_id: str) -> list[dict]:
        records = [r for r in self._read()["predictions"] if r.get("user_id") == user_id]
        records.sort(key=lambda r: str(r.get("created_at", "")))
        return records

    # -- reports ---------------------------------------------------------
    def insert_report(self, report: dict) -> str:
        data = self._read()
        record = dict(report)
        record.setdefault("report_id", str(uuid.uuid4()))
        record.setdefault("created_at", _now_iso())
        record["created_at"] = str(record["created_at"])
        data["reports"].append(record)
        self._write(data)
        return record["report_id"]

    def list_reports(self, user_id: str) -> list[dict]:
        records = [r for r in self._read()["reports"] if r.get("user_id") == user_id]
        records.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return records

    def get_report(self, report_id: str, user_id: str) -> Optional[dict]:
        for record in self._read()["reports"]:
            if record.get("report_id") == report_id and record.get("user_id") == user_id:
                return record
        return None

    def delete_report(self, report_id: str, user_id: str) -> bool:
        data = self._read()
        before = len(data["reports"])
        data["reports"] = [
            r
            for r in data["reports"]
            if not (r.get("report_id") == report_id and r.get("user_id") == user_id)
        ]
        self._write(data)
        return len(data["reports"]) < before

    # -- preferences -----------------------------------------------------
    def get_preferences(self, user_id: str) -> Optional[dict]:
        for record in self._read()["user_preferences"]:
            if record.get("user_id") == user_id:
                return record
        return None

    def upsert_preferences(self, user_id: str, data: dict) -> None:
        store = self._read()
        payload = dict(data)
        payload["user_id"] = user_id
        for record in store["user_preferences"]:
            if record.get("user_id") == user_id:
                record.update(payload)
                self._write(store)
                return
        store["user_preferences"].append(payload)
        self._write(store)


def _parse(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return datetime.min.replace(tzinfo=timezone.utc)
