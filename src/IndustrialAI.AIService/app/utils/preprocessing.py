
from pathlib import Path

import joblib
import pandas as pd
from sklearn.impute import SimpleImputer

from app.utils.feature_engineering import (
    FeatureEngineering,
    SENSOR_COLUMNS,
)


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

OUTPUT_DIR = BASE_DIR / "data" / "processed"

# Original sensor features.
FEATURE_COLUMNS = SENSOR_COLUMNS.copy()

# Five engineered features for each sensor.
ENGINEERED_FEATURE_COLUMNS = [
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

# Complete model feature list: 11 + 55 = 66.
FEATURE_COLUMNS = (
    FEATURE_COLUMNS + ENGINEERED_FEATURE_COLUMNS
)

# Target columns must never be included as model inputs.
TARGET_COLUMNS = [
    "condition",
    "fault_mode",
    "rul_hours",
    "failure",
    "failure_within_24h",
    "anomaly",
]


def load_dataset() -> pd.DataFrame:
    """Load and validate the industrial telemetry dataset."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    required = [
        "machine_id",
        "timestamp",
        *SENSOR_COLUMNS,
        *TARGET_COLUMNS,
    ]

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["machine_id", "timestamp"]
    )

    df["machine_id"] = (
        df["machine_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    # Convert sensor columns to numeric.
    for column in SENSOR_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.sort_values(
        ["machine_id", "timestamp"]
    ).reset_index(drop=True)

    # Prevent duplicate machine/timestamp records.
    duplicates = df.duplicated(
        subset=["machine_id", "timestamp"]
    )

    if duplicates.any():
        raise ValueError(
            f"Found {duplicates.sum()} duplicate "
            "machine/timestamp records."
        )

    return df


def create_engineered_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Create historical sensor features."""

    print("\nCreating time-series features...")

    df = FeatureEngineering.create_time_series_features(
        df
    )

    missing_features = [
        column for column in FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Engineered features missing: {missing_features}"
        )

    print("Feature engineering completed.")
    print(
        "Original sensor features:",
        len(SENSOR_COLUMNS)
    )
    print(
        "Engineered features:",
        len(ENGINEERED_FEATURE_COLUMNS)
    )
    print(
        "Total model features:",
        len(FEATURE_COLUMNS)
    )

    return df


def chronological_split(
    df: pd.DataFrame,
    train_ratio: float = 0.60,
    validation_ratio: float = 0.20,
):
    """Split each machine's data chronologically."""

    if not (
        0 < train_ratio < 1
        and 0 < validation_ratio < 1
        and train_ratio + validation_ratio < 1
    ):
        raise ValueError(
            "Invalid split ratios. Their sum must be below 1."
        )

    train_parts = []
    validation_parts = []
    test_parts = []

    for machine_id, machine_df in df.groupby(
        "machine_id"
    ):
        machine_df = machine_df.sort_values(
            "timestamp"
        )

        total = len(machine_df)

        train_end = int(total * train_ratio)

        validation_end = int(
            total * (
                train_ratio + validation_ratio
            )
        )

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

    train_df = pd.concat(
        train_parts
    ).reset_index(drop=True)

    validation_df = pd.concat(
        validation_parts
    ).reset_index(drop=True)

    test_df = pd.concat(
        test_parts
    ).reset_index(drop=True)

    return train_df, validation_df, test_df


def prepare_features(
    train_df: pd.DataFrame,
    validation_df: pd.DataFrame,
    test_df: pd.DataFrame,
):
    """Impute missing features using training data only."""

    # Median imputation fitted exclusively on training data.
    imputer = SimpleImputer(
        strategy="median"
    )

    X_train = imputer.fit_transform(
        train_df[FEATURE_COLUMNS]
    )

    X_validation = imputer.transform(
        validation_df[FEATURE_COLUMNS]
    )

    X_test = imputer.transform(
        test_df[FEATURE_COLUMNS]
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save preprocessing artifacts.
    joblib.dump(
        imputer,
        OUTPUT_DIR / "sensor_imputer.pkl"
    )

    joblib.dump(
        FEATURE_COLUMNS,
        OUTPUT_DIR / "feature_columns.pkl"
    )

    print("\nPreprocessing artifacts saved:")
    print(
        OUTPUT_DIR / "sensor_imputer.pkl"
    )
    print(
        OUTPUT_DIR / "feature_columns.pkl"
    )

    return X_train, X_validation, X_test


def print_dataset_summary(
    df: pd.DataFrame,
):
    """Display dataset quality and label distributions."""

    print("\nDATASET SUMMARY")
    print("=" * 50)

    print("Total records:", len(df))

    print("\nMachines:")
    print(df["machine_id"].value_counts())

    print("\nCondition distribution:")
    print(
        df["condition"].value_counts(
            dropna=False
        )
    )

    print("\nFault mode distribution:")
    print(
        df["fault_mode"].value_counts(
            dropna=False
        )
    )

    print("\nFailure distribution:")
    print(
        df["failure"].value_counts(
            dropna=False
        )
    )

    print("\nAnomaly distribution:")
    print(
        df["anomaly"].value_counts(
            dropna=False
        )
    )

    print("\nMissing original sensor values:")
    print(
        df[SENSOR_COLUMNS].isnull().sum()
    )


def print_split_summary(
    train_df,
    validation_df,
    test_df,
):
    """Display chronological split information."""

    print("\nCHRONOLOGICAL SPLIT")
    print("=" * 50)

    for name, split in [
        ("Training", train_df),
        ("Validation", validation_df),
        ("Testing", test_df),
    ]:
        print(f"\n{name}:")
        print("Records:", len(split))

        print(
            "Date range:",
            split["timestamp"].min(),
            "to",
            split["timestamp"].max()
        )

        print(
            "Failure distribution:"
        )

        print(
            split["failure"].value_counts(
                dropna=False
            )
        )

        print(
            "Failure within 24 hours:"
        )

        print(
            split["failure_within_24h"].value_counts(
                dropna=False
            )
        )


def main():
    print(
        "Loading industrial telemetry dataset..."
    )

    # 1. Load and validate data.
    df = load_dataset()

    print_dataset_summary(df)

    # 2. Create historical features.
    df = create_engineered_features(df)

    # 3. Split chronologically.
    train_df, validation_df, test_df = (
        chronological_split(df)
    )

    print_split_summary(
        train_df,
        validation_df,
        test_df
    )

    # 4. Prepare model features.
    X_train, X_validation, X_test = (
        prepare_features(
            train_df,
            validation_df,
            test_df,
        )
    )

    # 5. Display feature dimensions.
    print("\nPROCESSED FEATURE SHAPES")
    print("=" * 50)

    print("X_train:", X_train.shape)
    print("X_validation:", X_validation.shape)
    print("X_test:", X_test.shape)

    print("\nTotal features:", X_train.shape[1])

    print("\nPreprocessing completed successfully.")


if __name__ == "__main__":
    main()
