"""Shared pytest fixtures.

Tests run against the local fallback store (no live MongoDB credentials are
required). Live MongoDB verification is documented in the README as a manual
step.
"""
from __future__ import annotations

import os

# Force the offline fallback store before any project module reads settings.
os.environ.setdefault("CROPSENSE_FORCE_LOCAL", "1")

import pytest  # noqa: E402

from config import settings  # noqa: E402
from src.database import repository  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    """Point the fallback store at a temporary file for each test."""
    monkeypatch.setattr(settings, "LOCAL_STORE_PATH", tmp_path / "local_store.json")
    monkeypatch.setattr(settings, "REPORT_DIR", tmp_path / "reports")
    settings.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    repository.reset_backend()
    yield
    repository.reset_backend()


@pytest.fixture
def sample_user():
    return {
        "id": "user-1",
        "username": "farmer1",
        "email": "farmer1@example.com",
        "full_name": "Test Farmer",
        "state": "Maharashtra",
        "district": "Pune",
    }


@pytest.fixture
def valid_prediction_inputs():
    return {
        "N": 90.0,
        "P": 42.0,
        "K": 43.0,
        "temperature": 20.9,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.9,
    }
