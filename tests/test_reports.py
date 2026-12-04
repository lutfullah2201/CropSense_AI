"""PDF report generation and retrieval tests."""
from __future__ import annotations

from pathlib import Path

from src.database.repository import get_repository
from src.prediction.service import create_report, save_prediction
from src.reports.pdf_report import generate_report, new_report_id


def _prediction_doc(valid_prediction_inputs):
    return {
        "prediction_id": "pred-1",
        "predicted_crop": "rice",
        "confidence": 0.93,
        "alternatives": [{"crop": "jute", "probability": 0.03}],
        "inputs": valid_prediction_inputs,
        "location": {"label": "Pune, Maharashtra, India"},
        "model_version": "1.0.0-randomforest",
        "explanation": "The model recommends Rice for the supplied conditions.",
        "recommendations": ["Maintain nutrient balance with organic matter."],
        "created_at": "2026-12-05T10:00:00",
    }


def test_report_file_is_generated(sample_user, valid_prediction_inputs):
    report_id = new_report_id()
    metadata = generate_report(_prediction_doc(valid_prediction_inputs), sample_user, report_id=report_id)

    path = Path(metadata["path"])
    assert path.exists()
    assert path.stat().st_size > 1000
    assert metadata["filename"] == f"{report_id}.pdf"
    assert report_id.startswith("CSR-")


def test_report_id_is_unique():
    assert new_report_id() != new_report_id()


def test_create_report_persists_metadata(sample_user, valid_prediction_inputs):
    prediction = _prediction_doc(valid_prediction_inputs)
    prediction["user_id"] = sample_user["id"]
    record = create_report(sample_user, prediction)

    stored = get_repository().get_report(record["report_id"], sample_user["id"])
    assert stored is not None
    assert stored["prediction_id"] == "pred-1"
    assert Path(stored["storage_path"]).exists()


def test_report_with_weather(sample_user, valid_prediction_inputs):
    weather = {
        "label": "Pune, Maharashtra, India",
        "current": {"temperature": 24, "humidity": 60, "precipitation": 0, "wind_speed": 8, "condition": "Clear sky"},
        "updated_at": "2026-12-05 10:00:00",
    }
    metadata = generate_report(_prediction_doc(valid_prediction_inputs), sample_user, weather=weather)
    assert Path(metadata["path"]).exists()


def test_report_orchestration_saves_prediction_and_report(sample_user, valid_prediction_inputs):
    result = {"crop": "rice", "confidence": 0.9, "alternatives": [], "inputs": valid_prediction_inputs,
              "model_version": "test"}
    document = save_prediction(sample_user["id"], result, location={"label": "Pune"})
    record = create_report(sample_user, document)
    assert record["prediction_id"] == document["prediction_id"]
    assert len(get_repository().list_reports(sample_user["id"])) == 1
