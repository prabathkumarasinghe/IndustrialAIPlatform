
import pandas as pd

FILE_PATH = "data/telemetry/m101_sensor_telemetry.csv"

df = pd.read_csv(FILE_PATH, parse_dates=["timestamp"])
df = df.sort_values(["timestamp", "machine_id"]).reset_index(drop=True)

# Use unique timestamps to keep machines together.
timestamps = pd.Index(sorted(df["timestamp"].unique()))

n = len(timestamps)
train_end = int(n * 0.60)
validation_end = int(n * 0.80)

train_boundary = timestamps[train_end]
test_boundary = timestamps[validation_end]

# Keep the original chronological partitions, but purge
# the final 24 hours before each subsequent partition.
purge_period = pd.Timedelta(hours=24)

train = df[df["timestamp"] < train_boundary - purge_period].copy()

validation = df[
    (df["timestamp"] >= train_boundary)
    & (df["timestamp"] < test_boundary - purge_period)
].copy()

test = df[df["timestamp"] >= test_boundary].copy()

splits = {
    "TRAIN": train,
    "VALIDATION": validation,
    "TEST": test
}

for name, subset in splits.items():
    print("\n" + "=" * 50)
    print(name)
    print("=" * 50)

    print("Records:", len(subset))
    print("Start:", subset["timestamp"].min())
    print("End:", subset["timestamp"].max())

    print("\nLabels by machine:")
    print(pd.crosstab(
        subset["machine_id"],
        subset["failure_within_24h"]
    ))

    print(
        "Positive labels:",
        int(subset["failure_within_24h"].sum())
    )

    print(
        "Positive percentage:",
        round(subset["failure_within_24h"].mean() * 100, 3),
        "%"
    )

print("\nPURGE CHECK")
print("Training ends:", train["timestamp"].max())
print("Validation starts:", validation["timestamp"].min())
print("Validation ends:", validation["timestamp"].max())
print("Test starts:", test["timestamp"].min())

assert train["timestamp"].max() < validation["timestamp"].min()
assert validation["timestamp"].max() < test["timestamp"].min()

assert train["failure_within_24h"].nunique() == 2
assert validation["failure_within_24h"].nunique() == 2
assert test["failure_within_24h"].nunique() == 2

print("\nAll chronological and class-presence checks passed.")
