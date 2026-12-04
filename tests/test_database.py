"""Database / repository tests including per-user data isolation."""
from __future__ import annotations

import uuid

from src.database.repository import get_repository, is_using_mongodb
from src.prediction.service import save_prediction, user_statistics


def test_falls_back_to_local_store_without_credentials():
    assert is_using_mongodb() is False
    assert get_repository().name == "local"


def test_prediction_crud_lifecycle(valid_prediction_inputs):
    repository = get_repository()
    result = {"crop": "rice", "confidence": 0.9, "alternatives": [], "inputs": valid_prediction_inputs,
              "model_version": "test"}
    document = save_prediction("user-a", result, location={"label": "Pune, Maharashtra"}, season="Kharif")

    fetched = repository.get_prediction(document["prediction_id"], "user-a")
    assert fetched is not None
    assert fetched["predicted_crop"] == "rice"

    records, total = repository.list_predictions("user-a")
    assert total == 1
    assert records[0]["prediction_id"] == document["prediction_id"]

    assert repository.delete_prediction(document["prediction_id"], "user-a") is True
    assert repository.get_prediction(document["prediction_id"], "user-a") is None


def test_user_data_isolation(valid_prediction_inputs):
    repository = get_repository()
    result = {"crop": "maize", "confidence": 0.8, "alternatives": [], "inputs": valid_prediction_inputs,
              "model_version": "test"}
    document = save_prediction("owner", result)

    # A different user cannot read or delete the record.
    assert repository.get_prediction(document["prediction_id"], "intruder") is None
    assert repository.delete_prediction(document["prediction_id"], "intruder") is False
    _, total = repository.list_predictions("intruder")
    assert total == 0


def test_preferences_roundtrip():
    repository = get_repository()
    repository.upsert_preferences("user-b", {"preferred_language": "Hindi", "dashboard": {"default_season": "Rabi"}})
    assert repository.get_preferences("user-b")["preferred_language"] == "Hindi"

    repository.upsert_preferences("user-b", {"preferred_language": "Tamil"})
    assert repository.get_preferences("user-b")["preferred_language"] == "Tamil"


def test_reports_metadata_roundtrip():
    repository = get_repository()
    report_id = f"CSR-TEST-{uuid.uuid4().hex[:6]}"
    repository.insert_report(
        {"report_id": report_id, "user_id": "user-c", "prediction_id": "p1",
         "filename": f"{report_id}.pdf", "storage_path": "/tmp/x.pdf", "size_bytes": 10, "crop": "rice"}
    )
    assert repository.get_report(report_id, "user-c") is not None
    assert repository.get_report(report_id, "someone-else") is None
    assert len(repository.list_reports("user-c")) == 1
    assert repository.delete_report(report_id, "user-c") is True


def test_user_statistics_are_real(valid_prediction_inputs):
    result = {"crop": "rice", "confidence": 0.9, "alternatives": [], "inputs": valid_prediction_inputs,
              "model_version": "test"}
    save_prediction("stats-user", result, season="Kharif")
    save_prediction("stats-user", result, season="Rabi")

    stats = user_statistics("stats-user")
    assert stats["total_predictions"] == 2
    assert stats["most_recommended"] == "rice"
    assert stats["crop_counts"]["rice"] == 2
    assert set(stats["seasonal"].keys()) == {"Kharif", "Rabi"}
