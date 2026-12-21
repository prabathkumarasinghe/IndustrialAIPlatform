"""
Experiment E: Random Forest ablation of missingness indicators.
Compares 66 features against 132 features. All other settings and
chronological partitions are held constant. Does not overwrite C or D.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    average_precision_score, precision_recall_curve, precision_score,
    recall_score, f1_score, confusion_matrix, classification_report
)
from app.utils.feature_engineering import FeatureEngineering, SENSOR_COLUMNS

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "telemetry" / "m101_sensor_telemetry.csv"
OUT = ROOT / "trained_models" / "experiment_e_missingness_ablation"
TARGET = "failure_within_24h"

ENGINEERED = [
    f"{s}_{f}" for s in SENSOR_COLUMNS
    for f in ["rolling_mean_1h", "rolling_std_1h",
              "rolling_mean_3h", "change_1h", "trend_3h"]
]
FEATURES_66 = list(SENSOR_COLUMNS) + ENGINEERED
INDICATORS = [f"{c}_is_missing" for c in FEATURES_66]
FEATURES_132 = FEATURES_66 + INDICATORS

TRAIN_END = pd.Timestamp("2026-05-05 23:55:00")
VAL_START = pd.Timestamp("2026-05-07 00:00:00")
VAL_END = pd.Timestamp("2026-06-16 23:55:00")
TEST_START = pd.Timestamp("2026-06-18 00:00:00")


def load_data():
    if not DATA.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA}")
    df = pd.read_csv(DATA)
    required = ["machine_id", "timestamp", TARGET, *SENSOR_COLUMNS]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["machine_id"] = df["machine_id"].astype(str).str.strip().str.upper()
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=["timestamp", "machine_id", TARGET]).copy()
    df[TARGET] = df[TARGET].astype(int)
    if not set(df[TARGET].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only 0 and 1.")
    return df.sort_values(["machine_id", "timestamp"]).reset_index(drop=True)


def split_data(df):
    train = df[df.timestamp <= TRAIN_END].copy()
    val = df[(df.timestamp >= VAL_START) & (df.timestamp <= VAL_END)].copy()
    test = df[df.timestamp >= TEST_START].copy()
    for name, part in [("train", train), ("validation", val), ("test", test)]:
        if part.empty or set(part[TARGET].unique()) != {0, 1}:
            raise ValueError(f"{name} is empty or lacks one target class.")
    if val.timestamp.min() - train.timestamp.max() < pd.Timedelta(hours=24):
        raise ValueError("Train-validation purge gap is below 24 hours.")
    if test.timestamp.min() - val.timestamp.max() < pd.Timedelta(hours=24):
        raise ValueError("Validation-test purge gap is below 24 hours.")
    return train, val, test


def make_xy(part, columns):
    missing = [c for c in columns if c not in part.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    X = part[columns].replace([np.inf, -np.inf], np.nan).copy()
    return X, part[TARGET].astype(int)


def make_model():
    # Same Random Forest settings used in Experiments C and D.
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=200,
            class_weight="balanced_subsample",
            max_features="sqrt",
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )),
    ])


def best_threshold(y, probabilities):
    precision, recall, thresholds = precision_recall_curve(y, probabilities)
    if len(thresholds) == 0:
        return 0.5
    f1 = 2 * precision[:-1] * recall[:-1] / (
        precision[:-1] + recall[:-1] + 1e-10
    )
    return float(thresholds[int(np.argmax(f1))])


def evaluate(y, probabilities, threshold, label):
    predicted = (probabilities >= threshold).astype(int)
    matrix = confusion_matrix(y, predicted, labels=[0, 1])
    metrics = {
        "pr_auc": float(average_precision_score(y, probabilities)),
        "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "threshold": float(threshold),
        "confusion_matrix": matrix.tolist(),
        "false_positives": int(matrix[0, 1]),
        "false_negatives": int(matrix[1, 0]),
    }
    print(f"\n{label}")
    print("-" * 60)
    for key in ["pr_auc", "precision", "recall", "f1", "threshold"]:
        print(f"{key}: {metrics[key]:.4f}")
    print("Confusion matrix:\n", matrix)
    print(classification_report(
        y, predicted, labels=[0, 1],
        target_names=["No failure within 24h", "Failure within 24h"],
        zero_division=0
    ))
    return metrics


def main():
    print("=" * 70)
    print("EXPERIMENT E - MISSINGNESS INDICATOR ABLATION")
    print("=" * 70)

    df = load_data()
    print("Records:", len(df))
    print("\nGenerating partial-window time-series features...")
    df = FeatureEngineering.create_time_series_features(
        df, partial_windows=True
    )

    missing = [c for c in FEATURES_66 if c not in df.columns]
    if missing:
        raise ValueError(f"Feature engineering did not create: {missing}")

    df[FEATURES_66] = df[FEATURES_66].replace([np.inf, -np.inf], np.nan)
    missing_cells = int(df[FEATURES_66].isna().sum().sum())
    rows_missing = int(df[FEATURES_66].isna().any(axis=1).sum())

    # Calculate indicators before imputation.
    indicators = df[FEATURES_66].isna().astype("int8")
    indicators.columns = INDICATORS
    df_132 = pd.concat([df.copy(), indicators], axis=1)

    print("Original features:", len(FEATURES_66))
    print("Missingness indicators:", len(INDICATORS))
    print("Total missing original feature cells:", missing_cells)
    print("Rows with >=1 missing original feature:", rows_missing)

    # Same exact timestamp partitions for both configurations.
    train66, val66, test66 = split_data(df)
    train132, val132, test132 = split_data(df_132)

    for label, a, b in [
        ("train", train66, train132),
        ("validation", val66, val132),
        ("test", test66, test132),
    ]:
        if not a[TARGET].reset_index(drop=True).equals(
            b[TARGET].reset_index(drop=True)
        ):
            raise RuntimeError(f"Target rows differ in {label} partitions.")

    print("\nSPLIT COUNTS")
    for label, part in [("TRAIN", train66), ("VALIDATION", val66), ("TEST", test66)]:
        print(f"{label}: {len(part):,} rows; positives={int(part[TARGET].sum()):,}")

    configs = {
        "66_features_without_indicators": (FEATURES_66, train66, val66, test66),
        "132_features_with_indicators": (FEATURES_132, train132, val132, test132),
    }
    results = {}

    for name, (columns, train, val, test) in configs.items():
        print("\n" + "=" * 70)
        print(f"TRAINING {name} ({len(columns)} features)")
        X_train, y_train = make_xy(train, columns)
        X_val, y_val = make_xy(val, columns)
        X_test, y_test = make_xy(test, columns)
        print("Shapes:", X_train.shape, X_val.shape, X_test.shape)

        model = make_model()
        model.fit(X_train, y_train)

        val_prob = model.predict_proba(X_val)[:, 1]
        threshold = best_threshold(y_val, val_prob)
        print(f"Validation PR-AUC: {average_precision_score(y_val, val_prob):.4f}")
        print(f"Validation-selected threshold: {threshold:.4f}")

        val_metrics = evaluate(y_val, val_prob, threshold, name + " - VALIDATION")
        test_prob = model.predict_proba(X_test)[:, 1]
        test_metrics = evaluate(y_test, test_prob, threshold, name + " - FINAL TEST")

        results[name] = {
            "feature_count": len(columns),
            "validation": val_metrics,
            "test": test_metrics,
        }

        # Preserve separate artifacts for both ablation configurations.
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, folder / "failure_model.pkl")
        joblib.dump(columns, folder / "failure_feature_columns.pkl")
        joblib.dump(threshold, folder / "failure_threshold.pkl")

    report = {
        "experiment": "E - Missingness Indicator Ablation",
        "purpose": "Isolate the contribution of missingness indicators.",
        "target": TARGET,
        "prediction_horizon": "24 hours",
        "feature_engineering": "partial rolling windows enabled",
        "split": {
            "train_end": str(TRAIN_END),
            "validation_start": str(VAL_START),
            "validation_end": str(VAL_END),
            "test_start": str(TEST_START),
            "purge_gap_hours": 24,
        },
        "model": {
            "algorithm": "RandomForestClassifier",
            "n_estimators": 200,
            "class_weight": "balanced_subsample",
            "max_features": "sqrt",
            "min_samples_leaf": 2,
            "random_state": 42,
        },
        "threshold_selection": "F1 maximised on validation only",
        "results": results,
        "notes": [
            "Only the feature representation changes between configurations.",
            "Both configurations use identical chronological rows and model settings.",
            "The test set is not used for model or threshold selection.",
            "The dataset is synthetic; results do not establish real-world performance.",
            "All three simulated machines occur in each chronological partition.",
        ],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    report_path = OUT / "experiment_e_results.json"
    with report_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    print("\nEXPERIMENT E SUMMARY")
    print("=" * 70)
    print(f"{'Configuration':<43}{'Val PR-AUC':>12}{'Test PR-AUC':>13}{'Test F1':>10}{'Test Recall':>13}")
    for name, item in results.items():
        print(
            f"{name:<43}"
            f"{item['validation']['pr_auc']:>12.4f}"
            f"{item['test']['pr_auc']:>13.4f}"
            f"{item['test']['f1']:>10.4f}"
            f"{item['test']['recall']:>13.4f}"
        )
    print("\nResults JSON:", report_path)
    print("Experiment E completed. Experiments C and D were not modified.")


if __name__ == "__main__":
    main()
