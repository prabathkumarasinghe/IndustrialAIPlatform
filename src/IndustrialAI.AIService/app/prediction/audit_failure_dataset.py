
from pathlib import Path

import pandas as pd


DATA_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

TARGETS = ["failure", "failure_within_24h"]

def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    required = {
        "timestamp",
        "machine_id",
        "failure",
        "failure_within_24h",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )

    df = df.dropna(subset=["timestamp"])
    df = df.sort_values(
        ["timestamp", "machine_id"]
    ).reset_index(drop=True)

    print("\nINDUSTRIAL AI - FAILURE DATASET AUDIT")
    print("=" * 65)

    print(f"Dataset: {DATA_FILE}")
    print(f"Total records: {len(df):,}")
    print(f"Machines: {df['machine_id'].nunique()}")
    print(df["machine_id"].value_counts().sort_index())

    for target in TARGETS:
        print(f"\nTARGET: {target}")
        counts = df[target].value_counts().sort_index()

        for label in [0, 1]:
            count = int(counts.get(label, 0))
            percentage = count / len(df) * 100
            print(
                f"  {label}: {count:,} ({percentage:.3f}%)"
            )

        print("\nPositive labels by machine:")
        print(
            pd.crosstab(
                df["machine_id"], df[target]
            ).to_string()
        )

        positives = df[df[target] == 1]

        if not positives.empty:
            print("\nPositive label time ranges:")
            print(
                positives.groupby("machine_id")[
                    "timestamp"
                ].agg(["min", "max", "count"]).to_string()
            )

    # Split by timestamp, not arbitrary row positions.
    timestamps = sorted(df["timestamp"].unique())

    train_end = timestamps[int(len(timestamps) * 0.60)]
    validation_end = timestamps[int(len(timestamps) * 0.80)]

    splits = {
        "TRAIN": df[df["timestamp"] < train_end],
        "VALIDATION": df[
            (df["timestamp"] >= train_end)
            & (df["timestamp"] < validation_end)
        ],
        "TEST": df[df["timestamp"] >= validation_end],
    }

    print("\nCHRONOLOGICAL SPLIT AUDIT")
    print("=" * 65)

    for name, part in splits.items():
        print(f"\n{name}: {len(part):,} records")

        for target in TARGETS:
            positives = int(part[target].sum())
            negatives = len(part) - positives

            print(
                f"  {target}: "
                f"negative={negatives:,}, "
                f"positive={positives:,}"
            )

            if positives == 0 or negatives == 0:
                print(
                    "  WARNING: This split does not contain "
                    "both classes."
                )

    print("\nAUDIT COMPLETED")


if __name__ == "__main__":
    main()
