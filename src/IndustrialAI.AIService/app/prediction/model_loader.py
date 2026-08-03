from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRAINED_MODELS = PROJECT_ROOT / "trained_models"


@lru_cache(maxsize=1)
def load_failure_model() -> Any:
    path = TRAINED_MODELS / "failure_model.pkl"

    if not path.exists():
        raise FileNotFoundError(
            f"Failure model was not found at {path}"
        )

    return joblib.load(path)


@lru_cache(maxsize=1)
def load_anomaly_model() -> Any:
    path = TRAINED_MODELS / "anomaly_model.pkl"

    if not path.exists():
        raise FileNotFoundError(
            f"Anomaly model was not found at {path}"
        )

    return joblib.load(path)
