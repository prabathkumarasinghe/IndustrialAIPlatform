from typing import Any


def get_failure_probability(
    model: Any,
    features: Any,
) -> float:
    """Return the predicted probability of failure (class 1)."""

    if not hasattr(model, "predict_proba"):
        raise TypeError(
            "Failure model must support predict_proba()."
        )

    probabilities = model.predict_proba(features)[0]
    classes = list(model.classes_)

    if 1 not in classes:
        raise ValueError(
            f"Failure class 1 not found. Model classes: {classes}"
        )

    index = classes.index(1)
    probability = float(probabilities[index])

    if not 0.0 <= probability <= 1.0:
        raise ValueError(
            f"Invalid failure probability: {probability}"
        )

    return probability


def get_prediction_confidence(
    failure_probability: float,
) -> float:
    """
    Return a probability-based certainty heuristic.

    This is not calibrated model confidence.
    """

    if not 0.0 <= failure_probability <= 1.0:
        raise ValueError(
            "Failure probability must be between 0 and 1."
        )

    return max(
        failure_probability,
        1.0 - failure_probability,
    )


def detect_anomaly(
    model: Any,
    features: Any,
) -> tuple[bool, float | None]:
    """
    Run Isolation Forest anomaly detection.

    Isolation Forest:
        -1 = anomaly
         1 = normal

    A lower decision_function score indicates more anomalous behaviour.
    """

    prediction = model.predict(features)[0]
    detected = int(prediction) == -1

    score = None
    if hasattr(model, "decision_function"):
        score = float(model.decision_function(features)[0])

    return detected, score
