import numpy as np

from app.schemas.prediction_request import PredictionRequest


FEATURE_NAMES = [
    "temperature",
    "vibration",
    "pressure",
    "rpm",
]


def build_prediction_features(
    request: PredictionRequest,
) -> np.ndarray:
    return np.asarray(
        [[
            request.temperature,
            request.vibration,
            request.pressure,
            request.rpm,
        ]],
        dtype=float,
    )


class FeatureEngineering:
    @staticmethod
    def create_features(values):
        if not values:
            return {}

        values_array = np.asarray(values, dtype=float)

        return {
            "mean": round(float(values_array.mean()), 4),
            "maximum": float(values_array.max()),
            "minimum": float(values_array.min()),
            "range": round(float(values_array.max() - values_array.min()), 4),
        }
