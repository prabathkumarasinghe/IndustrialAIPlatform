from app.maintenance.maintenance_advisor import (
    build_required_spare_parts,
    build_recommendations,
    determine_action,
    determine_failure_mode,
    determine_maintenance_priority,
    estimate_downtime_hours,
)
from app.maintenance.remaining_life import estimate_remaining_life
from app.prediction.model_loader import (
    load_anomaly_model,
    load_failure_model,
)
from app.prediction.predictor import (
    detect_anomaly,
    get_failure_probability,
    get_prediction_confidence,
)
from app.schemas.anomaly_response import AnomalyResponse
from app.schemas.prediction_request import PredictionRequest
from app.schemas.prediction_response import PredictionResponse
from app.utils.feature_engineering import build_prediction_features


class PredictionService:
    def __init__(self) -> None:
        self._failure_model = load_failure_model()
        self._anomaly_model = load_anomaly_model()

    def predict(
        self,
        request: PredictionRequest,
    ) -> PredictionResponse:
        features = build_prediction_features(request)

        anomaly_detected, anomaly_score = detect_anomaly(
            self._anomaly_model,
            features,
        )

        failure_probability = get_failure_probability(
            self._failure_model,
            features,
        )

        confidence = get_prediction_confidence(
            failure_probability
        )

        failure_mode = determine_failure_mode(request)

        remaining_life = estimate_remaining_life(
            request=request,
            failure_probability=failure_probability,
        )

        priority = determine_maintenance_priority(
            request=request,
            anomaly_detected=anomaly_detected,
            failure_probability=failure_probability,
        )

        recommendations = build_recommendations(
            request=request,
            failure_mode=failure_mode,
            maintenance_priority=priority,
        )
        required_spare_parts = build_required_spare_parts(
            failure_mode=failure_mode,
            maintenance_priority=priority,
        )
        maintenance_decision = determine_action(
            health_status="Critical" if priority.startswith("P1") else "",
            failure_probability=failure_probability,
            anomaly_detected=anomaly_detected,
            shutdown_condition=(
                request.temperature > 90
                or request.vibration > 10
            ),
        )

        anomaly_severity = (
            "Critical"
            if anomaly_detected
            and anomaly_score is not None
            and anomaly_score < -0.15
            else "Warning"
            if anomaly_detected
            else "Normal"
        )

        return PredictionResponse(
            machine_id=request.machine_id,
            anomaly=AnomalyResponse(
                detected=anomaly_detected,
                score=anomaly_score,
                severity=anomaly_severity,
            ),
            equipment_failure=failure_probability >= 0.50,
            failure_probability=round(
                failure_probability,
                4,
            ),
            prediction_confidence=round(
                confidence,
                4,
            ),
            failure_mode=failure_mode,
            remaining_useful_life=remaining_life,
            maintenance_priority=priority,
            recommendations=recommendations,
            required_spare_parts=required_spare_parts,
            estimated_downtime_hours=estimate_downtime_hours(
                required_spare_parts=required_spare_parts,
                maintenance_priority=priority,
            ),
            maintenance_decision=maintenance_decision,
        )

    def predict_failure(
        self,
        machine_id: str,
        sensor_readings: dict | None = None,
    ) -> PredictionResponse:
        readings = sensor_readings or {}

        request = PredictionRequest(
            machine_id=machine_id,
            temperature=float(readings["temperature"]),
            vibration=float(readings["vibration"]),
            pressure=float(readings["pressure"]),
            rpm=float(readings["rpm"]),
            humidity=readings.get("humidity"),
            flow_rate=readings.get("flow_rate"),
            motor_temperature=readings.get(
                "motor_temperature"
            ),
        )

        return self.predict(request)
