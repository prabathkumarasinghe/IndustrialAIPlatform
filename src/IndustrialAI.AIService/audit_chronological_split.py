
import pandas as pd

FILE_PATH = "data/telemetry/m101_sensor_telemetry.csv"

df = pd.read_csv(FILE_PATH, parse_dates=["timestamp"])
df = df.sort_values(["timestamp", "machine_id"]).reset_index(drop=True)

# Split using unique timestamps so records from different machines
# at the same timestamp always remain in the same partition.
timestamps = sorted(df["timestamp"].unique())

n = len(timestamps)
train_end = int(n * 0.60)
validation_end = int(n * 0.80)

train_times = set(timestamps[:train_end])
validation_times = set(timestamps[train_end:validation_end])
test_times = set(timestamps[validation_end:])

df["dataset_split"] = df["timestamp"].map(
    lambda t: (
        "TRAIN" if t in train_times
        else "VALIDATION" if t in validation_times
        else "TEST"
    )
)

print("TOTAL RECORDS:", len(df))
print("\nCHRONOLOGICAL SPLIT SUMMARY")

for split in ["TRAIN", "VALIDATION", "TEST"]:
    subset = df[df["dataset_split"] == split]

    print(f"\n{split}")
    print("Records:", len(subset))
    print("Start:", subset["timestamp"].min())
    print("End:", subset["timestamp"].max())

    print("\nFailure-within-24h labels:")
    print(
        pd.crosstab(
            subset["machine_id"],
            subset["failure_within_24h"]
        )
    )

    print("\nTotal positive labels:",
          int(subset["failure_within_24h"].sum()))

print("\nOVERALL LABEL DISTRIBUTION BY SPLIT")
print(
    pd.crosstab(
        df["dataset_split"],
        df["failure_within_24h"]
    )
)
