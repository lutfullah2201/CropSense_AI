"""Centralised configuration for CropSense AI.

All runtime configuration is read from environment variables (optionally loaded
from a local ``.env`` file). No secret is ever hard-coded here.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Project root = parent of the "config" package.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env if present. ``override=False`` keeps real environment variables
# (for example those injected by the hosting platform) authoritative.
load_dotenv(BASE_DIR / ".env", override=False)

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
DATA_DIR = BASE_DIR / "data"
DATASET_PATH = DATA_DIR / "datasets" / "crop_recommendation_dataset.csv"
MODELS_DIR = BASE_DIR / "models"
TRAINED_MODEL_DIR = MODELS_DIR / "trained_model"
MODEL_PATH = TRAINED_MODEL_DIR / "crop_model.pkl"
MODEL_METADATA_PATH = MODELS_DIR / "model_metadata.json"
ASSETS_DIR = BASE_DIR / "assets"
CSS_PATH = ASSETS_DIR / "css" / "styles.css"
STORAGE_DIR = BASE_DIR / "storage"
REPORT_DIR = STORAGE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"

for _directory in (TRAINED_MODEL_DIR, REPORT_DIR, LOG_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
DATABASE_NAME = os.getenv("DATABASE_NAME", "cropsense_ai").strip() or "cropsense_ai"
FORCE_LOCAL_STORE = os.getenv("CROPSENSE_FORCE_LOCAL", "0").strip() in {"1", "true", "yes"}

# Lightweight local fallback used when MongoDB is not configured/unreachable.
LOCAL_STORE_PATH = STORAGE_DIR / "local_store.json"

# --------------------------------------------------------------------------
# Security / sessions
# --------------------------------------------------------------------------
SESSION_SECRET = os.getenv("SESSION_SECRET", "cropsense-dev-secret").strip()
# PBKDF2 cost. 260k iterations of SHA-256 is a solid default for interactive use.
PBKDF2_ITERATIONS = int(os.getenv("PBKDF2_ITERATIONS", "260000"))

# --------------------------------------------------------------------------
# Weather
# --------------------------------------------------------------------------
WEATHER_CACHE_TTL = int(os.getenv("WEATHER_CACHE_TTL", "900"))
WEATHER_TIMEOUT = float(os.getenv("WEATHER_TIMEOUT", "6"))

# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------
APP_NAME = "CropSense AI"
APP_TAGLINE = "AI-powered crop recommendation for smarter farming"
