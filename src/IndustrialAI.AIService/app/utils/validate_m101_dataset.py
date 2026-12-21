from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "telemetry"
    / "m101_sensor_telemetry.csv"
)

df = pd.read_csv(DATA_FILE)

print("Total records:", len(df))

print("\nDataset columns:")
print(df.columns.tolist())

print("\nDate range:")
print(df["timestamp"].iloc[0])
print(df["timestamp"].iloc[-1])

print("\nOperating conditions:")
print(df["condition"].value_counts())

print("\nFault modes:")
print(df["fault_mode"].value_counts())

print("\nMissing values:")
print(df.isnull().sum())

print("\nSensor statistics:")
print(df.describe())