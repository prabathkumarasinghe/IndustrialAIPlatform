
import asyncio
import pandas as pd

from app.services.sensor_service import SensorService
from app.utils.feature_engineering import FeatureEngineering

from app.prediction.model_loader import (
    load_anomaly_feature_columns,
    load_anomaly_model,
)

from app.prediction.predictor import detect_anomaly


async def test_anomaly_integration():

    machine_id = "M-101"

    print("\n" + "=" * 60)
    print("INDUSTRIAL AI - ANOMALY INTEGRATION TEST")
    print("=" * 60)

    try:

        # --------------------------------------------------
        # 1. INITIALIZE SENSOR SERVICE
        # --------------------------------------------------

        print("\n[1/6] Initializing SensorService...")

        sensor_service = SensorService()

        print("SensorService initialized successfully.")

        # --------------------------------------------------
        # 2. RETRIEVE HISTORICAL TELEMETRY
        # --------------------------------------------------

        print("\n[2/6] Retrieving historical telemetry...")

        history = await sensor_service.get_historical_telemetry(
            machine_id=machine_id,
            limit=40,
        )

        if len(history) < 37:
            raise ValueError(
                f"Insufficient telemetry records: {len(history)}. "
                "At least 37 records are required."
            )

        print("Machine ID:", machine_id)
        print("Historical records:", len(history))

        df = pd.DataFrame(history)

        # Add machine_id required by FeatureEngineering
        df["machine_id"] = machine_id

        print("Raw telemetry shape:", df.shape)

        print("Available columns:")
        print(list(df.columns))

        # --------------------------------------------------
        # 3. VALIDATE AND HANDLE MISSING TELEMETRY
        # --------------------------------------------------

        print("\n[3/6] Validating telemetry data...")

        required_sensor_columns = [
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

        # Validate required columns
        missing_columns = [
            column
            for column in required_sensor_columns
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing telemetry columns: {missing_columns}"
            )

        # Validate timestamps
        parsed_timestamps = pd.to_datetime(
            df["timestamp"],
            errors="coerce"
        )

        if parsed_timestamps.isna().any():
            raise ValueError(
                "Invalid or missing timestamps found in telemetry."
            )

        # Sort chronologically
        df["_parsed_timestamp"] = parsed_timestamps

        df = (
            df.sort_values("_parsed_timestamp")
            .set_index("_parsed_timestamp")
        )

        # Convert sensor values to numeric
        for column in required_sensor_columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        # Check missing values
        missing_values = df[
            required_sensor_columns
        ].isnull().sum()

        if missing_values.any():

            print("\nMissing sensor values detected:")

            print(missing_values[missing_values > 0])

            print("\nApplying time-series interpolation...")

            df[required_sensor_columns] = (
                df[required_sensor_columns]
                .interpolate(
                    method="time",
                    limit_direction="both"
                )
                .ffill()
                .bfill()
            )

        # Validate remaining missing values
        remaining_missing = df[
            required_sensor_columns
        ].isnull().sum()

        if remaining_missing.any():
            raise ValueError(
                "Unable to resolve missing sensor values:\n"
                f"{remaining_missing[remaining_missing > 0]}"
            )

        # Validate infinite sensor values
        if not (
            df[required_sensor_columns]
            .apply(
                lambda column: column.abs().lt(float("inf"))
            )
            .all()
            .all()
        ):
            raise ValueError(
                "Infinite sensor values detected."
            )

        # Restore DataFrame structure
        df = df.reset_index(drop=True)

        # Ensure machine_id is preserved
        df["machine_id"] = machine_id

        print("\nMissing values successfully handled.")

        print(
            "Remaining missing values:",
            int(
                df[required_sensor_columns]
                .isnull()
                .sum()
                .sum()
            )
        )

        print("Validated telemetry shape:", df.shape)

        print("Telemetry validation successful.")

        # --------------------------------------------------
        # 4. GENERATE TIME-SERIES FEATURES
        # --------------------------------------------------

        print("\n[4/6] Generating time-series features...")

        engineered_df = (
            FeatureEngineering.create_time_series_features(
                df
            )
        )

        if engineered_df.empty:
            raise ValueError(
                "Feature engineering returned an empty DataFrame."
            )

        print(
            "Engineered DataFrame shape:",
            engineered_df.shape
        )

        print(
            "Generated feature columns:",
            len(engineered_df.columns)
        )

        # --------------------------------------------------
        # 5. LOAD MODEL AND TRAINING FEATURE COLUMNS
        # --------------------------------------------------

        print("\n[5/6] Loading anomaly detection model...")

        feature_columns = load_anomaly_feature_columns()

        if not feature_columns:
            raise ValueError(
                "No anomaly feature columns were loaded."
            )

        print(
            "Expected training features:",
            len(feature_columns)
        )

        # Validate expected training feature count
        if len(feature_columns) != 66:
            raise ValueError(
                f"Expected 66 trained features, "
                f"but found {len(feature_columns)}."
            )

        # Check feature compatibility
        missing_features = [
            column
            for column in feature_columns
            if column not in engineered_df.columns
        ]

        if missing_features:
            raise ValueError(
                "Feature mismatch between training and inference. "
                f"Missing features: {missing_features}"
            )

        # Select latest engineered observation
        features = engineered_df[
            feature_columns
        ].tail(1).copy()

        if features.shape != (1, 66):
            raise ValueError(
                f"Expected feature shape (1, 66), "
                f"got {features.shape}."
            )

        # Validate missing feature values
        if features.isnull().any().any():
            raise ValueError(
                "Latest engineered feature row contains NaN values."
            )

        # Validate numeric feature types
        if not all(
            pd.api.types.is_numeric_dtype(dtype)
            for dtype in features.dtypes
        ):
            raise TypeError(
                "All anomaly model features must be numeric."
            )

        # Validate infinite feature values
        if not (
            features.apply(
                lambda column: column.abs().lt(float("inf"))
            ).all().all()
        ):
            raise ValueError(
                "Infinite values found in engineered features."
            )

        print("Generated feature shape:", features.shape)

        print("Feature validation successful.")

        # Load trained Isolation Forest model
        model = load_anomaly_model()

        if model is None:
            raise ValueError(
                "Failed to load Isolation Forest model."
            )

        print("Isolation Forest model loaded successfully.")

        # --------------------------------------------------
        # 6. RUN ANOMALY DETECTION
        # --------------------------------------------------

        print("\n[6/6] Running anomaly detection...")

        detected, score = detect_anomaly(
            model,
            features,
        )

        # --------------------------------------------------
        # DISPLAY RESULTS
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("ANOMALY DETECTION RESULT")
        print("=" * 60)

        print("Machine ID:", machine_id)
        print("Historical records:", len(history))
        print("Model features:", len(feature_columns))

        print("Anomaly detected:", bool(detected))
        print("Anomaly score:", score)

        if detected:
            print(
                "\nWARNING: Abnormal machine behaviour detected."
            )
        else:
            print(
                "\nMachine behaviour classified as normal."
            )

        print("\n" + "=" * 60)
        print("ANOMALY INTEGRATION TEST PASSED")
        print("=" * 60)

    except Exception as error:

        print("\n" + "=" * 60)
        print("ANOMALY INTEGRATION TEST FAILED")
        print("=" * 60)

        print("Error type:", type(error).__name__)
        print("Error message:", str(error))

        raise


if __name__ == "__main__":
    asyncio.run(test_anomaly_integration())
