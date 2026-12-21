
import asyncio
import logging

import pandas as pd

from app.services.sensor_service import SensorService
from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)
from app.prediction.model_loader import (
    load_anomaly_feature_columns,
    load_anomaly_model,
)


logging.basicConfig(level=logging.INFO)

MACHINE_IDS = ["M-101", "M-102", "M-103"]

HISTORY_LIMIT = 40
MIN_HISTORY_RECORDS = 37


async def test_machine(
    machine_id: str,
    sensor_service: SensorService,
    model,
    feature_columns: list[str],
) -> dict:

    print("\n" + "=" * 60)
    print(f"ANOMALY TEST: {machine_id}")
    print("=" * 60)

    try:

        # ------------------------------------------
        # 1. Retrieve historical telemetry
        # ------------------------------------------

        history = await sensor_service.get_historical_telemetry(
            machine_id=machine_id,
            limit=HISTORY_LIMIT,
        )

        if not history:
            raise ValueError(
                "No historical telemetry returned."
            )

        df = pd.DataFrame(history)

        print(f"Historical records: {len(df)}")
        print(f"Raw telemetry shape: {df.shape}")

        # ------------------------------------------
        # 2. Validate telemetry
        # ------------------------------------------

        required_columns = [
            "machine_id",
            "timestamp",
            *SENSOR_COLUMNS,
        ]

        missing_columns = [
            col
            for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing columns: {missing_columns}"
            )

        if len(df) < MIN_HISTORY_RECORDS:
            raise ValueError(
                f"Expected at least {MIN_HISTORY_RECORDS} "
                f"records, received {len(df)}."
            )

        if not (df["machine_id"] == machine_id).all():
            raise ValueError(
                f"Unexpected machine ID in telemetry for {machine_id}."
            )

        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            errors="coerce",
        )

        if df["timestamp"].isna().any():
            raise ValueError(
                "Invalid timestamps detected."
            )

        df = df.sort_values(
            "timestamp"
        ).reset_index(drop=True)

        for column in SENSOR_COLUMNS:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            )

        print("Telemetry validation successful.")

        missing_values = df[SENSOR_COLUMNS].isna().sum()

        if missing_values.sum() > 0:
            print("Missing sensor values:")
            print(missing_values[missing_values > 0])

        # ------------------------------------------
        # 3. Generate time-series features
        # ------------------------------------------

        engineered_df = (
            FeatureEngineering.create_time_series_features(df)
        )

        print(
            f"Engineered DataFrame shape: "
            f"{engineered_df.shape}"
        )

        # ------------------------------------------
        # 4. Validate model features
        # ------------------------------------------

        missing_features = [
            col
            for col in feature_columns
            if col not in engineered_df.columns
        ]

        if missing_features:
            raise ValueError(
                f"Missing model features: {missing_features}"
            )

        latest_features = engineered_df[
            feature_columns
        ].iloc[[-1]].copy()

        print(
            f"Expected training features: "
            f"{len(feature_columns)}"
        )

        print(
            f"Generated feature shape: "
            f"{latest_features.shape}"
        )

        if latest_features.shape[1] != 66:
            raise ValueError(
                f"Expected 66 features, received "
                f"{latest_features.shape[1]}."
            )

        # ------------------------------------------
        # 5. Run Isolation Forest
        # ------------------------------------------

        prediction = model.predict(
            latest_features
        )[0]

        anomaly_score = model.decision_function(
            latest_features
        )[0]

        is_anomaly = prediction == -1

        print(f"Machine ID: {machine_id}")
        print(f"Anomaly detected: {is_anomaly}")
        print(f"Anomaly score: {anomaly_score:.6f}")

        if is_anomaly:
            print(
                "WARNING: Abnormal machine behaviour detected."
            )
        else:
            print(
                "Machine classified as normal."
            )

        return {
            "machine_id": machine_id,
            "status": "PASSED",
            "anomaly": bool(is_anomaly),
            "anomaly_score": float(anomaly_score),
            "error": None,
        }

    except Exception as exc:

        logging.exception(
            "Anomaly integration test failed for %s",
            machine_id,
        )

        return {
            "machine_id": machine_id,
            "status": "FAILED",
            "anomaly": None,
            "anomaly_score": None,
            "error": str(exc),
        }


async def main():

    print("\nINDUSTRIAL AI - MULTI-MACHINE ANOMALY TEST")
    print("=" * 60)

    # ------------------------------------------
    # 1. Initialize services and model
    # ------------------------------------------

    sensor_service = SensorService()

    model = load_anomaly_model()

    feature_columns = load_anomaly_feature_columns()

    if model is None:
        raise RuntimeError(
            "Anomaly detection model could not be loaded."
        )

    if not feature_columns:
        raise RuntimeError(
            "Anomaly feature columns could not be loaded."
        )

    print(f"Model loaded: {model is not None}")
    print(f"Expected features: {len(feature_columns)}")

    # ------------------------------------------
    # 2. Test all machines
    # ------------------------------------------

    results = []

    for machine_id in MACHINE_IDS:

        result = await test_machine(
            machine_id=machine_id,
            sensor_service=sensor_service,
            model=model,
            feature_columns=feature_columns,
        )

        results.append(result)

    # ------------------------------------------
    # 3. Final summary
    # ------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL TEST SUMMARY")
    print("=" * 60)

    for result in results:

        print(
            f"{result['machine_id']}: "
            f"{result['status']} | "
            f"Anomaly: {result['anomaly']} | "
            f"Score: {result['anomaly_score']} | "
            f"Error: {result['error']}"
        )

    passed = sum(
        result["status"] == "PASSED"
        for result in results
    )

    failed = len(results) - passed

    print("\n" + "-" * 60)
    print(f"Tests passed: {passed}/{len(results)}")
    print(f"Tests failed: {failed}/{len(results)}")

    if failed == 0:
        print(
            "\nALL MACHINE INTEGRATION TESTS PASSED."
        )
    else:
        print(
            "\nSOME MACHINE TESTS FAILED. "
            "Check the errors above."
        )


if __name__ == "__main__":
    asyncio.run(main())
