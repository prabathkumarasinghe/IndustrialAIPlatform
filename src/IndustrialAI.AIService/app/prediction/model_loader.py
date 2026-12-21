
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib


PROJECT_ROOT = Path(__file__).resolve().parents[2]

TRAINED_MODELS = PROJECT_ROOT / "trained_models"

# Experiment C: selected 132-feature Random Forest.
FAILURE_MODEL_DIR = (
    TRAINED_MODELS / "experiment_c_missingness_indicators"
)

# Keep the existing anomaly model location.
ANOMALY_MODEL_DIR = TRAINED_MODELS


def _load_artifact(
    filename: str,
    directory: Path,
) -> Any:
    path = directory / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact was not found: {path}"
        )

    return joblib.load(path)


@lru_cache(maxsize=1)
def load_failure_model() -> Any:
    return _load_artifact(
        "failure_model.pkl",
        FAILURE_MODEL_DIR,
    )


@lru_cache(maxsize=1)
def load_failure_feature_columns() -> list[str]:
    columns = _load_artifact(
        "failure_feature_columns.pkl",
        FAILURE_MODEL_DIR,
    )

    if len(columns) != 132:
        raise ValueError(
            "Expected 132 failure model features, "
            f"but found {len(columns)}."
        )

    return columns


@lru_cache(maxsize=1)
def load_failure_threshold() -> float:
    threshold = float(
        _load_artifact(
            "failure_threshold.pkl",
            FAILURE_MODEL_DIR,
        )
    )

    if not 0.0 <= threshold <= 1.0:
        raise ValueError(
            f"Invalid failure threshold: {threshold}"
        )

    return threshold


@lru_cache(maxsize=1)
def load_anomaly_model() -> Any:
    return _load_artifact(
        "anomaly_model.pkl",
        ANOMALY_MODEL_DIR,
    )


@lru_cache(maxsize=1)
def load_anomaly_feature_columns() -> list[str]:
    return _load_artifact(
        "anomaly_feature_columns.pkl",
        ANOMALY_MODEL_DIR,
    )
