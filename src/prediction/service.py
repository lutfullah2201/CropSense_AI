"""Prediction service: explanation text, persistence and report orchestration."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from src.database.repository import get_repository
from src.recommendations.guides import analyze_soil_quality, crop_guide_entry
from src.reports.pdf_report import generate_report, new_report_id
from src.utilities.logger import get_logger

logger = get_logger("prediction.service")


def build_explanation(crop: str, inputs: dict, soil: dict) -> str:
    guide = crop_guide_entry(crop)
    parts = [
        f"The model recommends {str(crop).capitalize()} for the supplied soil and climate conditions.",
        guide.get("description", ""),
        f"Soil quality was assessed as {soil.get('quality', 'unknown').lower()}.",
    ]
    return " ".join(part for part in parts if part)


def save_prediction(
    user_id: str,
    result: dict,
    *,
    location: Optional[dict] = None,
    season: str = "",
    weather: Optional[dict] = None,
) -> dict:
    """Persist a prediction for the authenticated user and return the document."""
    inputs = result["inputs"]
    soil = analyze_soil_quality(inputs["N"], inputs["P"], inputs["K"], inputs["ph"])
    location = location or {}

    document = {
        "prediction_id": str(uuid.uuid4()),
        "user_id": user_id,
        "inputs": inputs,
        "predicted_crop": result["crop"],
        "confidence": result.get("confidence"),
        "alternatives": result.get("alternatives", []),
        "location": location,
        "season": season,
        "model_version": result.get("model_version", "unknown"),
        "out_of_range": result.get("out_of_range", []),
        "soil_analysis": soil,
        "explanation": build_explanation(result["crop"], inputs, soil),
        "recommendations": soil.get("recommendations", []),
        "created_at": datetime.now(timezone.utc),
    }
    if weather:
        document["weather"] = {
            "label": weather.get("label", ""),
            "current": weather.get("current", {}),
            "updated_at": weather.get("updated_at", ""),
        }

    get_repository().insert_prediction(document)
    logger.info("Saved prediction %s for user %s", document["prediction_id"], user_id)
    return document


def create_report(user: dict, prediction: dict, weather: Optional[dict] = None) -> dict:
    """Generate a PDF report and store its metadata in MongoDB."""
    report_id = new_report_id()
    metadata = generate_report(prediction, user, weather=weather, report_id=report_id)
    record = {
        "report_id": metadata["report_id"],
        "user_id": user["id"],
        "prediction_id": prediction.get("prediction_id"),
        "filename": metadata["filename"],
        "storage_path": metadata["path"],
        "size_bytes": metadata["size_bytes"],
        "crop": prediction.get("predicted_crop"),
        "created_at": datetime.now(timezone.utc),
    }
    get_repository().insert_report(record)
    return record


def user_statistics(user_id: str) -> dict[str, Any]:
    """Compute real dashboard statistics from the user's stored predictions."""
    repository = get_repository()
    predictions = repository.all_predictions(user_id)
    reports = repository.list_reports(user_id)

    crop_counts: dict[str, int] = {}
    monthly: dict[str, int] = {}
    seasonal: dict[str, int] = {}
    for prediction in predictions:
        crop = prediction.get("predicted_crop", "unknown")
        crop_counts[crop] = crop_counts.get(crop, 0) + 1
        created = prediction.get("created_at")
        if isinstance(created, str):
            try:
                created = datetime.fromisoformat(created)
            except ValueError:
                created = None
        if isinstance(created, datetime):
            monthly[created.strftime("%Y-%m")] = monthly.get(created.strftime("%Y-%m"), 0) + 1
        season = prediction.get("season") or "Unspecified"
        seasonal[season] = seasonal.get(season, 0) + 1

    most_recommended = max(crop_counts, key=crop_counts.get) if crop_counts else None
    latest = predictions[-1] if predictions else None

    return {
        "total_predictions": len(predictions),
        "most_recommended": most_recommended,
        "latest": latest,
        "total_reports": len(reports),
        "crop_counts": dict(sorted(crop_counts.items(), key=lambda item: item[1], reverse=True)),
        "monthly": dict(sorted(monthly.items())),
        "seasonal": seasonal,
        "predictions": predictions,
    }
