"""Machine learning pipeline tests (feature consistency, prediction, metadata)."""
from __future__ import annotations

import json

import pytest

from config import settings
from src.prediction import pipeline


def test_model_loads_with_expected_feature_count():
    model = pipeline.load_model()
    assert model.n_features_in_ == len(pipeline.FEATURE_NAMES)


def test_metadata_matches_pipeline_feature_schema():
    metadata = pipeline.load_metadata()
    assert metadata["features"] == pipeline.FEATURE_NAMES
    assert settings.MODEL_METADATA_PATH.exists()


def test_valid_prediction_returns_known_crop(valid_prediction_inputs):
    result = pipeline.predict(valid_prediction_inputs)
    assert result["crop"] in pipeline.load_model().classes_
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["alternatives"]) == 3


def test_prediction_alternatives_sorted_descending(valid_prediction_inputs):
    result = pipeline.predict(valid_prediction_inputs)
    probabilities = [item["probability"] for item in result["alternatives"]]
    assert probabilities == sorted(probabilities, reverse=True)


def test_missing_feature_raises():
    with pytest.raises(ValueError):
        pipeline.predict({"N": 10, "P": 10})


def test_model_ready_reports_true():
    ready, message = pipeline.model_ready()
    assert ready is True
    assert "ready" in message.lower()


def test_metadata_records_real_metrics():
    metadata = pipeline.load_metadata()
    metrics = metadata["metrics"]
    assert 0.5 < metrics["test_accuracy"] <= 1.0
    assert 0.5 < metrics["cv_mean_accuracy"] <= 1.0
    # Guard against fake/placeholder scores.
    assert metrics["test_accuracy"] != 1.0 or metrics["cv_mean_accuracy"] != 1.0
    json.dumps(metadata)  # metadata must remain JSON serialisable
