
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRAINED_MODELS = PROJECT_ROOT / "trained_models"


def _load_artifact(filename: str) -> Any:
    path = TRAINED_MODELS / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact was not found: {path}"
        )

    return joblib.load(path)


@lru_cache(maxsize=1)
def load_failure_model() -> Any:
    return _load_artifact("failure_model.pkl")


@lru_cache(maxsize=1)
def load_failure_feature_columns() -> list[str]:
    return _load_artifact(
        "failure_feature_columns.pkl"
    )


@lru_cache(maxsize=1)
def load_failure_threshold() -> float:
    threshold = float(
        _load_artifact("failure_threshold.pkl")
    )

    if not 0.0 <= threshold <= 1.0:
        raise ValueError(
            f"Invalid failure threshold: {threshold}"
        )

    return threshold


@lru_cache(maxsize=1)
def load_anomaly_model() -> Any:
    return _load_artifact("anomaly_model.pkl")


@lru_cache(maxsize=1)
def load_anomaly_feature_columns() -> list[str]:
    return _load_artifact(
        "anomaly_feature_columns.pkl"
    )
