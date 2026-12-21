
from pathlib import Path
import sys
import pickle

import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

def find_project_root() -> Path:
    current = Path(__file__).resolve()

    for parent in current.parents:
        if (
            (parent / "data" / "telemetry").exists()
            and (parent / "app").exists()
        ):
            return parent

    raise FileNotFoundError(
        "Could not locate IndustrialAI.AIService project root."
    )


PROJECT_ROOT = find_project_root()

sys.path.insert(0, str(PROJECT_ROOT))

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

PREDICTIONS_PATH = (
    PROJECT_ROOT
    / "evaluation_results"
    / "failure_model_test_predictions.csv"
)

MODEL_DIR = PROJECT_ROOT / "trained_models"

FEATURE_COLUMNS_PATH = (
    MODEL_DIR / "failure_feature_columns.pkl"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "evaluation_results"
    / "m103_investigation"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. IMPORT EXISTING FEATURE ENGINEERING
# ============================================================

from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)


# ============================================================
# 3. LOAD DATA
# ============================================================

def load_data():

    print("\n" + "=" * 65)
    print("M-103 FAILURE PATTERN INVESTIGATION")
    print("=" * 65)

    for path in [
        DATASET_PATH,
        PREDICTIONS_PATH,
        FEATURE_COLUMNS_PATH,
    ]:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    telemetry = pd.read_csv(DATASET_PATH)

    predictions = pd.read_csv(
        PREDICTIONS_PATH
    )

    with open(
        FEATURE_COLUMNS_PATH,
        "rb"
    ) as file:
        feature_columns = pickle.load(file)

    telemetry["timestamp"] = pd.to_datetime(
        telemetry["timestamp"],
        errors="coerce"
    )

    predictions["timestamp"] = pd.to_datetime(
        predictions["timestamp"],
        errors="coerce"
    )

    if telemetry["timestamp"].isna().any():
        raise ValueError(
            "Invalid timestamps in telemetry dataset."
        )

    if predictions["timestamp"].isna().any():
        raise ValueError(
            "Invalid timestamps in prediction results."
        )

    print(f"\nProject root: {PROJECT_ROOT}")
    print(f"Telemetry records: {len(telemetry):,}")
    print(f"Prediction records: {len(predictions):,}")
    print(f"Saved model features: {len(feature_columns)}")

    return telemetry, predictions, feature_columns


# ============================================================
# 4. GENERATE THE SAME 66 FEATURES
# ============================================================

def generate_features(
    telemetry,
    feature_columns
):

    print("\nGenerating historical features...")

    engineered = (
        FeatureEngineering.create_time_series_features(
            telemetry
        )
    )

    missing_features = [
        column
        for column in feature_columns
        if column not in engineered.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing model features: {missing_features}"
        )

    print(
        f"Generated feature matrix: "
        f"{len(engineered):,} rows x "
        f"{len(feature_columns)} features"
    )

    return engineered


# ============================================================
# 5. MATCH PREDICTIONS WITH TELEMETRY FEATURES
# ============================================================

def prepare_analysis_data(
    engineered,
    predictions,
    feature_columns
):

    keys = [
        "machine_id",
        "timestamp",
    ]

    required_prediction_columns = [
        "machine_id",
        "timestamp",
        "actual_failure",
        "failure_probability",
        "predicted_failure",
    ]

    missing = [
        column
        for column in required_prediction_columns
        if column not in predictions.columns
    ]

    if missing:
        raise ValueError(
            f"Missing prediction columns: {missing}"
        )

    selected_features = engineered[
        keys + feature_columns
    ].copy()

    merged = predictions.merge(
        selected_features,
        on=keys,
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    unmatched = (
        merged["_merge"] != "both"
    ).sum()

    print(
        f"\nUnmatched prediction rows: {unmatched}"
    )

    if unmatched > 0:
        raise ValueError(
            "Some prediction rows could not be "
            "matched with telemetry features."
        )

    merged = merged.drop(
        columns=["_merge"]
    )

    merged["actual_failure"] = pd.to_numeric(
        merged["actual_failure"],
        errors="coerce"
    )

    merged["predicted_failure"] = pd.to_numeric(
        merged["predicted_failure"],
        errors="coerce"
    )

    merged["failure_probability"] = pd.to_numeric(
        merged["failure_probability"],
        errors="coerce"
    )

    # Focus on M-103 positive failure windows.
    m103 = merged[
        (merged["machine_id"] == "M-103")
        & (merged["actual_failure"] == 1)
    ].copy()

    m103["prediction_group"] = np.where(
        m103["predicted_failure"] == 1,
        "TRUE_POSITIVE",
        "FALSE_NEGATIVE"
    )

    print("\nM-103 positive test windows:")
    print(len(m103))

    print("\nPrediction group counts:")
    print(
        m103["prediction_group"].value_counts()
    )

    return m103


# ============================================================
# 6. PROBABILITY ANALYSIS
# ============================================================

def analyze_probabilities(m103):

    print("\n" + "=" * 65)
    print("PROBABILITY ANALYSIS")
    print("=" * 65)

    summary = (
        m103.groupby("prediction_group")[
            "failure_probability"
        ]
        .agg([
            "count",
            "mean",
            "median",
            "std",
            "min",
            "max",
        ])
    )

    print(summary)

    summary.to_csv(
        OUTPUT_DIR
        / "m103_probability_comparison.csv"
    )

    false_negatives = m103[
        m103["prediction_group"] == "FALSE_NEGATIVE"
    ]

    print("\nFalse-negative probability bands:")

    bins = [
        0.0,
        0.1,
        0.2,
        0.3,
        0.4,
        0.5,
        0.509443,
        1.0,
    ]

    labels = [
        "0.00-0.10",
        "0.10-0.20",
        "0.20-0.30",
        "0.30-0.40",
        "0.40-0.50",
        "0.50-threshold",
        "Above threshold",
    ]

    bands = pd.cut(
        false_negatives["failure_probability"],
        bins=bins,
        labels=labels,
        include_lowest=True,
    )

    print(bands.value_counts().sort_index())

    bands.value_counts().sort_index().to_csv(
        OUTPUT_DIR
        / "m103_false_negative_probability_bands.csv"
    )


# ============================================================
# 7. SENSOR AND ENGINEERED FEATURE COMPARISON
# ============================================================

def compare_features(
    m103,
    feature_columns
):

    print("\n" + "=" * 65)
    print("FEATURE COMPARISON")
    print("=" * 65)

    features = list(dict.fromkeys(
        SENSOR_COLUMNS + feature_columns
    ))

    tp = m103[
        m103["prediction_group"] == "TRUE_POSITIVE"
    ]

    fn = m103[
        m103["prediction_group"] == "FALSE_NEGATIVE"
    ]

    if len(tp) == 0 or len(fn) == 0:
        raise ValueError(
            "Both true-positive and false-negative "
            "groups are required."
        )

    rows = []

    for feature in features:

        tp_values = pd.to_numeric(
            tp[feature],
            errors="coerce"
        )

        fn_values = pd.to_numeric(
            fn[feature],
            errors="coerce"
        )

        tp_valid = tp_values.dropna()
        fn_valid = fn_values.dropna()

        tp_mean = (
            tp_valid.mean()
            if len(tp_valid) else np.nan
        )

        fn_mean = (
            fn_valid.mean()
            if len(fn_valid) else np.nan
        )

        tp_std = (
            tp_valid.std()
            if len(tp_valid) > 1 else np.nan
        )

        fn_std = (
            fn_valid.std()
            if len(fn_valid) > 1 else np.nan
        )

        pooled_std = np.sqrt(
            (
                tp_std ** 2
                + fn_std ** 2
            ) / 2
        ) if pd.notna(tp_std) and pd.notna(fn_std) else np.nan

        standardized_difference = (
            (fn_mean - tp_mean) / pooled_std
            if pd.notna(pooled_std)
            and pooled_std > 0
            else np.nan
        )

        rows.append({
            "feature": feature,
            "feature_type": (
                "raw_sensor"
                if feature in SENSOR_COLUMNS
                else "engineered"
            ),
            "tp_mean": tp_mean,
            "fn_mean": fn_mean,
            "mean_difference_fn_minus_tp": (
                fn_mean - tp_mean
            ),
            "tp_median": tp_valid.median(),
            "fn_median": fn_valid.median(),
            "tp_missing_percentage": (
                tp_values.isna().mean() * 100
            ),
            "fn_missing_percentage": (
                fn_values.isna().mean() * 100
            ),
            "tp_valid_count": len(tp_valid),
            "fn_valid_count": len(fn_valid),
            "standardized_mean_difference": (
                standardized_difference
            ),
        })

    comparison = pd.DataFrame(rows)

    comparison["absolute_standardized_difference"] = (
        comparison["standardized_mean_difference"].abs()
    )

    comparison = comparison.sort_values(
        "absolute_standardized_difference",
        ascending=False,
        na_position="last"
    )

    comparison.to_csv(
        OUTPUT_DIR
        / "m103_feature_comparison.csv",
        index=False
    )

    print("\nTop 15 features with the largest")
    print("standardized mean differences:")

    print(
        comparison[
            [
                "feature",
                "tp_mean",
                "fn_mean",
                "standardized_mean_difference",
                "tp_missing_percentage",
                "fn_missing_percentage",
            ]
        ].head(15).to_string(index=False)
    )

    return comparison


# ============================================================
# 8. MISSINGNESS ANALYSIS
# ============================================================

def analyze_missingness(
    m103,
    feature_columns
):

    print("\n" + "=" * 65)
    print("MISSING FEATURE ANALYSIS")
    print("=" * 65)

    features = list(dict.fromkeys(
        SENSOR_COLUMNS + feature_columns
    ))

    tp = m103[
        m103["prediction_group"] == "TRUE_POSITIVE"
    ]

    fn = m103[
        m103["prediction_group"] == "FALSE_NEGATIVE"
    ]

    rows = []

    for feature in features:

        rows.append({
            "feature": feature,
            "tp_missing_count": tp[feature].isna().sum(),
            "fn_missing_count": fn[feature].isna().sum(),
            "tp_missing_percentage": (
                tp[feature].isna().mean() * 100
            ),
            "fn_missing_percentage": (
                fn[feature].isna().mean() * 100
            ),
        })

    result = pd.DataFrame(rows)

    result["missing_percentage_difference"] = (
        result["fn_missing_percentage"]
        - result["tp_missing_percentage"]
    )

    result = result.sort_values(
        "missing_percentage_difference",
        ascending=False
    )

    result.to_csv(
        OUTPUT_DIR
        / "m103_missingness_comparison.csv",
        index=False
    )

    print(
        result.head(15).to_string(index=False)
    )


# ============================================================
# 9. EXPORT FALSE NEGATIVE DETAILS
# ============================================================

def export_false_negative_details(m103):

    false_negatives = m103[
        m103["prediction_group"] == "FALSE_NEGATIVE"
    ].copy()

    false_negatives = false_negatives.sort_values(
        "timestamp"
    )

    false_negatives.to_csv(
        OUTPUT_DIR
        / "m103_false_negative_details.csv",
        index=False
    )

    print(
        f"\nExported {len(false_negatives)} "
        "M-103 false-negative records."
    )


# ============================================================
# 10. MAIN
# ============================================================

def main():

    telemetry, predictions, feature_columns = (
        load_data()
    )

    engineered = generate_features(
        telemetry,
        feature_columns
    )

    m103 = prepare_analysis_data(
        engineered,
        predictions,
        feature_columns
    )

    analyze_probabilities(m103)

    comparison = compare_features(
        m103,
        feature_columns
    )

    analyze_missingness(
        m103,
        feature_columns
    )

    export_false_negative_details(m103)

    print("\n" + "=" * 65)
    print("INVESTIGATION COMPLETED")
    print("=" * 65)

    print(f"\nOutput directory: {OUTPUT_DIR}")

    print("\nGenerated files:")
    for path in sorted(OUTPUT_DIR.glob("*.csv")):
        print(f"  {path.name}")

    print("\nNext step:")
    print(
        "Review m103_feature_comparison.csv and "
        "m103_missingness_comparison.csv."
    )


if __name__ == "__main__":
    main()
