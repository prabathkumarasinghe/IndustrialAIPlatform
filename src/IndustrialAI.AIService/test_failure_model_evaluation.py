
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)


# ============================================================
# PROJECT PATHS
# ============================================================

# This test file is located in the AIService root directory.
AISERVICE_ROOT = Path(__file__).resolve().parent

# The training script uses:
# Path(__file__).resolve().parents[2]
# which resolves to the AIService root.
#
# Try the expected location first, then alternative locations.

DATASET_RELATIVE_PATH = Path(
    "data",
    "telemetry",
    "m101_sensor_telemetry.csv",
)

DATASET_CANDIDATES = [
    AISERVICE_ROOT / DATASET_RELATIVE_PATH,
    AISERVICE_ROOT.parent / DATASET_RELATIVE_PATH,
    AISERVICE_ROOT.parent.parent / DATASET_RELATIVE_PATH,
]

DATASET_PATH = next(
    (
        path
        for path in DATASET_CANDIDATES
        if path.is_file()
    ),
    None,
)

MODEL_DIR = AISERVICE_ROOT / "trained_models"

MODEL_PATH = MODEL_DIR / "failure_model.pkl"

FEATURE_COLUMNS_PATH = (
    MODEL_DIR / "failure_feature_columns.pkl"
)

THRESHOLD_PATH = (
    MODEL_DIR / "failure_threshold.pkl"
)


# ============================================================
# CONFIGURATION
# ============================================================

TARGET_COLUMN = "failure_within_24h"

TEST_START = pd.Timestamp("2026-06-18 00:00:00")


# ============================================================
# PATH VERIFICATION
# ============================================================

def verify_paths():

    print("\nPATH VERIFICATION")
    print("=" * 65)

    print("AIService root:", AISERVICE_ROOT)

    print("\nDataset candidates:")

    for path in DATASET_CANDIDATES:
        print(f"{path} | Exists: {path.is_file()}")

    if DATASET_PATH is None:
        raise FileNotFoundError(
            "\nDataset was not found.\n"
            "Expected location:\n"
            f"{AISERVICE_ROOT / DATASET_RELATIVE_PATH}\n\n"
            "Place m101_sensor_telemetry.csv in:\n"
            f"{AISERVICE_ROOT / 'data' / 'telemetry'}"
        )

    print("\nSelected dataset:", DATASET_PATH)

    print("Model directory:", MODEL_DIR)
    print("Model directory exists:", MODEL_DIR.is_dir())

    print("Model exists:", MODEL_PATH.is_file())
    print(
        "Feature columns exist:",
        FEATURE_COLUMNS_PATH.is_file(),
    )
    print("Threshold exists:", THRESHOLD_PATH.is_file())


# ============================================================
# LOAD MODEL ARTIFACTS
# ============================================================

def load_artifacts():

    required_files = [
        MODEL_PATH,
        FEATURE_COLUMNS_PATH,
        THRESHOLD_PATH,
    ]

    for path in required_files:

        if not path.is_file():
            raise FileNotFoundError(
                f"Required model artifact not found: {path}"
            )

    print("\nLoading trained model artifacts...")

    model = joblib.load(MODEL_PATH)

    feature_columns = joblib.load(
        FEATURE_COLUMNS_PATH
    )

    threshold = float(
        joblib.load(THRESHOLD_PATH)
    )

    if not 0.0 <= threshold <= 1.0:
        raise ValueError(
            f"Invalid classification threshold: {threshold}"
        )

    if not hasattr(model, "predict_proba"):
        raise TypeError(
            "Failure model does not support predict_proba()."
        )

    if not hasattr(model, "classes_"):
        raise ValueError(
            "Failure model does not expose classes_."
        )

    if 1 not in list(model.classes_):
        raise ValueError(
            f"Failure class 1 not found: {model.classes_}"
        )

    print("Model loaded successfully.")
    print("Feature count:", len(feature_columns))
    print("Model classes:", model.classes_)
    print("Classification threshold:", threshold)

    return model, feature_columns, threshold


# ============================================================
# LOAD COMPLETE DATASET
# ============================================================

def load_dataset():

    print("\nLoading telemetry dataset...")

    df = pd.read_csv(DATASET_PATH)

    required_columns = [
        "machine_id",
        "timestamp",
        TARGET_COLUMN,
        *SENSOR_COLUMNS,
    ]

    missing = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing dataset columns: {missing}"
        )

    df["machine_id"] = (
        df["machine_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
    )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce",
    )

    df = df.dropna(
        subset=[
            "machine_id",
            "timestamp",
            TARGET_COLUMN,
        ]
    ).copy()

    df[TARGET_COLUMN] = (
        df[TARGET_COLUMN].astype(int)
    )

    if not set(df[TARGET_COLUMN].unique()).issubset({0, 1}):
        raise ValueError(
            "Target must contain only binary labels 0 and 1."
        )

    df = df.sort_values(
        ["machine_id", "timestamp"]
    ).reset_index(drop=True)

    print("Total records:", len(df))

    print("\nMachine distribution:")

    print(
        df["machine_id"].value_counts()
    )

    print("\nTarget distribution:")

    print(
        df[TARGET_COLUMN].value_counts()
    )

    return df


# ============================================================
# GENERATE HISTORICAL FEATURES
# ============================================================

def generate_features(df, feature_columns):

    print("\nGenerating time-series features...")

    # IMPORTANT:
    # Generate features over the complete chronological dataset.
    # This preserves the rolling historical context at test start.

    featured_df = (
        FeatureEngineering.create_time_series_features(
            df
        )
    )

    missing_features = [
        column
        for column in feature_columns
        if column not in featured_df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing trained model features: {missing_features}"
        )

    # Use exactly the same feature names and order as training.
    X = (
        featured_df[feature_columns]
        .replace([np.inf, -np.inf], np.nan)
        .copy()
    )

    y = featured_df[TARGET_COLUMN].astype(int)

    print("Feature matrix shape:", X.shape)
    print("Feature count:", len(feature_columns))

    print(
        "Missing feature values:",
        int(X.isna().sum().sum()),
    )

    return featured_df, X, y


# ============================================================
# SELECT TEST DATA
# ============================================================

def select_test_data(featured_df, X, y):

    test_mask = (
        featured_df["timestamp"] >= TEST_START
    )

    X_test = X.loc[test_mask].copy()

    y_test = y.loc[test_mask].copy()

    test_metadata = featured_df.loc[
        test_mask,
        ["machine_id", "timestamp"],
    ].copy()

    if X_test.empty:
        raise ValueError(
            "No test records found. Check TEST_START."
        )

    if y_test.nunique() != 2:
        raise ValueError(
            "Test data must contain both target classes."
        )

    print("\nTEST DATASET")
    print("=" * 65)

    print("Test records:", len(X_test))

    print(
        "Actual positive samples:",
        int(y_test.sum()),
    )

    print(
        "Positive rate:",
        f"{y_test.mean():.4%}",
    )

    print(
        "Test start:",
        test_metadata["timestamp"].min(),
    )

    print(
        "Test end:",
        test_metadata["timestamp"].max(),
    )

    print("\nTarget distribution by machine:")

    machine_distribution = (
        test_metadata.assign(
            actual_failure=y_test.to_numpy()
        )
        .groupby("machine_id")["actual_failure"]
        .agg(["count", "sum", "mean"])
    )

    print(machine_distribution)

    return X_test, y_test, test_metadata


# ============================================================
# EVALUATE FAILURE MODEL
# ============================================================

def evaluate_model(
    model,
    X_test,
    y_test,
    threshold,
):

    print("\nFAILURE MODEL EVALUATION")
    print("=" * 65)

    probabilities_matrix = model.predict_proba(
        X_test
    )

    classes = list(model.classes_)

    positive_index = classes.index(1)

    probabilities = probabilities_matrix[
        :, positive_index
    ]

    if not np.isfinite(probabilities).all():
        raise ValueError(
            "Invalid probabilities returned by the model."
        )

    predictions = (
        probabilities >= threshold
    ).astype(int)

    print("\nPROBABILITY SUMMARY")

    print(
        "Minimum probability:",
        round(float(probabilities.min()), 6),
    )

    print(
        "Maximum probability:",
        round(float(probabilities.max()), 6),
    )

    print(
        "Mean probability:",
        round(float(probabilities.mean()), 6),
    )

    print(
        "Predicted positive samples:",
        int(predictions.sum()),
    )

    print(
        "Actual positive samples:",
        int(y_test.sum()),
    )

    print("\nFINAL TEST METRICS")

    print(
        "PR-AUC:",
        round(
            average_precision_score(
                y_test,
                probabilities,
            ),
            4,
        ),
    )

    print(
        "Precision:",
        round(
            precision_score(
                y_test,
                predictions,
                zero_division=0,
            ),
            4,
        ),
    )

    print(
        "Recall:",
        round(
            recall_score(
                y_test,
                predictions,
                zero_division=0,
            ),
            4,
        ),
    )

    print(
        "F1-score:",
        round(
            f1_score(
                y_test,
                predictions,
                zero_division=0,
            ),
            4,
        ),
    )

    print("\nCLASSIFICATION REPORT")

    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=[
                "No failure within 24h",
                "Failure within 24h",
            ],
            zero_division=0,
        )
    )

    print("CONFUSION MATRIX")

    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=[0, 1],
        )
    )

    return probabilities, predictions


# ============================================================
# HISTORICAL FAILURE EVENT ANALYSIS
# ============================================================

def inspect_positive_samples(
    test_metadata,
    y_test,
    probabilities,
    predictions,
):

    print("\nHISTORICAL FAILURE EVENT ANALYSIS")
    print("=" * 65)

    results = test_metadata.copy()

    results["actual_failure"] = (
        y_test.to_numpy()
    )

    results["failure_probability"] = probabilities

    results["predicted_failure"] = predictions

    positive_results = results[
        results["actual_failure"] == 1
    ].copy()

    print(
        "Actual failure windows:",
        len(positive_results),
    )

    correctly_detected = (
        positive_results["predicted_failure"] == 1
    ).sum()

    missed = (
        positive_results["predicted_failure"] == 0
    ).sum()

    print(
        "Correctly detected:",
        int(correctly_detected),
    )

    print(
        "Missed failure windows:",
        int(missed),
    )

    print("\nProbability summary for actual failures:")

    if not positive_results.empty:

        print(
            positive_results[
                "failure_probability"
            ].describe()
        )

    print("\nFirst 15 historical positive samples:")

    print(
        positive_results.head(15).to_string(
            index=False
        )
    )

    print("\nLatest prediction for each machine:")

    latest_results = (
        results.sort_values("timestamp")
        .groupby("machine_id")
        .tail(1)
    )

    print(
        latest_results.to_string(
            index=False
        )
    )

    # Save detailed test predictions for further analysis.
    output_dir = AISERVICE_ROOT / "evaluation_results"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        output_dir
        / "failure_model_test_predictions.csv"
    )

    results.to_csv(
        output_path,
        index=False,
    )

    print("\nDetailed predictions saved to:")
    print(output_path)


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("INDUSTRIAL AI - HISTORICAL FAILURE MODEL EVALUATION")
    print("=" * 70)

    # 1. Verify file locations.
    verify_paths()

    # 2. Load existing trained model.
    model, feature_columns, threshold = (
        load_artifacts()
    )

    # 3. Load complete telemetry dataset.
    df = load_dataset()

    # 4. Generate historical features.
    featured_df, X, y = generate_features(
        df,
        feature_columns,
    )

    # 5. Select the original chronological test period.
    X_test, y_test, test_metadata = (
        select_test_data(
            featured_df,
            X,
            y,
        )
    )

    # 6. Evaluate existing trained model.
    probabilities, predictions = evaluate_model(
        model,
        X_test,
        y_test,
        threshold,
    )

    # 7. Inspect historical failure events.
    inspect_positive_samples(
        test_metadata,
        y_test,
        probabilities,
        predictions,
    )

    print("\n" + "=" * 70)
    print("HISTORICAL FAILURE MODEL EVALUATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
