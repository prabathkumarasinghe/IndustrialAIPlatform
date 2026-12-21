
"""
Industrial AI - Failure Model Error Analysis

Analyses:
    - False negatives and false positives
    - Prediction probabilities and threshold margins
    - Errors by machine
    - False-negative time clusters
    - Sensor conditions associated with errors
    - Raw and engineered feature missingness

Input files:
    data/telemetry/m101_sensor_telemetry.csv
    evaluation_results/failure_model_test_predictions.csv
    trained_models/failure_threshold.pkl
    trained_models/failure_feature_columns.pkl

Output files:
    evaluation_results/failure_model_false_negatives.csv
    evaluation_results/failure_model_false_positives.csv
    evaluation_results/failure_model_errors_by_machine.csv
    evaluation_results/failure_model_sensor_error_summary.csv
    evaluation_results/failure_model_feature_missingness.csv
    evaluation_results/failure_model_error_analysis.txt

Run:
    python analyze_failure_model_errors.py

or:
    python tests/analyze_failure_model_errors.py
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT PATH CONFIGURATION
# ============================================================

def find_project_root() -> Path:
    """
    Find IndustrialAI.AIService root.

    Supports both locations:

    IndustrialAI.AIService/
        analyze_failure_model_errors.py

    IndustrialAI.AIService/
        tests/
            analyze_failure_model_errors.py
    """

    script_path = Path(__file__).resolve()

    for candidate in [script_path.parent, *script_path.parents]:

        required_dataset = (
            candidate
            / "data"
            / "telemetry"
            / "m101_sensor_telemetry.csv"
        )

        required_models = candidate / "trained_models"

        if required_dataset.exists() and required_models.exists():
            return candidate

    raise FileNotFoundError(
        "Could not locate IndustrialAI.AIService root.\n"
        "Expected a directory containing:\n"
        "  data/telemetry/m101_sensor_telemetry.csv\n"
        "  trained_models/"
    )


PROJECT_ROOT = find_project_root()

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

EVALUATION_PATH = (
    PROJECT_ROOT
    / "evaluation_results"
    / "failure_model_test_predictions.csv"
)

MODEL_DIR = PROJECT_ROOT / "trained_models"
OUTPUT_DIR = PROJECT_ROOT / "evaluation_results"

THRESHOLD_PATH = MODEL_DIR / "failure_threshold.pkl"
FEATURE_COLUMNS_PATH = MODEL_DIR / "failure_feature_columns.pkl"


# ============================================================
# 2. CONFIGURATION
# ============================================================

MACHINE_COLUMN = "machine_id"
TIMESTAMP_COLUMN = "timestamp"
TARGET_COLUMN = "failure_within_24h"

ERROR_CLUSTER_GAP_HOURS = 24

SENSOR_COLUMNS = [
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


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def print_section(title: str) -> None:
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)


def check_file(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found:\n{path}"
        )


def load_pickle(path: Path):
    check_file(path)
    return joblib.load(path)


def to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


# ============================================================
# 4. LOAD DATA
# ============================================================

def load_data():

    print_section("PROJECT CONFIGURATION")

    print(f"Project root: {PROJECT_ROOT}")
    print(f"Dataset: {DATASET_PATH}")
    print(f"Evaluation: {EVALUATION_PATH}")
    print(f"Model directory: {MODEL_DIR}")

    print_section("LOADING DATA")

    check_file(DATASET_PATH)
    check_file(EVALUATION_PATH)
    check_file(THRESHOLD_PATH)
    check_file(FEATURE_COLUMNS_PATH)

    dataset = pd.read_csv(DATASET_PATH)
    evaluation = pd.read_csv(EVALUATION_PATH)

    threshold = float(load_pickle(THRESHOLD_PATH))
    feature_columns = list(load_pickle(FEATURE_COLUMNS_PATH))

    if not 0 <= threshold <= 1:
        raise ValueError(f"Invalid failure threshold: {threshold}")

    dataset_required = [
        MACHINE_COLUMN,
        TIMESTAMP_COLUMN,
        TARGET_COLUMN,
        *SENSOR_COLUMNS,
    ]

    evaluation_required = [
        MACHINE_COLUMN,
        TIMESTAMP_COLUMN,
        "actual_failure",
        "failure_probability",
        "predicted_failure",
    ]

    missing_dataset = [
        column for column in dataset_required
        if column not in dataset.columns
    ]

    missing_evaluation = [
        column for column in evaluation_required
        if column not in evaluation.columns
    ]

    if missing_dataset:
        raise ValueError(
            f"Dataset is missing columns: {missing_dataset}"
        )

    if missing_evaluation:
        raise ValueError(
            f"Evaluation CSV is missing columns: {missing_evaluation}"
        )

    dataset[TIMESTAMP_COLUMN] = pd.to_datetime(
        dataset[TIMESTAMP_COLUMN],
        errors="coerce",
    )

    evaluation[TIMESTAMP_COLUMN] = pd.to_datetime(
        evaluation[TIMESTAMP_COLUMN],
        errors="coerce",
    )

    dataset = dataset.dropna(
        subset=[MACHINE_COLUMN, TIMESTAMP_COLUMN]
    ).copy()

    evaluation = evaluation.dropna(
        subset=[MACHINE_COLUMN, TIMESTAMP_COLUMN]
    ).copy()

    dataset[MACHINE_COLUMN] = dataset[MACHINE_COLUMN].astype(str)
    evaluation[MACHINE_COLUMN] = evaluation[MACHINE_COLUMN].astype(str)

    dataset[TARGET_COLUMN] = to_numeric(dataset[TARGET_COLUMN])
    evaluation["actual_failure"] = to_numeric(
        evaluation["actual_failure"]
    )
    evaluation["predicted_failure"] = to_numeric(
        evaluation["predicted_failure"]
    )
    evaluation["failure_probability"] = to_numeric(
        evaluation["failure_probability"]
    )

    if dataset[TARGET_COLUMN].isna().any():
        raise ValueError("Dataset contains missing target labels.")

    if evaluation[
        ["actual_failure", "predicted_failure", "failure_probability"]
    ].isna().any().any():
        raise ValueError(
            "Evaluation CSV contains missing predictions or labels."
        )

    dataset[TARGET_COLUMN] = dataset[TARGET_COLUMN].astype(int)
    evaluation["actual_failure"] = (
        evaluation["actual_failure"].astype(int)
    )
    evaluation["predicted_failure"] = (
        evaluation["predicted_failure"].astype(int)
    )

    print(f"Dataset records: {len(dataset):,}")
    print(f"Evaluation records: {len(evaluation):,}")
    print(f"Machines: {sorted(dataset[MACHINE_COLUMN].unique())}")
    print(f"Threshold: {threshold:.10f}")
    print(f"Saved feature columns: {len(feature_columns)}")

    return dataset, evaluation, threshold, feature_columns


# ============================================================
# 5. MATCH PREDICTIONS WITH ORIGINAL SENSOR DATA
# ============================================================

def merge_predictions(
    dataset: pd.DataFrame,
    evaluation: pd.DataFrame,
) -> pd.DataFrame:

    print_section("MATCHING PREDICTIONS WITH SENSOR DATA")

    sensor_data = dataset[
        [
            MACHINE_COLUMN,
            TIMESTAMP_COLUMN,
            TARGET_COLUMN,
            *SENSOR_COLUMNS,
        ]
    ].copy()

    sensor_data = sensor_data.drop_duplicates(
        subset=[MACHINE_COLUMN, TIMESTAMP_COLUMN],
        keep="last",
    )

    merged = evaluation.merge(
        sensor_data,
        on=[MACHINE_COLUMN, TIMESTAMP_COLUMN],
        how="left",
        validate="one_to_one",
    )

    unmatched = merged[SENSOR_COLUMNS].isna().all(axis=1).sum()

    print(f"Evaluation records: {len(merged):,}")
    print(f"Rows without matched sensor readings: {int(unmatched):,}")

    matched = merged[TARGET_COLUMN].notna()

    disagreements = (
        merged.loc[matched, "actual_failure"].to_numpy()
        != merged.loc[matched, TARGET_COLUMN].to_numpy()
    ).sum()

    print(f"Label disagreements: {int(disagreements)}")

    if unmatched:
        print(
            "WARNING: Some prediction records could not be matched "
            "to the original sensor dataset."
        )

    if disagreements:
        raise ValueError(
            "Evaluation labels do not match the original dataset. "
            "Check whether the evaluation CSV was generated from "
            "this exact dataset."
        )

    return merged


# ============================================================
# 6. METRICS
# ============================================================

def calculate_metrics(
    actual: pd.Series,
    predicted: pd.Series,
) -> dict:

    actual = actual.astype(int)
    predicted = predicted.astype(int)

    tp = int(((actual == 1) & (predicted == 1)).sum())
    tn = int(((actual == 0) & (predicted == 0)).sum())
    fp = int(((actual == 0) & (predicted == 1)).sum())
    fn = int(((actual == 1) & (predicted == 0)).sum())

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


# ============================================================
# 7. IDENTIFY FALSE NEGATIVES AND FALSE POSITIVES
# ============================================================

def identify_errors(
    merged: pd.DataFrame,
    threshold: float,
):

    print_section("IDENTIFYING MODEL ERRORS")

    merged = merged.copy()

    merged["prediction_from_threshold"] = (
        merged["failure_probability"] >= threshold
    ).astype(int)

    inconsistent = (
        merged["prediction_from_threshold"]
        != merged["predicted_failure"]
    ).sum()

    print(
        "Predictions inconsistent with saved threshold: "
        f"{int(inconsistent)}"
    )

    if inconsistent:
        raise ValueError(
            "Some stored predictions do not match the saved threshold. "
            "Check the evaluation CSV and threshold artifact."
        )

    merged["error_type"] = "correct"

    fn_mask = (
        (merged["actual_failure"] == 1)
        & (merged["predicted_failure"] == 0)
    )

    fp_mask = (
        (merged["actual_failure"] == 0)
        & (merged["predicted_failure"] == 1)
    )

    merged.loc[fn_mask, "error_type"] = "false_negative"
    merged.loc[fp_mask, "error_type"] = "false_positive"

    false_negatives = merged.loc[fn_mask].copy()
    false_positives = merged.loc[fp_mask].copy()

    false_negatives["threshold_margin"] = (
        threshold - false_negatives["failure_probability"]
    )

    false_positives["threshold_margin"] = (
        false_positives["failure_probability"] - threshold
    )

    print(f"False negatives: {len(false_negatives)}")
    print(f"False positives: {len(false_positives)}")

    return merged, false_negatives, false_positives


# ============================================================
# 8. GROUP FALSE-NEGATIVE WINDOWS
# ============================================================

def add_false_negative_clusters(
    false_negatives: pd.DataFrame,
) -> pd.DataFrame:

    result = false_negatives.copy()

    if result.empty:
        result["error_cluster_id"] = pd.Series(dtype="object")
        return result

    result = result.sort_values(
        [MACHINE_COLUMN, TIMESTAMP_COLUMN]
    ).copy()

    result["time_gap_hours"] = (
        result.groupby(MACHINE_COLUMN)[TIMESTAMP_COLUMN]
        .diff()
        .dt.total_seconds()
        / 3600
    )

    new_cluster = (
        result["time_gap_hours"].isna()
        | (result["time_gap_hours"] > ERROR_CLUSTER_GAP_HOURS)
    )

    result["cluster_number"] = (
        new_cluster.groupby(result[MACHINE_COLUMN])
        .cumsum()
        .astype(int)
    )

    result["error_cluster_id"] = (
        result[MACHINE_COLUMN]
        + "_FN_"
        + result["cluster_number"].astype(str).str.zfill(3)
    )

    return result.drop(columns=["cluster_number"])


# ============================================================
# 9. ERROR SUMMARY BY MACHINE
# ============================================================

def create_machine_summary(
    merged: pd.DataFrame,
) -> pd.DataFrame:

    rows = []

    for machine_id, group in merged.groupby(MACHINE_COLUMN):

        metrics = calculate_metrics(
            group["actual_failure"],
            group["predicted_failure"],
        )

        rows.append({
            "machine_id": machine_id,
            "total_records": len(group),
            "actual_positive": int(group["actual_failure"].sum()),
            "predicted_positive": int(group["predicted_failure"].sum()),
            **metrics,
        })

    return pd.DataFrame(rows)


# ============================================================
# 10. SENSOR CONDITIONS
# ============================================================

def create_sensor_error_summary(
    false_negatives: pd.DataFrame,
    false_positives: pd.DataFrame,
) -> pd.DataFrame:

    rows = []

    error_groups = {
        "false_negative": false_negatives,
        "false_positive": false_positives,
    }

    for error_type, group in error_groups.items():

        for sensor in SENSOR_COLUMNS:

            values = to_numeric(group[sensor]).dropna()

            rows.append({
                "error_type": error_type,
                "sensor": sensor,
                "count": len(values),
                "mean": values.mean() if not values.empty else np.nan,
                "median": values.median() if not values.empty else np.nan,
                "std": values.std() if len(values) > 1 else np.nan,
                "min": values.min() if not values.empty else np.nan,
                "max": values.max() if not values.empty else np.nan,
            })

    return pd.DataFrame(rows)


# ============================================================
# 11. FEATURE MISSINGNESS
# ============================================================

def create_raw_sensor_missingness(
    dataset: pd.DataFrame,
) -> pd.DataFrame:

    rows = []

    for sensor in SENSOR_COLUMNS:

        missing_count = int(dataset[sensor].isna().sum())

        rows.append({
            "feature": sensor,
            "feature_type": "raw_sensor",
            "missing_count": missing_count,
            "total_records": len(dataset),
            "missing_percentage": (
                missing_count / len(dataset) * 100
                if len(dataset)
                else 0.0
            ),
        })

    return pd.DataFrame(rows)


def load_feature_engineering_class():

    candidates = [
        "app.prediction.feature_engineering",
        "app.services.feature_engineering",
        "app.utils.feature_engineering",
        "app.feature_engineering",
    ]

    for module_name in candidates:

        try:
            module = importlib.import_module(module_name)

            feature_class = getattr(
                module,
                "FeatureEngineering",
                None,
            )

            if feature_class is not None:
                print(f"Feature engineering module: {module_name}")
                return feature_class

        except (ImportError, ModuleNotFoundError):
            continue

    return None


def create_engineered_feature_missingness(
    dataset: pd.DataFrame,
    feature_columns: list[str],
) -> pd.DataFrame:

    print_section("ENGINEERED FEATURE MISSINGNESS")

    feature_class = load_feature_engineering_class()

    if feature_class is None:
        print(
            "FeatureEngineering class was not found. "
            "Only raw sensor missingness will be reported."
        )
        return pd.DataFrame()

    try:
        feature_engineer = feature_class()

        frames = []

        for machine_id, machine_df in dataset.groupby(MACHINE_COLUMN):

            machine_df = machine_df.sort_values(
                TIMESTAMP_COLUMN
            ).copy()

            engineered = (
                feature_engineer.create_time_series_features(
                    machine_df
                )
            )

            if not isinstance(engineered, pd.DataFrame):
                raise TypeError(
                    "Feature engineering must return a DataFrame."
                )

            frames.append(engineered)

        all_features = pd.concat(
            frames,
            ignore_index=True,
        )

        available = [
            column for column in feature_columns
            if column in all_features.columns
        ]

        missing = [
            column for column in feature_columns
            if column not in all_features.columns
        ]

        print(f"Generated rows: {len(all_features):,}")
        print(f"Expected saved features: {len(feature_columns)}")
        print(f"Generated saved features: {len(available)}")

        if missing:
            print(
                "WARNING: Saved features not generated: "
                f"{missing}"
            )

        rows = []

        for feature in available:

            missing_count = int(
                all_features[feature].isna().sum()
            )

            rows.append({
                "feature": feature,
                "feature_type": (
                    "raw_sensor"
                    if feature in SENSOR_COLUMNS
                    else "engineered"
                ),
                "missing_count": missing_count,
                "total_records": len(all_features),
                "missing_percentage": (
                    missing_count / len(all_features) * 100
                    if len(all_features)
                    else 0.0
                ),
            })

        return pd.DataFrame(rows)

    except Exception as exc:

        print(
            "Engineered-feature missingness calculation failed: "
            f"{type(exc).__name__}: {exc}"
        )

        return pd.DataFrame()


# ============================================================
# 12. TEXT REPORT
# ============================================================

def create_text_report(
    merged: pd.DataFrame,
    false_negatives: pd.DataFrame,
    false_positives: pd.DataFrame,
    machine_summary: pd.DataFrame,
    threshold: float,
    feature_missingness: pd.DataFrame,
) -> str:

    metrics = calculate_metrics(
        merged["actual_failure"],
        merged["predicted_failure"],
    )

    lines = []

    lines.extend([
        "=" * 75,
        "INDUSTRIAL AI - FAILURE MODEL ERROR ANALYSIS",
        "=" * 75,
        "",
        "MODEL CONFIGURATION",
        "-" * 75,
        f"Threshold: {threshold:.10f}",
        f"Evaluation records: {len(merged):,}",
        "",
        "OVERALL TEST METRICS",
        "-" * 75,
    ])

    for key, value in metrics.items():

        if isinstance(value, float):
            lines.append(f"{key}: {value:.6f}")
        else:
            lines.append(f"{key}: {value:,}")

    lines.extend([
        "",
        "FALSE NEGATIVE ANALYSIS",
        "-" * 75,
        f"False-negative windows: {len(false_negatives)}",
    ])

    if not false_negatives.empty:

        lines.append(
            "Mean probability: "
            f"{false_negatives['failure_probability'].mean():.6f}"
        )

        lines.append(
            "Mean threshold margin: "
            f"{false_negatives['threshold_margin'].mean():.6f}"
        )

        lines.append(
            "Minimum probability: "
            f"{false_negatives['failure_probability'].min():.6f}"
        )

        lines.append(
            "Maximum probability: "
            f"{false_negatives['failure_probability'].max():.6f}"
        )

        lines.append(
            "False-negative time clusters: "
            f"{false_negatives['error_cluster_id'].nunique()}"
        )

        lines.append("")
        lines.append("False negatives by machine:")

        for machine_id, count in (
            false_negatives.groupby(MACHINE_COLUMN).size().items()
        ):
            lines.append(f"  {machine_id}: {count}")

    lines.extend([
        "",
        "FALSE POSITIVE ANALYSIS",
        "-" * 75,
        f"False-positive windows: {len(false_positives)}",
    ])

    if not false_positives.empty:

        lines.append(
            "Mean probability: "
            f"{false_positives['failure_probability'].mean():.6f}"
        )

        lines.append(
            "Mean threshold margin: "
            f"{false_positives['threshold_margin'].mean():.6f}"
        )

        lines.append("")
        lines.append("False positives by machine:")

        for machine_id, count in (
            false_positives.groupby(MACHINE_COLUMN).size().items()
        ):
            lines.append(f"  {machine_id}: {count}")

    lines.extend([
        "",
        "PER-MACHINE METRICS",
        "-" * 75,
        machine_summary.to_string(index=False),
        "",
        "FEATURE MISSINGNESS - TOP 20",
        "-" * 75,
    ])

    if not feature_missingness.empty:

        top_missing = feature_missingness.sort_values(
            "missing_percentage",
            ascending=False,
        ).head(20)

        lines.append(top_missing.to_string(index=False))

    else:
        lines.append("Feature missingness report unavailable.")

    lines.extend([
        "",
        "INTERPRETATION NOTES",
        "-" * 75,
        "1. A false-negative row is a missed positive prediction window.",
        "2. Consecutive positive windows may overlap because the target "
        "uses a 24-hour prediction horizon.",
        "3. Error clusters are not confirmed physical failure events.",
        "4. The threshold was loaded from the existing training artifact.",
        "5. The test threshold was not changed or tuned.",
        "6. Results are based on the supplied synthetic dataset and do "
        "not establish real-world industrial generalisation.",
    ])

    return "\n".join(lines)


# ============================================================
# 13. MAIN EXECUTION
# ============================================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    dataset, evaluation, threshold, feature_columns = load_data()

    merged = merge_predictions(
        dataset,
        evaluation,
    )

    merged, false_negatives, false_positives = identify_errors(
        merged,
        threshold,
    )

    false_negatives = add_false_negative_clusters(
        false_negatives
    )

    machine_summary = create_machine_summary(merged)

    sensor_summary = create_sensor_error_summary(
        false_negatives,
        false_positives,
    )

    raw_missingness = create_raw_sensor_missingness(dataset)

    engineered_missingness = (
        create_engineered_feature_missingness(
            dataset,
            feature_columns,
        )
    )

    if not engineered_missingness.empty:

        feature_missingness = engineered_missingness

    else:

        feature_missingness = raw_missingness

    # --------------------------------------------------------
    # Save CSV reports
    # --------------------------------------------------------

    false_negatives.to_csv(
        OUTPUT_DIR / "failure_model_false_negatives.csv",
        index=False,
    )

    false_positives.to_csv(
        OUTPUT_DIR / "failure_model_false_positives.csv",
        index=False,
    )

    machine_summary.to_csv(
        OUTPUT_DIR / "failure_model_errors_by_machine.csv",
        index=False,
    )

    sensor_summary.to_csv(
        OUTPUT_DIR / "failure_model_sensor_error_summary.csv",
        index=False,
    )

    feature_missingness.to_csv(
        OUTPUT_DIR / "failure_model_feature_missingness.csv",
        index=False,
    )

    # --------------------------------------------------------
    # Save text report
    # --------------------------------------------------------

    report = create_text_report(
        merged=merged,
        false_negatives=false_negatives,
        false_positives=false_positives,
        machine_summary=machine_summary,
        threshold=threshold,
        feature_missingness=feature_missingness,
    )

    report_path = (
        OUTPUT_DIR / "failure_model_error_analysis.txt"
    )

    report_path.write_text(
        report,
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # Console summary
    # --------------------------------------------------------

    print_section("ERROR ANALYSIS SUMMARY")

    print(f"False negatives: {len(false_negatives)}")
    print(f"False positives: {len(false_positives)}")

    if not false_negatives.empty:
        print(
            "False-negative clusters: "
            f"{false_negatives['error_cluster_id'].nunique()}"
        )

    print("\nMachine summary:")
    print(machine_summary.to_string(index=False))

    print("\nGenerated files:")

    for filename in [
        "failure_model_false_negatives.csv",
        "failure_model_false_positives.csv",
        "failure_model_errors_by_machine.csv",
        "failure_model_sensor_error_summary.csv",
        "failure_model_feature_missingness.csv",
        "failure_model_error_analysis.txt",
    ]:
        print(f"  {OUTPUT_DIR / filename}")

    print_section("ERROR ANALYSIS COMPLETED")


if __name__ == "__main__":

    # Make AIService root available for Python imports.
    sys.path.insert(0, str(PROJECT_ROOT))

    main()
