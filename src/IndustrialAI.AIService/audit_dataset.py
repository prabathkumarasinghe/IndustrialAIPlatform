
import pandas as pd

df = pd.read_csv(
    "data/telemetry/m101_sensor_telemetry.csv",
    parse_dates=["timestamp"]
)

print("Total records:", len(df))

print("\nFailure labels:")
print(pd.crosstab(df["machine_id"], df["failure"]))

print("\nFailure within 24 hours:")
print(pd.crosstab(df["machine_id"], df["failure_within_24h"]))

print("\nFailure events:")
print(
    df[df["failure"] == 1]
    .groupby("machine_id")["timestamp"]
    .agg(["count", "min", "max"])
)
