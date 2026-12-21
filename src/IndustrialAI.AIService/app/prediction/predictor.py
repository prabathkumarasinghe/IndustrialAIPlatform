
from typing import Any


def get_failure_probability(
    model: Any,
    features: Any,
) -> float:
    """
    Return the predicted probability of failure (class 1).

    The positive class is identified using model.classes_,
    rather than assuming a fixed probability-column position.
    """

    if not hasattr(model, "predict_proba"):
        raise TypeError(
            "Failure model must support predict_proba()."
        )

    if not hasattr(model, "classes_"):
        raise TypeError(
            "Failure model does not expose classes_."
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
) -> float | None:
    """
    Return model confidence when a validated confidence
    measurement is available.

    Currently, no calibrated confidence measurement is
    implemented. Therefore, return None rather than
    presenting probability-based certainty as confidence.

    Failure probability is reported separately.
    """

    if not 0.0 <= failure_probability <= 1.0:
        raise ValueError(
            "Failure probability must be between 0 and 1."
        )

    return None


def detect_anomaly(
    model: Any,
    features: Any,
) -> tuple[bool, float | None]:
    """
    Run Isolation Forest anomaly detection.

    Isolation Forest:
        -1 = anomaly
         1 = normal

    A lower decision_function score indicates more
    anomalous behaviour.

    The returned score is a raw decision-function score,
    not an anomaly probability.
    """

    if not hasattr(model, "predict"):
        raise TypeError(
            "Anomaly model must support predict()."
        )

    prediction = model.predict(features)[0]
    prediction = int(prediction)

    if prediction not in (-1, 1):
        raise ValueError(
            f"Unexpected anomaly prediction: {prediction}"
        )

    detected = prediction == -1

    score = None

    if hasattr(model, "decision_function"):
        score = float(
            model.decision_function(features)[0]
        )

    return detected, score
