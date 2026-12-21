
import logging
from typing import Any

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
    get_prediction_confidence,
)

from app.schemas.anomaly_response import AnomalyResponse
from app.schemas.prediction_request import PredictionRequest
from app.schemas.prediction_response import PredictionResponse

from app.services.sensor_service import SensorService

from app.utils.feature_engineering import FeatureEngineering


logger = logging.getLogger(__name__)


class PredictionService:
    """
    Industrial AI Prediction Service.

    Responsibilities:
        1. Supervised failure prediction using Random Forest.
        2. Unsupervised anomaly detection using Isolation Forest.
        3. Remaining useful life estimation.
        4. Maintenance priority calculation.
        5. Maintenance recommendations.
        6. Maintenance decision support.

    Failure model:
        Experiment C
        - 132 features
        - Partial rolling windows
        - Missingness indicators

    Anomaly model:
        Uses its own training-compatible preprocessing settings.
    """

    MIN_HISTORY_RECORDS = 37
    HISTORY_LIMIT = 40

    # -----------------------------------------------------
    # FAILURE MODEL PREPROCESSING
    # Experiment C configuration
    # -----------------------------------------------------

    FAILURE_PARTIAL_WINDOWS = True
    FAILURE_USE_MISSINGNESS_INDICATORS = True
    EXPECTED_FAILURE_FEATURE_COUNT = 132

    # -----------------------------------------------------
    # ANOMALY MODEL PREPROCESSING
    #
    # IMPORTANT:
    # These defaults must match your actual anomaly
    # model training script. They are not inferred from
    # the failure model's Experiment C configuration.
    # -----------------------------------------------------

    # Keep these values aligned with the Isolation Forest training
    # script and its saved feature-column artifact. Do not copy the
    # Experiment C failure-model settings here.
    ANOMALY_PARTIAL_WINDOWS = False
    ANOMALY_USE_MISSINGNESS_INDICATORS = False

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
        # 1. Load failure model
        # -------------------------------------------------

        self._failure_model = load_failure_model()

        self._failure_feature_columns = (
            load_failure_feature_columns()
        )

        self._failure_threshold = (
            load_failure_threshold()
        )

        # -------------------------------------------------
        # 2. Load anomaly model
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
                "Failure model feature columns are empty."
            )

        if not self._anomaly_feature_columns:
            raise ValueError(
                "Anomaly model feature columns are empty."
            )

        if not 0.0 <= self._failure_threshold <= 1.0:
            raise ValueError(
                "Invalid failure classification threshold."
            )

        if (
            len(self._failure_feature_columns)
            != self.EXPECTED_FAILURE_FEATURE_COUNT
        ):
            raise ValueError(
                "Experiment C feature mismatch. "
                f"Expected {self.EXPECTED_FAILURE_FEATURE_COUNT} "
                f"features, but loaded "
                f"{len(self._failure_feature_columns)}."
            )

        if len(set(self._failure_feature_columns)) != len(
            self._failure_feature_columns
        ):
            raise ValueError(
                "Duplicate failure model feature columns found."
            )

        if len(set(self._anomaly_feature_columns)) != len(
            self._anomaly_feature_columns
        ):
            raise ValueError(
                "Duplicate anomaly model feature columns found."
            )

        # The saved feature-column artifact is authoritative for the
        # anomaly model. The training script must confirm its preprocessing.
        if len(self._anomaly_feature_columns) != 66:
            logger.warning(
                "Anomaly feature count is %s, not the documented 66. "
                "Verify the anomaly training artifact and preprocessing.",
                len(self._anomaly_feature_columns),
            )

        logger.info(
            "PredictionService initialized successfully."
        )

        logger.info(
            "Failure model: %s",
            type(self._failure_model).__name__,
        )

        logger.info(
            "Failure feature count: %s",
            len(self._failure_feature_columns),
        )

        logger.info(
            "Failure threshold: %.4f",
            self._failure_threshold,
        )

        logger.info(
            "Anomaly model: %s",
            type(self._anomaly_model).__name__,
        )

        logger.info(
            "Anomaly feature count: %s",
            len(self._anomaly_feature_columns),
        )

        logger.info(
            "Failure preprocessing: partial_windows=%s, "
            "missingness_indicators=%s",
            self.FAILURE_PARTIAL_WINDOWS,
            self.FAILURE_USE_MISSINGNESS_INDICATORS,
        )

        logger.info(
            "Anomaly preprocessing: partial_windows=%s, "
            "missingness_indicators=%s",
            self.ANOMALY_PARTIAL_WINDOWS,
            self.ANOMALY_USE_MISSINGNESS_INDICATORS,
        )

    # =====================================================
    # REQUEST DIAGNOSTICS
    # =====================================================

    @staticmethod
    def _log_request(
        request: PredictionRequest,
    ) -> None:
        """
        Log the sensor values used by maintenance rules.

        This helps identify differences between repeated
        API requests.
        """

        logger.info(
            "Prediction request: machine_id=%s, "
            "temperature=%s, vibration=%s, pressure=%s, "
            "rpm=%s, humidity=%s, flow_rate=%s, "
            "motor_temperature=%s",
            request.machine_id,
            request.temperature,
            request.vibration,
            request.pressure,
            request.rpm,
            request.humidity,
            request.flow_rate,
            request.motor_temperature,
        )

    # =====================================================
    # HISTORICAL TELEMETRY
    # =====================================================

    async def _get_historical_telemetry(
        self,
        machine_id: str,
    ) -> pd.DataFrame:
        """
        Retrieve and validate historical sensor telemetry.

        The same historical snapshot is reused for both
        failure prediction and anomaly detection within
        a single prediction request.
        """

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
                "Historical telemetry is missing columns: "
                + ", ".join(missing_columns)
            )

        telemetry_df["timestamp"] = pd.to_datetime(
            telemetry_df["timestamp"],
            errors="coerce",
            utc=True,
        )

        telemetry_df = telemetry_df.dropna(
            subset=["timestamp", "machine_id"]
        )

        telemetry_df = telemetry_df[
            telemetry_df["machine_id"] == machine_id
        ].copy()

        telemetry_df = (
            telemetry_df
            .sort_values("timestamp")
            .drop_duplicates(
                subset=["machine_id", "timestamp"],
                keep="last",
            )
            .reset_index(drop=True)
        )

        if len(telemetry_df) < self.MIN_HISTORY_RECORDS:
            raise ValueError(
                f"Insufficient valid telemetry history for "
                f"{machine_id}. Required: "
                f"{self.MIN_HISTORY_RECORDS}, "
                f"available: {len(telemetry_df)}."
            )

        for column in self.REQUIRED_SENSOR_COLUMNS:
            telemetry_df[column] = pd.to_numeric(
                telemetry_df[column],
                errors="coerce",
            )

        sensor_missing_counts = telemetry_df[
            self.REQUIRED_SENSOR_COLUMNS
        ].isna().sum().to_dict()

        logger.info(
            "Historical telemetry loaded: machine=%s, "
            "records=%s, first_timestamp=%s, latest_timestamp=%s, "
            "sensor_missing_counts=%s",
            machine_id,
            len(telemetry_df),
            telemetry_df["timestamp"].iloc[0],
            telemetry_df["timestamp"].iloc[-1],
            sensor_missing_counts,
        )

        return telemetry_df

    # =====================================================
    # MODEL-SPECIFIC FEATURE ENGINEERING
    # =====================================================

    def _build_features(
        self,
        telemetry_df: pd.DataFrame,
        feature_columns: list[str],
        model_name: str,
        partial_windows: bool,
        use_missingness_indicators: bool,
    ) -> pd.DataFrame:
        """
        Generate features using the preprocessing settings
        configured for the requested model.

        Feature selection follows the exact order saved
        during model training.
        """

        # -------------------------------------------------
        # 1. Generate time-series features
        # -------------------------------------------------

        engineered_df = (
            FeatureEngineering.create_time_series_features(
                telemetry_df.copy(),
                partial_windows=partial_windows,
            )
        )

        # -------------------------------------------------
        # 2. Add missingness indicators if required
        # -------------------------------------------------

        if use_missingness_indicators:
            engineered_df = (
                FeatureEngineering.add_missingness_indicators(
                    engineered_df
                )
            )

        # -------------------------------------------------
        # 3. Validate expected feature columns
        # -------------------------------------------------

        missing_features = [
            column
            for column in feature_columns
            if column not in engineered_df.columns
        ]

        if missing_features:
            raise ValueError(
                f"{model_name} feature mismatch. "
                f"Missing columns: {missing_features}"
            )

        # -------------------------------------------------
        # 4. Select latest feature row
        # -------------------------------------------------

        latest_features = (
            engineered_df[feature_columns]
            .tail(1)
            .copy()
        )

        # -------------------------------------------------
        # 5. Numeric conversion
        # -------------------------------------------------

        latest_features = latest_features.apply(
            pd.to_numeric,
            errors="coerce",
        )

        latest_features = latest_features.replace(
            [np.inf, -np.inf],
            np.nan,
        )

        # -------------------------------------------------
        # 6. Validate feature row
        # -------------------------------------------------

        if latest_features.empty:
            raise ValueError(
                f"No {model_name} feature row generated."
            )

        if latest_features.isnull().all(axis=1).iloc[0]:
            raise ValueError(
                f"All {model_name} features are missing."
            )

        if latest_features.shape[1] != len(feature_columns):
            raise ValueError(
                f"Incorrect {model_name} feature count."
            )

        missing_value_count = int(
            latest_features.isna().sum().sum()
        )

        logger.info(
            "%s features generated: count=%s, "
            "missing_values=%s",
            model_name,
            latest_features.shape[1],
            missing_value_count,
        )

        return latest_features

    # =====================================================
    # FAILURE FEATURES
    # =====================================================

    def _build_failure_features(
        self,
        telemetry_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Build the 132 features used by Experiment C.

        66 original features:
            11 raw sensor features
            55 time-series features

        66 missingness indicators.
        """

        features = self._build_features(
            telemetry_df=telemetry_df,
            feature_columns=self._failure_feature_columns,
            model_name="Failure",
            partial_windows=self.FAILURE_PARTIAL_WINDOWS,
            use_missingness_indicators=(
                self.FAILURE_USE_MISSINGNESS_INDICATORS
            ),
        )

        if features.shape[1] != 132:
            raise ValueError(
                "Experiment C requires 132 features. "
                f"Generated: {features.shape[1]}"
            )

        return features

    # =====================================================
    # ANOMALY FEATURES
    # =====================================================

    def _build_anomaly_features(
        self,
        telemetry_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Build features for the trained Isolation Forest.

        Its preprocessing must match the anomaly training
        script, independently of Experiment C.
        """

        return self._build_features(
            telemetry_df=telemetry_df,
            feature_columns=self._anomaly_feature_columns,
            model_name="Anomaly",
            partial_windows=self.ANOMALY_PARTIAL_WINDOWS,
            use_missingness_indicators=(
                self.ANOMALY_USE_MISSINGNESS_INDICATORS
            ),
        )

    # =====================================================
    # MAIN PREDICTION
    # =====================================================

    async def predict(
        self,
        request: PredictionRequest,
    ) -> PredictionResponse:

        machine_id = request.machine_id

        logger.info(
            "================================================"
        )

        logger.info(
            "Starting predictive maintenance for %s",
            machine_id,
        )

        # -------------------------------------------------
        # 1. Log request values
        # -------------------------------------------------

        self._log_request(request)

        # -------------------------------------------------
        # 2. Retrieve one historical telemetry snapshot
        # -------------------------------------------------

        telemetry_df = await (
            self._get_historical_telemetry(machine_id)
        )

        # -------------------------------------------------
        # 3. FAILURE PREDICTION
        # -------------------------------------------------

        logger.info(
            "Starting failure prediction for %s",
            machine_id,
        )

        failure_features = self._build_failure_features(
            telemetry_df
        )

        if not hasattr(
            self._failure_model,
            "predict_proba",
        ):
            raise TypeError(
                "Failure model does not support predict_proba()."
            )

        if not hasattr(
            self._failure_model,
            "classes_",
        ):
            raise TypeError(
                "Failure model does not expose classes_."
            )

        # -------------------------------------------------
        # FAILURE MODEL DIAGNOSTICS
        # Call predict_proba() exactly once and select class 1.
        # -------------------------------------------------

        raw_probability_vector = np.asarray(
            self._failure_model.predict_proba(failure_features)[0],
            dtype=float,
        )
        model_classes = list(self._failure_model.classes_)

        if len(raw_probability_vector) != len(model_classes):
            raise ValueError(
                "Probability vector length does not match model classes: "
                f"{len(raw_probability_vector)} vs {len(model_classes)}."
            )

        if 1 not in model_classes:
            raise ValueError(
                "Failure class 1 was not found in model.classes_: "
                f"{model_classes}. Check the training target labels."
            )

        positive_class_index = model_classes.index(1)
        failure_probability = float(
            raw_probability_vector[positive_class_index]
        )

        feature_row = failure_features.iloc[0]
        feature_stats = feature_row.describe().to_dict()
        missing_feature_count = int(
            failure_features.isna().sum().sum()
        )

        logger.warning("\n========== FAILURE MODEL DEBUG ==========")
        logger.warning("Machine ID: %s", machine_id)
        logger.warning("Model classes: %s", model_classes)
        logger.warning(
            "Raw probability vector: %s",
            raw_probability_vector.tolist(),
        )
        logger.warning("Positive class index: %s", positive_class_index)
        logger.warning(
            "Positive class probability: %.12f",
            failure_probability,
        )
        logger.warning(
            "Failure threshold: %.12f",
            self._failure_threshold,
        )
        logger.warning("Feature shape: %s", failure_features.shape)
        logger.warning(
            "Missing feature count: %s",
            missing_feature_count,
        )
        logger.warning("Feature statistics: %s", feature_stats)
        logger.warning("==========================================\n")

        if not np.isfinite(failure_probability):
            raise ValueError(
                "Failure model returned a non-finite probability."
            )

        if not 0.0 <= failure_probability <= 1.0:
            raise ValueError(
                "Failure probability must be between 0 and 1."
            )

        if not np.isfinite(failure_probability):
            raise ValueError(
                "Failure model returned a non-finite probability."
            )

        if not 0.0 <= failure_probability <= 1.0:
            raise ValueError(
                "Failure probability must be between 0 and 1."
            )

        # -------------------------------------------------
        # 4. Apply validated Experiment C threshold
        # -------------------------------------------------

        equipment_failure = (
            failure_probability >= self._failure_threshold
        )

        confidence = get_prediction_confidence(
            failure_probability
        )

        logger.info(
            "Failure prediction result: machine=%s, "
            "probability=%.8f, threshold=%.4f, "
            "equipment_failure=%s, heuristic_certainty=%.4f",
            machine_id,
            failure_probability,
            self._failure_threshold,
            equipment_failure,
            confidence,
        )

        # -------------------------------------------------
        # 5. ANOMALY DETECTION
        # -------------------------------------------------

        logger.info(
            "Starting anomaly detection for %s",
            machine_id,
        )

        anomaly_features = self._build_anomaly_features(
            telemetry_df
        )

        anomaly_prediction = int(
            self._anomaly_model.predict(anomaly_features)[0]
        )

        if anomaly_prediction not in (-1, 1):
            raise ValueError(
                "Isolation Forest returned an unexpected prediction: "
                f"{anomaly_prediction}"
            )

        anomaly_detected, anomaly_score = detect_anomaly(
            self._anomaly_model,
            anomaly_features,
        )

        if anomaly_detected != (anomaly_prediction == -1):
            raise RuntimeError(
                "Anomaly prediction mismatch between diagnostic and predictor."
            )

        logger.info(
            "Anomaly model raw output: machine=%s, prediction=%s, "
            "detected=%s, decision_function_score=%s, "
            "feature_count=%s, missing_features=%s, model_type=%s",
            machine_id,
            anomaly_prediction,
            anomaly_detected,
            anomaly_score,
            anomaly_features.shape[1],
            int(anomaly_features.isna().sum().sum()),
            type(self._anomaly_model).__name__,
        )

        # -------------------------------------------------
        # 6. MAINTENANCE ANALYSIS
        # -------------------------------------------------

        failure_mode = determine_failure_mode(
            request
        )

        remaining_life = estimate_remaining_life(
            request=request,
            failure_probability=failure_probability,
        )

        logger.info(
            "RUL estimate generated independently of the binary failure "
            "decision: machine=%s, failure_probability=%.10f, rul=%s",
            machine_id,
            failure_probability,
            remaining_life,
        )

        priority = determine_maintenance_priority(
            request=request,
            anomaly_detected=anomaly_detected,
            failure_probability=failure_probability,
        )

        # A rule-based suspected failure mode is a diagnostic lead, not
        # proof of an imminent failure. If no ML failure/anomaly is present,
        # schedule an inspection rather than leaving a diagnosed issue at P4.
        if (
            failure_mode
            and not equipment_failure
            and not anomaly_detected
            and str(priority).startswith("P4")
        ):
            priority = "P3 - Scheduled inspection"

        recommendations = build_recommendations(
            request=request,
            failure_mode=failure_mode,
            maintenance_priority=priority,
        )

        if str(priority).startswith(("P1", "P2")):
            required_spare_parts = build_required_spare_parts(
                failure_mode=failure_mode,
                maintenance_priority=priority,
            )
        else:
            # Avoid recommending procurement before inspection confirms
            # which component, if any, actually needs replacement.
            required_spare_parts = []

        logger.info(
            "Maintenance analysis: machine=%s, "
            "failure_mode=%s, priority=%s",
            machine_id,
            failure_mode,
            priority,
        )

        logger.info(
            "Maintenance recommendations: %s",
            recommendations,
        )

        logger.info(
            "Required spare parts: %s",
            required_spare_parts,
        )

        # -------------------------------------------------
        # 7. MAINTENANCE DECISION
        # -------------------------------------------------

        shutdown_condition = bool(
            request.temperature > 90
            or request.vibration > 10
        )

        maintenance_decision = determine_action(
            health_status=("Critical" if shutdown_condition else ""),
            failure_probability=failure_probability,
            anomaly_detected=anomaly_detected,
            shutdown_condition=shutdown_condition,
            maintenance_priority=priority,
        )

        logger.info(
            "Maintenance decision: %s",
            maintenance_decision,
        )

        # -------------------------------------------------
        # 8. ANOMALY SEVERITY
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
        # 9. ESTIMATED DOWNTIME
        # -------------------------------------------------

        estimated_downtime = estimate_downtime_hours(
            required_spare_parts=required_spare_parts,
            maintenance_priority=priority,
        )

        # -------------------------------------------------
        # 10. BUILD RESPONSE
        # -------------------------------------------------

        response = PredictionResponse(
            machine_id=machine_id,

            anomaly=AnomalyResponse(
                detected=anomaly_detected,
                score=anomaly_score,
                severity=anomaly_severity,
            ),

            equipment_failure=equipment_failure,

            # Eight decimal places prevent small non-zero probabilities
            # from being rounded to 0.0000 in the API response.
            failure_probability=round(
                failure_probability,
                8,
            ),

           prediction_confidence=(
    round(confidence, 4)
    if confidence is not None
    else None
),

            failure_mode=failure_mode,

            remaining_useful_life=remaining_life,

            maintenance_priority=priority,

            recommendations=recommendations,

            required_spare_parts=required_spare_parts,

            estimated_downtime_hours=estimated_downtime,

            maintenance_decision=maintenance_decision,
        )

        logger.info(
            "Predictive maintenance completed: machine=%s",
            machine_id,
        )

        logger.info(
            "================================================"
        )

        return response

    # =====================================================
    # API COMPATIBILITY
    # =====================================================

    async def predict_failure(
        self,
        machine_id: str,
        sensor_readings: dict | None = None,
    ) -> PredictionResponse:
        """
        Preserve the existing predict_failure API method.

        Historical telemetry is used by the ML models.
        Current sensor readings are used by maintenance
        analysis and decision-support functions.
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
