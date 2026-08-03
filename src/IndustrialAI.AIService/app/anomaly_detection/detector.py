from app.anomaly_detection.isolation_forest import IsolationForestModel


class AnomalyDetector:

    def __init__(self):
        self.model = IsolationForestModel()

    def detect(self, data):

        values = [
            data.temperature,
            data.vibration,
            data.pressure,
            data.rpm
        ]

        result = self.model.detect(values)
        bearing_degradation_detected = (
            data.vibration >= 5
            or (
                data.motor_temperature is not None
                and data.motor_temperature >= 85
            )
        )
        severity = self._severity(
            detected=result["detected"],
            score=result["score"],
            bearing_degradation_detected=bearing_degradation_detected,
        )

        result.update(
            {
                "severity": severity,
            }
        )

        return result

    @staticmethod
    def _severity(
        detected: bool,
        score: float | None,
        bearing_degradation_detected: bool,
    ) -> str:
        if bearing_degradation_detected:
            return "High"

        if detected and score is not None and score < -0.1:
            return "High"

        if detected:
            return "Medium"

        return "Low"
