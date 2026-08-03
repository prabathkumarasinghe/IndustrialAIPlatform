from typing import Any

import numpy as np


def get_failure_probability(
    model: Any,
    features: np.ndarray,
) -> float:
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(features)[0]

        classes = list(
            getattr(model, "classes_", range(len(probabilities)))
        )

        if 1 in classes:
            index = classes.index(1)
            return float(probabilities[index])

        return float(probabilities[-1])

    prediction = model.predict(features)[0]
    return float(prediction)


def get_prediction_confidence(
    failure_probability: float,
) -> float:
    return max(
        failure_probability,
        1.0 - failure_probability,
    )


def detect_anomaly(
    model: Any,
    features: np.ndarray,
) -> tuple[bool, float | None]:
    prediction = model.predict(features)[0]

    # IsolationForest usually returns:
    # -1 = anomaly
    #  1 = normal
    detected = int(prediction) == -1

    score: float | None = None

    if hasattr(model, "decision_function"):
        score = float(
            model.decision_function(features)[0]
        )

    return detected, score
