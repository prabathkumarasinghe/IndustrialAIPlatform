
import logging

import numpy as np
import pandas as pd

from app.maintenance.maintenance_advisor import (
    build_required_spare_parts,
    build_recommendations,
    determine_action,
    determine_failure_mode,
    determine_maintenance_priority,
    estimate_downtime_hours,
)

from app.maintenance.remaining_life import (
    estimate_remaining_life,
)

from app.prediction.model_loader import (
    load_anomaly_feature_columns,
    load_anomaly_model,
    load_failure_feature_columns,
    load_failure_model,
    load_failure_threshold,
)

from app.prediction.predictor import (
    detect_anomaly,
    get_failure_probability,
    get_prediction_confidence,
)

from app.schemas.anomaly_response import AnomalyResponse
from app.schemas.prediction_request import PredictionRequest
from app.schemas.prediction_response import PredictionResponse

from app.services.sensor_service import SensorService

from app.utils.feature_engineering import (
    FeatureEngineering,
)


logger = logging.getLogger(__name__)


class PredictionService:
    """
    Coordinates:

    1. Supervised failure prediction using Random Forest.
    2. Unsupervised anomaly detection using Isolation Forest.
    3. Remaining useful life estimation.
    4. Maintenance priority and recommendations.
    5. Maintenance decision support.

    Both ML models use historical telemetry and the
    same time-series feature engineering implementation.
    """

    MIN_HISTORY_RECORDS = 37
    HISTORY_LIMIT = 40

    REQUIRED_SENSOR_COLUMNS = [
        "bearing_temperature",
        "motor_temperature",
        "vibration",
        "pressure",
        "flow",
        "rpm",
        "humidity",
        "motor_current",
        "energy_consumption",
        "ambient_temperature",
        "suction_pressure",
    ]

    def __init__(
        self,
        sensor_service: SensorService | None = None,
    ) -> None:

        # -------------------------------------------------
        # 1. Load trained failure prediction model
        # -------------------------------------------------

        self._failure_model = load_failure_model()

        self._failure_feature_columns = (
            load_failure_feature_columns()
        )

        self._failure_threshold = (
            load_failure_threshold()
        )

        # -------------------------------------------------
        # 2. Load trained anomaly detection model
        # -------------------------------------------------

        self._anomaly_model = load_anomaly_model()

        self._anomaly_feature_columns = (
            load_anomaly_feature_columns()
        )

        # -------------------------------------------------
        # 3. Sensor service
        # -------------------------------------------------

        self._sensor_service = (
            sensor_service or SensorService()
        )

        # -------------------------------------------------
        # 4. Validate model configuration
        # -------------------------------------------------

        if not self._failure_feature_columns:
            raise ValueError(
                "Failure feature column configuration is empty."
            )

        if not self._anomaly_feature_columns:
            raise ValueError(
                "Anomaly feature column configuration is empty."
            )

        if not 0.0 <= self._failure_threshold <= 1.0:
            raise ValueError(
                "Invalid failure classification threshold."
            )

        logger.info(
            "PredictionService initialized successfully. "
            "Failure features: %s | "
            "Anomaly features: %s | "
            "Failure threshold: %.4f",
            len(self._failure_feature_columns),
            len(self._anomaly_feature_columns),
            self._failure_threshold,
        )

    # =====================================================
    # SHARED HISTORICAL FEATURE ENGINEERING
    # =====================================================

    async def _build_historical_features(
        self,
        machine_id: str,
        feature_columns: list[str],
        model_name: str,
    ) -> pd.DataFrame:
        """
        Retrieve historical telemetry and generate
        the latest feature row for the requested model.

        The feature columns are selected in exactly the
        same order used during model training.
        """

        # Retrieve historical sensor records.
        history = await (
            self._sensor_service.get_historical_telemetry(
                machine_id=machine_id,
                limit=self.HISTORY_LIMIT,
            )
        )

        if not history:
            raise ValueError(
                f"No historical telemetry found for {machine_id}."
            )

        telemetry_df = pd.DataFrame(history)

        # -------------------------------------------------
        # Validate required columns
        # -------------------------------------------------

        required_columns = [
            "machine_id",
            "timestamp",
            *self.REQUIRED_SENSOR_COLUMNS,
        ]

        missing_columns = [
            column
            for column in required_columns
            if column not in telemetry_df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"{model_name} telemetry is missing columns: "
                + ", ".join(missing_columns)
            )

        # -------------------------------------------------
        # Timestamp processing
        # -------------------------------------------------

        telemetry_df["timestamp"] = pd.to_datetime(
            telemetry_df["timestamp"],
            errors="coerce",
        )

        telemetry_df = telemetry_df.dropna(
            subset=["timestamp"]
        )

        telemetry_df = (
            telemetry_df
            .sort_values("timestamp")
            .reset_index(drop=True)
        )

        # -------------------------------------------------
        # Validate history length
        # -------------------------------------------------

        if len(telemetry_df) < self.MIN_HISTORY_RECORDS:
            raise ValueError(
                f"Insufficient valid telemetry history for "
                f"{machine_id}. Required: "
                f"{self.MIN_HISTORY_RECORDS}, "
                f"available: {len(telemetry_df)}."
            )

        # -------------------------------------------------
        # Sensor value conversion
        # -------------------------------------------------

        for column in self.REQUIRED_SENSOR_COLUMNS:
            telemetry_df[column] = pd.to_numeric(
                telemetry_df[column],
                errors="coerce",
            )

        # -------------------------------------------------
        # Generate the same features used during training
        # -------------------------------------------------

        engineered_df = (
            FeatureEngineering.create_time_series_features(
                telemetry_df
            )
        )

        # -------------------------------------------------
        # Validate model feature columns
        # -------------------------------------------------

        missing_features = [
            column
            for column in feature_columns
            if column not in engineered_df.columns
        ]

        if missing_features:
            raise ValueError(
                f"{model_name} feature mismatch. "
                f"Missing columns: "
                + ", ".join(missing_features)
            )

        # -------------------------------------------------
        # Select latest feature row
        # -------------------------------------------------

        latest_features = (
            engineered_df[feature_columns]
            .tail(1)
            .copy()
        )

        # Convert to numeric.
        latest_features = latest_features.apply(
            pd.to_numeric,
            errors="coerce",
        )

        # Replace infinite values with NaN.
        # The trained model pipeline handles missing values.
        latest_features = latest_features.replace(
            [np.inf, -np.inf],
            np.nan,
        )

        # Reject completely empty feature rows.
        if latest_features.isnull().all(axis=1).iloc[0]:
            raise ValueError(
                f"All {model_name} features are missing "
                f"for {machine_id}."
            )

        # Validate feature count.
        if latest_features.shape[1] != len(feature_columns):
            raise ValueError(
                f"Incorrect number of {model_name} features."
            )

        logger.debug(
            "Generated %s %s features for %s.",
            latest_features.shape[1],
            model_name,
            machine_id,
        )

        return latest_features

    # =====================================================
    # FAILURE MODEL FEATURES
    # =====================================================

    async def _build_failure_features(
        self,
        machine_id: str,
    ) -> pd.DataFrame:
        """
        Build the 66 historical features required
        by the trained Random Forest classifier.
        """

        return await self._build_historical_features(
            machine_id=machine_id,
            feature_columns=self._failure_feature_columns,
            model_name="Failure",
        )

    # =====================================================
    # ANOMALY MODEL FEATURES
    # =====================================================

    async def _build_anomaly_features(
        self,
        machine_id: str,
    ) -> pd.DataFrame:
        """
        Build the historical features required
        by the trained Isolation Forest model.
        """

        return await self._build_historical_features(
            machine_id=machine_id,
            feature_columns=self._anomaly_feature_columns,
            model_name="Anomaly",
        )

    # =====================================================
    # MAIN PREDICTION
    # =====================================================

    async def predict(
        self,
        request: PredictionRequest,
    ) -> PredictionResponse:

        machine_id = request.machine_id

        # -------------------------------------------------
        # 1. FAILURE PREDICTION
        # -------------------------------------------------

        logger.info(
            "Starting failure prediction for %s",
            machine_id,
        )

        failure_features = await (
            self._build_failure_features(
                machine_id
            )
        )

        # -------------------------------------------------
        # TEMPORARY FAILURE MODEL DIAGNOSTICS
        # Remove this diagnostic block after troubleshooting.
        # -------------------------------------------------

        logger.info("========== FAILURE MODEL DIAGNOSTICS ==========")
        logger.info(
            "Machine: %s | Feature shape: %s",
            machine_id,
            failure_features.shape,
        )
        logger.info(
            "Model classes: %s",
            self._failure_model.classes_,
        )

        raw_probabilities = self._failure_model.predict_proba(
            failure_features
        )[0]

        logger.info(
            "Raw failure probabilities: %s",
            raw_probabilities.tolist(),
        )
        logger.info(
            "Feature values: %s",
            failure_features.iloc[0].to_dict(),
        )

        failure_probability = get_failure_probability(
            self._failure_model,
            failure_features,
        )
        failure_probability = float(failure_probability)

        logger.info(
            "Extracted failure probability: %.8f",
            failure_probability,
        )
        logger.info(
            "Failure threshold: %.4f",
            self._failure_threshold,
        )
        logger.info("================================================")

        # Apply the threshold selected during validation.
        equipment_failure = (
            failure_probability >= self._failure_threshold
        )

        confidence = get_prediction_confidence(
            failure_probability
        )

        logger.info(
            "Failure prediction completed for %s. "
            "Probability: %.4f | Threshold: %.4f | "
            "Predicted failure: %s",
            machine_id,
            failure_probability,
            self._failure_threshold,
            equipment_failure,
        )

        # -------------------------------------------------
        # 2. ANOMALY DETECTION
        # -------------------------------------------------

        logger.info(
            "Starting anomaly detection for %s",
            machine_id,
        )

        anomaly_features = await (
            self._build_anomaly_features(
                machine_id
            )
        )

        anomaly_detected, anomaly_score = detect_anomaly(
            self._anomaly_model,
            anomaly_features,
        )

        logger.info(
            "Anomaly detection completed for %s. "
            "Detected: %s | Score: %s",
            machine_id,
            anomaly_detected,
            anomaly_score,
        )

        # -------------------------------------------------
        # 3. MAINTENANCE ANALYSIS
        # -------------------------------------------------

        failure_mode = determine_failure_mode(
            request
        )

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

        # -------------------------------------------------
        # 4. MAINTENANCE DECISION
        # -------------------------------------------------

        maintenance_decision = determine_action(
            health_status=(
                "Critical"
                if priority.startswith("P1")
                else ""
            ),
            failure_probability=failure_probability,
            anomaly_detected=anomaly_detected,
            shutdown_condition=(
                request.temperature > 90
                or request.vibration > 10
            ),
        )

        # -------------------------------------------------
        # 5. ANOMALY SEVERITY
        # -------------------------------------------------

        anomaly_severity = (
            "Critical"
            if (
                anomaly_detected
                and anomaly_score is not None
                and anomaly_score < -0.15
            )
            else "Warning"
            if anomaly_detected
            else "Normal"
        )

        # -------------------------------------------------
        # 6. ESTIMATED DOWNTIME
        # -------------------------------------------------

        estimated_downtime = estimate_downtime_hours(
            required_spare_parts=required_spare_parts,
            maintenance_priority=priority,
        )

        # -------------------------------------------------
        # 7. BUILD PREDICTION RESPONSE
        # -------------------------------------------------

        response = PredictionResponse(
            machine_id=machine_id,

            anomaly=AnomalyResponse(
                detected=anomaly_detected,
                score=anomaly_score,
                severity=anomaly_severity,
            ),

            equipment_failure=equipment_failure,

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

            estimated_downtime_hours=(
                estimated_downtime
            ),

            maintenance_decision=maintenance_decision,
        )

        logger.info(
            "Prediction completed successfully for %s.",
            machine_id,
        )

        return response

    # =====================================================
    # PREDICT FAILURE API COMPATIBILITY
    # =====================================================

    async def predict_failure(
        self,
        machine_id: str,
        sensor_readings: dict | None = None,
    ) -> PredictionResponse:
        """
        Preserve the existing API method.

        Current sensor readings are used to construct
        PredictionRequest for maintenance analysis.

        The trained failure and anomaly models use
        historical telemetry retrieved by machine_id.
        """

        readings = sensor_readings or {}

        required_readings = [
            "temperature",
            "vibration",
            "pressure",
            "rpm",
        ]

        missing_readings = [
            field
            for field in required_readings
            if (
                field not in readings
                or readings[field] is None
            )
        ]

        if missing_readings:
            raise ValueError(
                "Missing required sensor readings: "
                + ", ".join(missing_readings)
            )

        request = PredictionRequest(
            machine_id=machine_id,

            temperature=float(
                readings["temperature"]
            ),

            vibration=float(
                readings["vibration"]
            ),

            pressure=float(
                readings["pressure"]
            ),

            rpm=float(
                readings["rpm"]
            ),

            humidity=(
                float(readings["humidity"])
                if readings.get("humidity") is not None
                else None
            ),

            flow_rate=(
                float(readings["flow_rate"])
                if readings.get("flow_rate") is not None
                else None
            ),

            motor_temperature=(
                float(readings["motor_temperature"])
                if readings.get("motor_temperature") is not None
                else None
            ),
        )

        return await self.predict(request)
