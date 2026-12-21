"""
IndustrialAI - Failure Prediction
Experiment D: Random Forest vs Gradient Boosting

Uses the exact Experiment C feature engineering, missingness indicators,
chronological split boundaries, validation PR-AUC model selection, and
validation-only F1 threshold tuning.

The test set is evaluated only after model selection and threshold tuning.
All artifacts are saved in a separate Experiment D directory.
"""

from pathlib import Path
import json
import shutil

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import (
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_sample_weight

from app.utils.feature_engineering import FeatureEngineering, SENSOR_COLUMNS


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT / "data" / "telemetry" / "m101_sensor_telemetry.csv"
)

EXPERIMENT_DIR = (
    PROJECT_ROOT / "trained_models" / "experiment_d_model_comparison"
)

RANDOM_FOREST_DIR = EXPERIMENT_DIR / "random_forest"
GRADIENT_BOOSTING_DIR = EXPERIMENT_DIR / "gradient_boosting"

TARGET_COLUMN = "failure_within_24h"


# --------------------------------------------------
# FEATURE DEFINITIONS - IDENTICAL TO EXPERIMENT C
# --------------------------------------------------

ENGINEERED_FEATURES = [
    f"{column}_{feature}"
    for column in SENSOR_COLUMNS
    for feature in [
        "rolling_mean_1h",
        "rolling_std_1h",
        "rolling_mean_3h",
        "change_1h",
        "trend_3h",
    ]
]

ORIGINAL_FEATURE_COLUMNS = list(SENSOR_COLUMNS) + ENGINEERED_FEATURES

MISSINGNESS_INDICATOR_COLUMNS = [
    f"{column}_is_missing"
    for column in ORIGINAL_FEATURE_COLUMNS
]

FEATURE_COLUMNS = (
    ORIGINAL_FEATURE_COLUMNS + MISSINGNESS_INDICATOR_COLUMNS
)

# Preserve the audited Experiment C chronological boundaries.
TRAIN_END = pd.Timestamp("2026-05-05 23:55:00")
VALIDATION_START = pd.Timestamp("2026-05-07 00:00:00")
VALIDATION_END = pd.Timestamp("2026-06-16 23:55:00")
TEST_START = pd.Timestamp("2026-06-18 00:00:00")


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

def load_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    print("Reading telemetry dataset...")
    df = pd.read_csv(DATASET_PATH)

    required_columns = [
        "machine_id",
        "timestamp",
        TARGET_COLUMN,
        *SENSOR_COLUMNS,
    ]

    missing = [column for column in required_columns if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["machine_id"] = (
        df["machine_id"].astype(str).str.strip().str.upper()
    )
    df[TARGET_COLUMN] = pd.to_numeric(df[TARGET_COLUMN], errors="coerce")

    df = df.dropna(
        subset=["timestamp", "machine_id", TARGET_COLUMN]
    ).copy()

    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(int)

    if not set(df[TARGET_COLUMN].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only binary labels 0 and 1.")

    df = df.sort_values(
        ["machine_id", "timestamp"]
    ).reset_index(drop=True)

    print("Total records:", len(df))
    print("\nMachine distribution:")
    print(df["machine_id"].value_counts())
    print("\nTarget distribution:")
    print(df[TARGET_COLUMN].value_counts())

    return df


# --------------------------------------------------
# MISSINGNESS INDICATORS - VECTORIZED VERSION
# --------------------------------------------------

def add_missingness_indicators(df):
    """
    Create indicators before imputation:
      0 = feature available
      1 = feature missing

    Infinite values are treated as missing. This vectorized implementation
    avoids the DataFrame fragmentation warnings from repeated column inserts.
    """
    df = df.copy()

    missing_original_features = [
        column
        for column in ORIGINAL_FEATURE_COLUMNS
        if column not in df.columns
    ]
    if missing_original_features:
        raise ValueError(
            "Original features are missing: "
            f"{missing_original_features}"
        )

    original = (
        df[ORIGINAL_FEATURE_COLUMNS]
        .replace([np.inf, -np.inf], np.nan)
    )

    indicators = original.isna().astype("int8")
    indicators.columns = MISSINGNESS_INDICATOR_COLUMNS

    # Ensure any pre-existing indicators are replaced, not duplicated.
    df = df.drop(
        columns=MISSINGNESS_INDICATOR_COLUMNS,
        errors="ignore",
    )

    return pd.concat([df, indicators], axis=1)


# --------------------------------------------------
# CHRONOLOGICAL SPLIT
# --------------------------------------------------

def chronological_split(df):
    train_df = df[df["timestamp"] <= TRAIN_END].copy()

    validation_df = df[
        (df["timestamp"] >= VALIDATION_START)
        & (df["timestamp"] <= VALIDATION_END)
    ].copy()

    test_df = df[df["timestamp"] >= TEST_START].copy()

    if train_df.empty or validation_df.empty or test_df.empty:
        raise ValueError(
            "One or more chronological splits are empty. "
            "Check dataset timestamps and split boundaries."
        )

    for name, part in [
        ("TRAIN", train_df),
        ("VALIDATION", validation_df),
        ("TEST", test_df),
    ]:
        classes = set(part[TARGET_COLUMN].unique())
        if classes != {0, 1}:
            raise ValueError(
                f"{name} does not contain both target classes: {classes}"
            )

    # Verify the intended 24-hour temporal gap.
    train_max = train_df["timestamp"].max()
    validation_min = validation_df["timestamp"].min()
    validation_max = validation_df["timestamp"].max()
    test_min = test_df["timestamp"].min()

    if validation_min - train_max < pd.Timedelta(hours=24):
        raise ValueError("Training/validation purge gap is less than 24 hours.")

    if test_min - validation_max < pd.Timedelta(hours=24):
        raise ValueError("Validation/test purge gap is less than 24 hours.")

    return train_df, validation_df, test_df


# --------------------------------------------------
# FEATURE PREPARATION
# --------------------------------------------------

def prepare_features(df):
    missing_columns = [
        column for column in FEATURE_COLUMNS if column not in df.columns
    ]
    if missing_columns:
        raise ValueError(f"Missing model input columns: {missing_columns}")

    X = (
        df[FEATURE_COLUMNS]
        .replace([np.inf, -np.inf], np.nan)
        .copy()
    )
    y = df[TARGET_COLUMN].astype(int)

    return X, y


# --------------------------------------------------
# MODEL DEFINITIONS
# --------------------------------------------------

def build_models():
    """
    Random Forest retains Experiment C settings.

    Gradient Boosting uses the same median imputation and receives balanced
    sample weights during fit. Scaling is not used for either tree model.
    """
    return {
        "Random Forest": Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=200,
                        class_weight="balanced_subsample",
                        max_features="sqrt",
                        min_samples_leaf=2,
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "Gradient Boosting": Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    GradientBoostingClassifier(
                        n_estimators=150,
                        learning_rate=0.05,
                        max_depth=3,
                        min_samples_leaf=2,
                        subsample=0.8,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


# --------------------------------------------------
# THRESHOLD TUNING
# --------------------------------------------------

def find_best_threshold(y_true, probabilities):
    precision, recall, thresholds = precision_recall_curve(
        y_true, probabilities
    )

    if len(thresholds) == 0:
        return 0.5

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    return float(thresholds[int(np.argmax(f1_scores))])


# --------------------------------------------------
# METRICS
# --------------------------------------------------

def calculate_metrics(y_true, probabilities, threshold):
    predictions = (probabilities >= threshold).astype(int)

    return {
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "precision": float(
            precision_score(y_true, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_true, predictions, zero_division=0)
        ),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "threshold": float(threshold),
        "confusion_matrix": confusion_matrix(
            y_true, predictions, labels=[0, 1]
        ).tolist(),
        "false_positives": int(
            ((y_true.to_numpy() == 0) & (predictions == 1)).sum()
        ),
        "false_negatives": int(
            ((y_true.to_numpy() == 1) & (predictions == 0)).sum()
        ),
    }


def print_evaluation(name, y_true, probabilities, threshold):
    metrics = calculate_metrics(y_true, probabilities, threshold)
    predictions = (probabilities >= threshold).astype(int)

    print(f"\n{name} EVALUATION")
    print("=" * 65)
    print(f"PR-AUC:    {metrics['pr_auc']:.4f}")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall:    {metrics['recall']:.4f}")
    print(f"F1:        {metrics['f1']:.4f}")
    print(f"Threshold: {metrics['threshold']:.4f}")
    print("Confusion matrix:")
    print(confusion_matrix(y_true, predictions, labels=[0, 1]))
    print("\nClassification report:")
    print(
        classification_report(
            y_true,
            predictions,
            labels=[0, 1],
            target_names=[
                "No failure within 24h",
                "Failure within 24h",
            ],
            zero_division=0,
        )
    )

    return metrics


# --------------------------------------------------
# SAVE ARTIFACTS
# --------------------------------------------------

def save_model_artifacts(model, feature_columns, threshold, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, output_dir / "failure_model.pkl")
    joblib.dump(
        feature_columns,
        output_dir / "failure_feature_columns.pkl",
    )
    joblib.dump(
        float(threshold),
        output_dir / "failure_threshold.pkl",
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():
    print("=" * 70)
    print("INDUSTRIAL AI - FAILURE PREDICTION")
    print("EXPERIMENT D - RANDOM FOREST VS GRADIENT BOOSTING")
    print("=" * 70)

    # 1. Load source data.
    df = load_dataset()

    # 2. Reproduce Experiment C feature engineering exactly.
    print("\nGenerating time-series features (partial windows enabled)...")
    df = FeatureEngineering.create_time_series_features(
        df,
        partial_windows=True,
    )

    missing_engineered = [
        column
        for column in ORIGINAL_FEATURE_COLUMNS
        if column not in df.columns
    ]
    if missing_engineered:
        raise ValueError(
            "Feature engineering did not produce all expected features: "
            f"{missing_engineered}"
        )

    # 3. Add missingness indicators before imputation.
    print("\nAdding missingness indicators...")
    df = add_missingness_indicators(df)

    if len(ORIGINAL_FEATURE_COLUMNS) != 66 or len(FEATURE_COLUMNS) != 132:
        raise ValueError(
            "Experiment D expects 66 original features and 132 total inputs. "
            f"Found {len(ORIGINAL_FEATURE_COLUMNS)} and {len(FEATURE_COLUMNS)}."
        )

    missing_counts = df[ORIGINAL_FEATURE_COLUMNS].isna().sum()
    print("Original features:", len(ORIGINAL_FEATURE_COLUMNS))
    print("Missingness indicators:", len(MISSINGNESS_INDICATOR_COLUMNS))
    print("Total features:", len(FEATURE_COLUMNS))
    print("Missing original feature cells:", int(missing_counts.sum()))
    print(
        "Rows with at least one missing original feature:",
        int(df[ORIGINAL_FEATURE_COLUMNS].isna().any(axis=1).sum()),
    )

    # 4. Apply the same chronological split.
    train_df, validation_df, test_df = chronological_split(df)

    print("\nDATA SPLIT")
    for name, part in [
        ("TRAIN", train_df),
        ("VALIDATION", validation_df),
        ("TEST", test_df),
    ]:
        positives = int(part[TARGET_COLUMN].sum())
        print(
            f"{name}: {len(part):,} rows | "
            f"positive: {positives:,} | "
            f"rate: {positives / len(part):.4%}"
        )

    # 5. Prepare identical feature matrices for both models.
    X_train, y_train = prepare_features(train_df)
    X_validation, y_validation = prepare_features(validation_df)
    X_test, y_test = prepare_features(test_df)

    print("\nFEATURE MATRIX SHAPES")
    print("Training:", X_train.shape)
    print("Validation:", X_validation.shape)
    print("Test:", X_test.shape)

    if list(X_train.columns) != FEATURE_COLUMNS:
        raise ValueError("Training feature order does not match FEATURE_COLUMNS.")

    # 6. Train both algorithms.
    models = build_models()
    trained_models = {}
    validation_probabilities = {}
    validation_metrics = {}

    # Balanced weights are calculated from training labels only.
    gradient_boosting_weights = compute_sample_weight(
        class_weight="balanced",
        y=y_train,
    )

    print("\nTRAINING MODELS")
    for name, model in models.items():
        print(f"\nTraining {name}...")

        if name == "Gradient Boosting":
            model.fit(
                X_train,
                y_train,
                classifier__sample_weight=gradient_boosting_weights,
            )
        else:
            model.fit(X_train, y_train)

        probabilities = model.predict_proba(X_validation)[:, 1]
        pr_auc = average_precision_score(y_validation, probabilities)

        trained_models[name] = model
        validation_probabilities[name] = probabilities
        validation_metrics[name] = {"pr_auc": float(pr_auc)}

        print(f"{name} validation PR-AUC: {pr_auc:.4f}")

    # 7. Select model by validation PR-AUC only.
    best_model_name = max(
        validation_metrics,
        key=lambda name: validation_metrics[name]["pr_auc"],
    )
    best_model = trained_models[best_model_name]

    print("\nSELECTED MODEL (VALIDATION PR-AUC)")
    print(best_model_name)
    print(
        "Validation PR-AUC:",
        f"{validation_metrics[best_model_name]['pr_auc']:.4f}",
    )

    # 8. Tune a separate threshold for each model using validation F1.
    # This permits a complete, fair thresholded comparison.
    all_results = {}

    for name, model in trained_models.items():
        val_probs = validation_probabilities[name]
        threshold = find_best_threshold(y_validation, val_probs)

        print(f"\n{name}: validation-selected threshold = {threshold:.4f}")

        val_metrics = print_evaluation(
            f"{name} - VALIDATION",
            y_validation,
            val_probs,
            threshold,
        )

        # Test is evaluated after the model and threshold are fixed.
        test_probs = model.predict_proba(X_test)[:, 1]
        test_metrics = print_evaluation(
            f"{name} - FINAL TEST",
            y_test,
            test_probs,
            threshold,
        )

        all_results[name] = {
            "validation": val_metrics,
            "test": test_metrics,
        }

        output_dir = (
            RANDOM_FOREST_DIR
            if name == "Random Forest"
            else GRADIENT_BOOSTING_DIR
        )
        save_model_artifacts(
            model,
            FEATURE_COLUMNS,
            threshold,
            output_dir,
        )

    # 9. Save a clear comparison report.
    EXPERIMENT_DIR.mkdir(parents=True, exist_ok=True)

    comparison = {
        "experiment": "D - Random Forest vs Gradient Boosting",
        "dataset": str(DATASET_PATH),
        "target": TARGET_COLUMN,
        "prediction_horizon": "24 hours",
        "feature_count": len(FEATURE_COLUMNS),
        "feature_columns": FEATURE_COLUMNS,
        "partial_windows": True,
        "missingness_indicators": True,
        "split": {
            "train_end": str(TRAIN_END),
            "validation_start": str(VALIDATION_START),
            "validation_end": str(VALIDATION_END),
            "test_start": str(TEST_START),
            "purge_gap_hours": 24,
        },
        "selection_metric": "validation PR-AUC",
        "threshold_selection": "validation F1",
        "selected_model": best_model_name,
        "models": all_results,
        "notes": [
            "Both models use the same 132 input features and chronological splits.",
            "Gradient Boosting uses balanced sample weights calculated from training labels.",
            "Test metrics are reported for comparison and are not used for model selection.",
            "The dataset is synthetic; results do not establish real-world industrial performance.",
        ],
    }

    results_path = EXPERIMENT_DIR / "experiment_d_results.json"
    with results_path.open("w", encoding="utf-8") as file:
        json.dump(comparison, file, indent=4)

    # 10. Save selected model at the Experiment D root for convenient loading.
    # The per-model folders retain both candidates and their thresholds.
    joblib.dump(best_model, EXPERIMENT_DIR / "selected_failure_model.pkl")
    joblib.dump(
        FEATURE_COLUMNS,
        EXPERIMENT_DIR / "selected_failure_feature_columns.pkl",
    )
    selected_threshold = all_results[best_model_name]["validation"]["threshold"]
    joblib.dump(
        selected_threshold,
        EXPERIMENT_DIR / "selected_failure_threshold.pkl",
    )

    print("\nEXPERIMENT D SUMMARY")
    print("=" * 70)
    print(
        f"{'Model':<22}"
        f"{'Val PR-AUC':>12}"
        f"{'Test PR-AUC':>13}"
        f"{'Test F1':>10}"
        f"{'Test Recall':>13}"
        f"{'Test FP':>10}"
        f"{'Test FN':>10}"
    )

    for name, result in all_results.items():
        val = result["validation"]
        test = result["test"]
        print(
            f"{name:<22}"
            f"{val['pr_auc']:>12.4f}"
            f"{test['pr_auc']:>13.4f}"
            f"{test['f1']:>10.4f}"
            f"{test['recall']:>13.4f}"
            f"{test['false_positives']:>10}"
            f"{test['false_negatives']:>10}"
        )

    print("\nSelected model:", best_model_name)
    print("Results JSON:", results_path)
    print("Experiment D completed.")
    print("Experiment C artifacts have not been modified.")


if __name__ == "__main__":
    main()
