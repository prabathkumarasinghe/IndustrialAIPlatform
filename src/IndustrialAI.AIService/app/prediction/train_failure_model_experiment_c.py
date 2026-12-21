from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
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
from sklearn.preprocessing import RobustScaler

from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

# Experiment C uses its own directory.
# This prevents overwriting Experiment A or B artifacts.
MODEL_DIR = (
    PROJECT_ROOT
    / "trained_models"
    / "experiment_c_missingness_indicators"
)

MODEL_PATH = MODEL_DIR / "failure_model.pkl"

FEATURE_COLUMNS_PATH = (
    MODEL_DIR / "failure_feature_columns.pkl"
)

THRESHOLD_PATH = MODEL_DIR / "failure_threshold.pkl"


# --------------------------------------------------
# FEATURE DEFINITIONS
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

# The original Experiment B feature set: 11 raw sensors
# plus 55 engineered time-series features.
ORIGINAL_FEATURE_COLUMNS = (
    list(SENSOR_COLUMNS) + ENGINEERED_FEATURES
)

# One binary indicator is added for every original feature.
MISSINGNESS_INDICATOR_COLUMNS = [
    f"{column}_is_missing"
    for column in ORIGINAL_FEATURE_COLUMNS
]

# Final Experiment C model input: 66 original + 66 indicators.
FEATURE_COLUMNS = (
    ORIGINAL_FEATURE_COLUMNS
    + MISSINGNESS_INDICATOR_COLUMNS
)

TARGET_COLUMN = "failure_within_24h"


# --------------------------------------------------
# VALIDATED CHRONOLOGICAL SPLIT BOUNDARIES
# --------------------------------------------------

# Preserve the previously audited 24-hour purge between
# the chronological datasets.

TRAIN_END = pd.Timestamp("2026-05-05 23:55:00")

VALIDATION_START = pd.Timestamp("2026-05-07 00:00:00")
VALIDATION_END = pd.Timestamp("2026-06-16 23:55:00")

TEST_START = pd.Timestamp("2026-06-18 00:00:00")


# --------------------------------------------------
# LOAD DATASET
# --------------------------------------------------

def load_dataset():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    print("Reading telemetry dataset...")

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
            f"Missing required columns: {missing}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
    )

    df["machine_id"] = (
        df["machine_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce",
    )

    df = df.dropna(
        subset=[
            "timestamp",
            "machine_id",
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
    print(df["machine_id"].value_counts())

    print("\nTarget distribution:")
    print(df[TARGET_COLUMN].value_counts())

    return df


# --------------------------------------------------
# ADD MISSINGNESS INDICATORS
# --------------------------------------------------

def add_missingness_indicators(df):
    """
    Add one binary missingness indicator for every original
    model feature.

    Indicator values:
        0 = original feature is available
        1 = original feature is missing

    Indicators are calculated before imputation so that the
    model can distinguish observed values from imputed values.

    This operation is row-wise and does not use target labels.
    """

    df = df.copy()

    missing_original_features = [
        column
        for column in ORIGINAL_FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_original_features:
        raise ValueError(
            "Cannot create missingness indicators. "
            "Original features are missing: "
            f"{missing_original_features}"
        )

    for column, indicator_column in zip(
        ORIGINAL_FEATURE_COLUMNS,
        MISSINGNESS_INDICATOR_COLUMNS,
    ):

        if indicator_column in df.columns:
            raise ValueError(
                "Missingness indicator already exists: "
                f"{indicator_column}"
            )

        # Replace infinite values with NaN before recording
        # missingness, so the indicator also captures invalid
        # infinite sensor/engineered values.
        df[column] = df[column].replace(
            [np.inf, -np.inf],
            np.nan,
        )

        df[indicator_column] = (
            df[column].isna().astype("int8")
        )

    return df


# --------------------------------------------------
# CHRONOLOGICAL SPLIT
# --------------------------------------------------

def chronological_split(df):

    train_df = df[
        df["timestamp"] <= TRAIN_END
    ].copy()

    validation_df = df[
        (df["timestamp"] >= VALIDATION_START)
        & (df["timestamp"] <= VALIDATION_END)
    ].copy()

    test_df = df[
        df["timestamp"] >= TEST_START
    ].copy()

    if train_df.empty or validation_df.empty or test_df.empty:
        raise ValueError(
            "One or more chronological splits are empty. "
            "Check dataset timestamps and split boundaries."
        )

    # Confirm that all splits contain both classes.
    for name, part in [
        ("TRAIN", train_df),
        ("VALIDATION", validation_df),
        ("TEST", test_df),
    ]:
        classes = set(part[TARGET_COLUMN].unique())

        if classes != {0, 1}:
            raise ValueError(
                f"{name} does not contain both target classes: "
                f"{classes}"
            )

    return train_df, validation_df, test_df


# --------------------------------------------------
# PREPARE FEATURES
# --------------------------------------------------

def prepare_features(df):

    missing_columns = [
        column
        for column in FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing model input columns: {missing_columns}"
        )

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

    models = {

        "Logistic Regression": Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median"
                    ),
                ),
                (
                    "scaler",
                    RobustScaler(),
                ),
                (
                    "classifier",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=2000,
                        random_state=42,
                    ),
                ),
            ]
        ),

        "Random Forest": Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median"
                    ),
                ),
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

    }

    return models


# --------------------------------------------------
# THRESHOLD TUNING
# --------------------------------------------------

def find_best_threshold(y_true, probabilities):

    precision, recall, thresholds = (
        precision_recall_curve(
            y_true,
            probabilities,
        )
    )

    if len(thresholds) == 0:
        return 0.5

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (
            precision[:-1]
            + recall[:-1]
            + 1e-10
        )
    )

    best_index = int(np.argmax(f1_scores))

    return float(thresholds[best_index])


# --------------------------------------------------
# EVALUATION
# --------------------------------------------------

def evaluate_model(
    model,
    X,
    y,
    name,
    threshold=0.5,
):

    probabilities = model.predict_proba(X)[:, 1]

    predictions = (
        probabilities >= threshold
    ).astype(int)

    print(f"\n{name} EVALUATION")
    print("=" * 60)

    print(
        "PR-AUC:",
        round(
            average_precision_score(
                y,
                probabilities,
            ),
            4,
        ),
    )

    print(
        "Precision:",
        round(
            precision_score(
                y,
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
                y,
                predictions,
                zero_division=0,
            ),
            4,
        ),
    )

    print(
        "F1:",
        round(
            f1_score(
                y,
                predictions,
                zero_division=0,
            ),
            4,
        ),
    )

    print("\nClassification report:")

    print(
        classification_report(
            y,
            predictions,
            labels=[0, 1],
            target_names=[
                "No failure within 24h",
                "Failure within 24h",
            ],
            zero_division=0,
        )
    )

    print("Confusion matrix:")

    print(
        confusion_matrix(
            y,
            predictions,
            labels=[0, 1],
        )
    )

    return average_precision_score(
        y,
        probabilities,
    )


# --------------------------------------------------
# MAIN TRAINING
# --------------------------------------------------

def main():

    print("=" * 65)
    print("INDUSTRIAL AI - FAILURE PREDICTION TRAINING")
    print("EXPERIMENT C - MISSINGNESS INDICATORS")
    print("=" * 65)

    # 1. Load dataset.
    df = load_dataset()

    # 2. Generate the same partial-window time-series features
    #    used by Experiment B.
    print("\nGenerating time-series features...")

    df = FeatureEngineering.create_time_series_features(
        df,
        partial_windows=True,
    )

    missing_engineered_features = [
        column
        for column in ORIGINAL_FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_engineered_features:
        raise ValueError(
            "Feature engineering did not produce the expected "
            f"66 original features: {missing_engineered_features}"
        )

    # 3. Add missingness indicators before splitting and before
    #    imputation. No target information is used.
    print("\nAdding missingness indicators...")

    df = add_missingness_indicators(df)

    print(
        "Original features:",
        len(ORIGINAL_FEATURE_COLUMNS),
    )

    print(
        "Missingness indicators:",
        len(MISSINGNESS_INDICATOR_COLUMNS),
    )

    print(
        "Total input features:",
        len(FEATURE_COLUMNS),
    )

    if len(ORIGINAL_FEATURE_COLUMNS) != 66:
        raise ValueError(
            "Expected 66 original features, but found "
            f"{len(ORIGINAL_FEATURE_COLUMNS)}."
        )

    if len(FEATURE_COLUMNS) != 132:
        raise ValueError(
            "Expected 132 total Experiment C features, but found "
            f"{len(FEATURE_COLUMNS)}."
        )

    # Report missingness in the original features.
    missing_counts = df[
        ORIGINAL_FEATURE_COLUMNS
    ].isna().sum()

    total_missing = int(missing_counts.sum())

    print(
        "\nMissing original feature values:",
        total_missing,
    )

    print(
        "Rows with at least one missing original feature:",
        int(
            df[ORIGINAL_FEATURE_COLUMNS]
            .isna()
            .any(axis=1)
            .sum()
        ),
    )

    print("\nMost frequently missing original features:")
    print(
        missing_counts
        .sort_values(ascending=False)
        .head(15)
    )

    # 4. Chronological split.
    train_df, validation_df, test_df = (
        chronological_split(df)
    )

    print("\nDATA SPLIT")

    for name, part in [
        ("TRAIN", train_df),
        ("VALIDATION", validation_df),
        ("TEST", test_df),
    ]:

        positives = int(
            part[TARGET_COLUMN].sum()
        )

        print(
            f"{name}: {len(part)} records | "
            f"Positive: {positives} | "
            f"Rate: {positives / len(part):.4%}"
        )

    # 5. Prepare feature matrices.
    X_train, y_train = prepare_features(train_df)

    X_validation, y_validation = prepare_features(
        validation_df
    )

    X_test, y_test = prepare_features(test_df)

    print("\nFEATURE MATRIX SHAPES")
    print("Training:", X_train.shape)
    print("Validation:", X_validation.shape)
    print("Test:", X_test.shape)

    # 6. Train and compare models.
    models = build_models()

    trained_models = {}

    validation_scores = {}

    print("\nTRAINING MODELS")

    for name, model in models.items():

        print(f"\nTraining {name}...")

        model.fit(
            X_train,
            y_train,
        )

        probabilities = model.predict_proba(
            X_validation
        )[:, 1]

        pr_auc = average_precision_score(
            y_validation,
            probabilities,
        )

        trained_models[name] = model

        validation_scores[name] = pr_auc

        print(
            f"{name} validation PR-AUC: "
            f"{pr_auc:.4f}"
        )

    # 7. Select model using validation PR-AUC.
    best_model_name = max(
        validation_scores,
        key=validation_scores.get,
    )

    best_model = trained_models[
        best_model_name
    ]

    print("\nSELECTED MODEL")

    print(best_model_name)

    print(
        "Validation PR-AUC:",
        round(
            validation_scores[best_model_name],
            4,
        ),
    )

    # 8. Tune threshold using validation only.
    validation_probabilities = (
        best_model.predict_proba(
            X_validation
        )[:, 1]
    )

    best_threshold = find_best_threshold(
        y_validation,
        validation_probabilities,
    )

    print(
        "\nSelected classification threshold:",
        round(best_threshold, 4),
    )

    # 9. Evaluate selected model on validation.
    evaluate_model(
        best_model,
        X_validation,
        y_validation,
        "VALIDATION",
        best_threshold,
    )

    # 10. Evaluate test once.
    # Do not use test results to tune the model.
    evaluate_model(
        best_model,
        X_test,
        y_test,
        "FINAL TEST",
        best_threshold,
    )

    # 11. Save model and metadata.
    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        best_model,
        MODEL_PATH,
    )

    # Save the exact 132-feature order required by inference.
    joblib.dump(
        FEATURE_COLUMNS,
        FEATURE_COLUMNS_PATH,
    )

    joblib.dump(
        best_threshold,
        THRESHOLD_PATH,
    )

    print("\nSAVED MODEL ARTIFACTS")

    print(MODEL_PATH)
    print(FEATURE_COLUMNS_PATH)
    print(THRESHOLD_PATH)

    print("\nFailure prediction Experiment C completed.")


if __name__ == "__main__":
    main()
