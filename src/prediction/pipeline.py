"""Centralised crop prediction pipeline.

This module is the single source of truth for the model's feature schema. Both
the training script (``scripts/train_model.py``) and the application import the
feature definition from here, which permanently removes the "feature mismatch"
class of bugs (models trained on a different number/order of columns than the
application feeds them).
"""
from __future__ import annotations

import json
import pickle
from functools import lru_cache
from typing import Any

import numpy as np

from config import settings
from src.utilities.logger import get_logger
from src.utilities.validators import FEATURE_RANGES, out_of_range_features

logger = get_logger("prediction")

# --------------------------------------------------------------------------
# Canonical feature schema — order matters and must never change silently.
# --------------------------------------------------------------------------
FEATURE_NAMES: list[str] = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall",
]

FEATURE_META: dict[str, dict[str, Any]] = {
    "N": {"label": "Nitrogen (N)", "unit": "kg/ha", "min": 0.0, "max": 140.0, "default": 60.0, "step": 1.0, "help": "Soil nitrogen content."},
    "P": {"label": "Phosphorus (P)", "unit": "kg/ha", "min": 0.0, "max": 145.0, "default": 45.0, "step": 1.0, "help": "Soil phosphorus content."},
    "K": {"label": "Potassium (K)", "unit": "kg/ha", "min": 0.0, "max": 205.0, "default": 45.0, "step": 1.0, "help": "Soil potassium content."},
    "temperature": {"label": "Temperature", "unit": "°C", "min": 0.0, "max": 50.0, "default": 25.0, "step": 0.5, "help": "Average ambient temperature."},
    "humidity": {"label": "Humidity", "unit": "%", "min": 0.0, "max": 100.0, "default": 70.0, "step": 1.0, "help": "Relative humidity."},
    "ph": {"label": "Soil pH", "unit": "pH", "min": 0.0, "max": 14.0, "default": 6.5, "step": 0.1, "help": "Soil pH value (7 = neutral)."},
    "rainfall": {"label": "Rainfall", "unit": "mm", "min": 0.0, "max": 500.0, "default": 110.0, "step": 1.0, "help": "Average seasonal rainfall."},
}

# Minimum sane values — the raw agronomic features never sit exactly at 0.
FEATURE_MIN_SANE = {"temperature": 1.0, "humidity": 1.0, "rainfall": 1.0, "ph": 0.0}


class ModelNotAvailableError(RuntimeError):
    """Raised when the trained model file cannot be loaded."""


@lru_cache(maxsize=1)
def load_model():
    """Load and cache the trained model. Raises ModelNotAvailableError."""
    if not settings.MODEL_PATH.exists():
        raise ModelNotAvailableError(
            f"Trained model not found at {settings.MODEL_PATH}. "
            "Run: python scripts/train_model.py"
        )
    try:
        with open(settings.MODEL_PATH, "rb") as handle:
            model = pickle.load(handle)
    except Exception as exc:  # noqa: BLE001 - surface a clean error upward
        logger.exception("Failed to load model from %s", settings.MODEL_PATH)
        raise ModelNotAvailableError(f"Could not load the trained model: {exc}") from exc

    expected = len(FEATURE_NAMES)
    trained_on = getattr(model, "n_features_in_", expected)
    if trained_on != expected:
        raise ModelNotAvailableError(
            f"Model was trained with {trained_on} features but the pipeline "
            f"expects {expected}. Retrain with scripts/train_model.py."
        )
    return model


@lru_cache(maxsize=1)
def load_metadata() -> dict[str, Any]:
    """Load model metadata (version, accuracy, training info)."""
    if not settings.MODEL_METADATA_PATH.exists():
        return {"model_version": "unknown", "features": FEATURE_NAMES}
    try:
        with open(settings.MODEL_METADATA_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to read model metadata")
        return {"model_version": "unknown", "features": FEATURE_NAMES}


def feature_vector(values: dict[str, float]) -> np.ndarray:
    """Build a 1 x n feature array using the canonical column order."""
    row = [float(values[name]) for name in FEATURE_NAMES]
    return np.array([row], dtype=float)


def predict(values: dict[str, float], top_k: int = 3) -> dict[str, Any]:
    """Run a real model prediction and return a structured result.

    ``values`` must contain every key in :data:`FEATURE_NAMES`.
    """
    missing = [name for name in FEATURE_NAMES if name not in values]
    if missing:
        raise ValueError(f"Missing required features: {', '.join(missing)}")

    model = load_model()
    vector = feature_vector(values)

    crop = str(model.predict(vector)[0])

    confidence = None
    alternatives: list[dict[str, Any]] = []
    if hasattr(model, "predict_proba"):
        try:
            probabilities = model.predict_proba(vector)[0]
            ranked = sorted(
                zip(model.classes_, probabilities), key=lambda item: item[1], reverse=True
            )
            confidence = float(ranked[0][1])
            alternatives = [
                {"crop": str(name), "probability": float(prob)}
                for name, prob in ranked[1 : top_k + 1]
            ]
        except Exception:  # noqa: BLE001 - probabilities are optional
            logger.warning("predict_proba failed; returning label only", exc_info=True)

    metadata = load_metadata()
    return {
        "crop": crop,
        "confidence": confidence,
        "alternatives": alternatives,
        "inputs": {name: float(values[name]) for name in FEATURE_NAMES},
        "model_version": metadata.get("model_version", "unknown"),
        "out_of_range": out_of_range_features({k: float(v) for k, v in values.items()}),
    }


def model_ready() -> tuple[bool, str]:
    """Return (is_ready, message) without raising, for UI status badges."""
    try:
        model = load_model()
        metadata = load_metadata()
        return True, f"Model {metadata.get('model_version', 'unknown')} ready ({len(model.classes_)} crops)"
    except ModelNotAvailableError as exc:
        return False, str(exc)
