"""Machine learning model training for CropSense AI.

Compares several classifiers on the canonical feature schema, evaluates them
honestly with a held-out test set and cross-validation, then persists the best
model together with a metadata file that documents its version, metrics and
the exact feature contract.

Usage:
    python scripts/train_model.py
"""
from __future__ import annotations

import json
import pickle
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

# Allow "python scripts/train_model.py" from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings  # noqa: E402
from src.prediction.pipeline import FEATURE_NAMES  # noqa: E402

TARGET_COLUMN = "label"
RANDOM_SEED = 42
TEST_SIZE = 0.2
MODEL_VERSION = "1.0.0"


def load_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    df = pd.read_csv(path)
    required = set(FEATURE_NAMES) | {TARGET_COLUMN}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    return df


def dataset_report(df: pd.DataFrame) -> dict:
    return {
        "rows": int(len(df)),
        "columns": list(df.columns),
        "classes": int(df[TARGET_COLUMN].nunique()),
        "missing_values": int(df[FEATURE_NAMES + [TARGET_COLUMN]].isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "class_counts": {str(k): int(v) for k, v in df[TARGET_COLUMN].value_counts().items()},
        "feature_ranges": {
            name: [float(df[name].min()), float(df[name].max())] for name in FEATURE_NAMES
        },
    }


def build_candidates() -> dict:
    return {
        "RandomForest": RandomForestClassifier(
            n_estimators=300, max_depth=None, random_state=RANDOM_SEED, n_jobs=-1
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=300, random_state=RANDOM_SEED, n_jobs=-1
        ),
        "DecisionTree": DecisionTreeClassifier(random_state=RANDOM_SEED),
        "GradientBoosting": GradientBoostingClassifier(random_state=RANDOM_SEED),
    }


def train() -> dict:
    df = load_dataset(settings.DATASET_PATH)
    report = dataset_report(df)

    print(f"Dataset: {settings.DATASET_PATH}")
    print(f"Rows: {report['rows']} | Crops: {report['classes']} | "
          f"Missing: {report['missing_values']} | Duplicates: {report['duplicate_rows']}")

    X = df[FEATURE_NAMES].to_numpy(dtype=float)
    y = df[TARGET_COLUMN].to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_SEED, stratify=y
    )

    results: dict[str, dict] = {}
    fitted: dict[str, object] = {}
    for name, model in build_candidates().items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        cv_scores = cross_val_score(model, X, y, cv=5, n_jobs=-1)
        results[name] = {
            "test_accuracy": float(accuracy_score(y_test, predictions)),
            "precision_macro": float(precision_score(y_test, predictions, average="macro", zero_division=0)),
            "recall_macro": float(recall_score(y_test, predictions, average="macro", zero_division=0)),
            "f1_macro": float(f1_score(y_test, predictions, average="macro", zero_division=0)),
            "cv_mean_accuracy": float(np.mean(cv_scores)),
            "cv_std": float(np.std(cv_scores)),
        }
        fitted[name] = model
        print(f"{name:16s} test_acc={results[name]['test_accuracy']:.4f} "
              f"cv={results[name]['cv_mean_accuracy']:.4f} (+/-{results[name]['cv_std']:.4f})")

    # Select the model with the best cross-validated accuracy.
    best_name = max(results, key=lambda key: results[key]["cv_mean_accuracy"])
    best_model = fitted[best_name]
    print(f"\nSelected model: {best_name}")

    predictions = best_model.predict(X_test)
    print("\nClassification report:")
    print(classification_report(y_test, predictions, zero_division=0))

    matrix = confusion_matrix(y_test, predictions, labels=list(best_model.classes_))

    settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    settings.TRAINED_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with open(settings.MODEL_PATH, "wb") as handle:
        pickle.dump(best_model, handle)

    metadata = {
        "model_version": f"{MODEL_VERSION}-{best_name.lower()}",
        "algorithm": best_name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "test_size": TEST_SIZE,
        "features": FEATURE_NAMES,
        "target": TARGET_COLUMN,
        "classes": [str(c) for c in best_model.classes_],
        "metrics": results[best_name],
        "all_models": results,
        "confusion_matrix": matrix.tolist(),
        "confusion_labels": [str(c) for c in best_model.classes_],
        "dataset": report,
        "not_calibrated": True,
        "note": (
            "Probabilities come from the ensemble vote share and are NOT "
            "calibrated. Confidence does not guarantee yield or farming success."
        ),
    }
    with open(settings.MODEL_METADATA_PATH, "w", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2)

    print(f"\nModel saved to: {settings.MODEL_PATH}")
    print(f"Metadata saved to: {settings.MODEL_METADATA_PATH}")
    return metadata


if __name__ == "__main__":
    train()
