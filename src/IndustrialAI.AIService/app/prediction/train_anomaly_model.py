
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler


from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

MODEL_DIR = PROJECT_ROOT / "trained_models"

MODEL_PATH = MODEL_DIR / "anomaly_model.pkl"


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

FEATURE_COLUMNS = (
    SENSOR_COLUMNS + ENGINEERED_FEATURES
)


def load_dataset():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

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

    df["anomaly"] = pd.to_numeric(
        df["anomaly"],
        errors="coerce",
    )

    df = df.dropna(
        subset=[
            "timestamp",
            "machine_id",
            "anomaly",
        ]
    )

    df = df.sort_values(
        ["machine_id", "timestamp"]
    ).reset_index(drop=True)

    return df


def chronological_split(df):

    train_parts = []
    validation_parts = []
    test_parts = []

    for _, machine_df in df.groupby("machine_id"):

        machine_df = machine_df.sort_values(
            "timestamp"
        )

        total = len(machine_df)

        train_end = int(total * 0.60)

        validation_end = int(total * 0.80)

        train_parts.append(
            machine_df.iloc[:train_end]
        )

        validation_parts.append(
            machine_df.iloc[
                train_end:validation_end
            ]
        )

        test_parts.append(
            machine_df.iloc[validation_end:]
        )

    return (
        pd.concat(train_parts).reset_index(drop=True),
        pd.concat(validation_parts).reset_index(drop=True),
        pd.concat(test_parts).reset_index(drop=True),
    )


def evaluate_model(model, df, name):

    X = df[FEATURE_COLUMNS]

    y_true = df["anomaly"].astype(int)

    predictions = model.predict(X)

    # Isolation Forest: -1 = anomaly, 1 = normal.
    y_pred = (predictions == -1).astype(int)

    print(f"\n{name} EVALUATION")
    print("=" * 55)

    print(
        classification_report(
            y_true,
            y_pred,
            target_names=["Normal", "Anomaly"],
            zero_division=0,
        )
    )

    print("Confusion matrix:")
    print(
        confusion_matrix(
            y_true,
            y_pred,
        )
    )


def main():

    print("Loading industrial telemetry...")

    df = load_dataset()

    print("Total records:", len(df))

    print("\nCreating engineered features...")

    df = FeatureEngineering.create_time_series_features(
        df
    )

    print("Total features:", len(FEATURE_COLUMNS))

    # Chronological split.
    train_df, validation_df, test_df = (
        chronological_split(df)
    )

    print("\nDATA SPLIT")
    print("Training:", len(train_df))
    print("Validation:", len(validation_df))
    print("Testing:", len(test_df))

    # Train only on observations labelled normal.
    normal_train_df = train_df[
        train_df["anomaly"] == 0
    ].copy()

    if normal_train_df.empty:
        raise ValueError(
            "No normal training observations available."
        )

    print(
        "\nNormal training observations:",
        len(normal_train_df)
    )

    # Build an end-to-end preprocessing and detection pipeline.
    model = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(strategy="median"),
            ),
            (
                "scaler",
                RobustScaler(),
            ),
            (
                "isolation_forest",
                IsolationForest(
                    n_estimators=200,
                    contamination=0.01,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    print("\nTraining Isolation Forest...")

    model.fit(
        normal_train_df[FEATURE_COLUMNS]
    )

    print("Training completed.")

    # Evaluate on validation and test data.
    evaluate_model(
        model,
        validation_df,
        "VALIDATION",
    )

    evaluate_model(
        model,
        test_df,
        "TEST",
    )

    # Save trained model pipeline.
    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model,
        MODEL_PATH,
    )

    # Save the exact input feature order.
    joblib.dump(
        FEATURE_COLUMNS,
        MODEL_DIR / "anomaly_feature_columns.pkl",
    )

    print("\nMODEL SAVED")
    print(MODEL_PATH)

    print("\nAnomaly detection training completed.")


if __name__ == "__main__":
    main()
