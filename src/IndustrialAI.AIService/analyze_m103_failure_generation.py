
from pathlib import Path
import pandas as pd
import numpy as np


def find_project_root():
    for parent in Path(__file__).resolve().parents:
        if (
            (parent / "data" / "telemetry").exists()
            and (parent / "app").exists()
        ):
            return parent

    raise FileNotFoundError("Project root not found.")


ROOT = find_project_root()

DATASET = (
    ROOT / "data" / "telemetry"
    / "m101_sensor_telemetry.csv"
)

PREDICTIONS = (
    ROOT / "evaluation_results"
    / "failure_model_test_predictions.csv"
)

OUTPUT = (
    ROOT / "evaluation_results"
    / "m103_generation_investigation"
)

OUTPUT.mkdir(parents=True, exist_ok=True)


def main():

    print("=" * 65)
    print("M-103 FAILURE GENERATION INVESTIGATION")
    print("=" * 65)

    df = pd.read_csv(DATASET)
    predictions = pd.read_csv(PREDICTIONS)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    predictions["timestamp"] = pd.to_datetime(
        predictions["timestamp"]
    )

    keys = ["machine_id", "timestamp"]

    required = [
        "machine_id",
        "timestamp",
        "actual_failure",
        "predicted_failure",
        "failure_probability",
    ]

    missing = [
        col for col in required
        if col not in predictions.columns
    ]

    if missing:
        raise ValueError(
            f"Missing prediction columns: {missing}"
        )

    # Match test predictions to original telemetry.
    result = predictions.merge(
        df,
        on=keys,
        how="left",
        validate="one_to_one",
        suffixes=("_prediction", "_source"),
        indicator=True,
    )

    if (result["_merge"] != "both").any():
        raise ValueError(
            "Some prediction records could not be matched."
        )

    result = result.drop(columns=["_merge"])

    result = result[
        (result["machine_id"] == "M-103")
        & (result["actual_failure"] == 1)
    ].copy()

    result["prediction_group"] = np.where(
        result["predicted_failure"] == 1,
        "TRUE_POSITIVE",
        "FALSE_NEGATIVE",
    )

    print("\nPrediction groups:")
    print(result["prediction_group"].value_counts())

    # --------------------------------------------------------
    # 1. Compare available simulation labels.
    # --------------------------------------------------------

    label_columns = [
        "condition",
        "fault_mode",
        "fault_severity",
        "rul_hours",
        "failure",
        "failure_within_24h",
        "anomaly",
    ]

    available_labels = [
        col for col in label_columns
        if col in result.columns
    ]

    for col in available_labels:

        print(f"\nDistribution: {col}")

        table = pd.crosstab(
            result["prediction_group"],
            result[col],
            normalize="index"
        ) * 100

        print(table.round(2))

        table.to_csv(
            OUTPUT / f"distribution_{col}.csv"
        )

    # --------------------------------------------------------
    # 2. Compare sensor missingness by prediction group.
    # --------------------------------------------------------

    sensor_columns = [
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

    available_sensors = [
        col for col in sensor_columns
        if col in result.columns
    ]

    missingness = (
        result.groupby("prediction_group")[
            available_sensors
        ]
        .agg(lambda x: x.isna().mean() * 100)
        .T
        .reset_index()
    )

    missingness.columns = [
        "sensor",
        "true_positive_missing_percentage",
        "false_negative_missing_percentage",
    ]

    missingness.to_csv(
        OUTPUT / "m103_raw_sensor_missingness.csv",
        index=False
    )

    print("\nRaw sensor missingness:")
    print(missingness.to_string(index=False))

    # --------------------------------------------------------
    # 3. Compare sensor statistics.
    # --------------------------------------------------------

    sensor_summary = (
        result.groupby("prediction_group")[
            available_sensors
        ]
        .agg(["count", "mean", "median", "std"])
    )

    sensor_summary.to_csv(
        OUTPUT / "m103_sensor_statistics.csv"
    )

    print("\nSensor statistics exported.")

    # --------------------------------------------------------
    # 4. Compare failure probability with RUL.
    # --------------------------------------------------------

    if "rul_hours" in result.columns:

        result["rul_hours"] = pd.to_numeric(
            result["rul_hours"],
            errors="coerce"
        )

        rul_summary = (
            result.groupby("prediction_group")[
                "rul_hours"
            ]
            .agg([
                "count",
                "mean",
                "median",
                "min",
                "max",
            ])
        )

        print("\nRUL comparison:")
        print(rul_summary)

        rul_summary.to_csv(
            OUTPUT / "m103_rul_comparison.csv"
        )

    # --------------------------------------------------------
    # 5. Export complete matched records.
    # --------------------------------------------------------

    result.to_csv(
        OUTPUT / "m103_failure_generation_details.csv",
        index=False
    )

    print("\n" + "=" * 65)
    print("INVESTIGATION COMPLETED")
    print("=" * 65)

    print(f"\nOutput directory: {OUTPUT}")

    for path in sorted(OUTPUT.glob("*.csv")):
        print(path.name)


if __name__ == "__main__":
    main()
