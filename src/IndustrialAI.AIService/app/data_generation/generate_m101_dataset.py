"""
Industrial AI Predictive Maintenance Platform
Multi-machine synthetic dataset generator.

Preserves the four existing output filenames:
- data/telemetry/m101_sensor_telemetry.csv
- data/equipment/equipment_metadata.csv
- data/maintenance/maintenance_history.csv
- data/failures/failure_events.csv

Creates 60,480 five-minute records per machine, with repeated simulated failure cycles.
All data is synthetic and for academic experimentation only.
"""

from pathlib import Path

import numpy as np
import pandas as pd


RANDOM_SEED = 42
RECORDS_PER_MACHINE = 60_480
SAMPLING_INTERVAL = "5min"
START_DATE = "2026-01-01 00:00:00"

MACHINE_SCENARIOS = [
    {
        "machine_id": "M-101",
        "scenario": "bearing_degradation",
        "machine_name": "Cooling Water Centrifugal Pump 101",
        "machine_type": "Centrifugal Pump",
        "criticality": "High",
        "manufacturer": "Simulated Manufacturer",
        "installation_date": "2024-01-01",
        "primary_failure_mode": "Bearing Degradation",
        "fault_mode": "Bearing_Degradation",
        "fault_onset": 0.25,
        "failure_type": "Bearing Failure",
        "root_cause": "Simulated progressive drive-end bearing degradation",
        "downtime_hours": 3,
    },
    {
        "machine_id": "M-102",
        "scenario": "normal",
        "machine_name": "Cooling Water Centrifugal Pump 102",
        "machine_type": "Centrifugal Pump",
        "criticality": "Medium",
        "manufacturer": "Simulated Manufacturer",
        "installation_date": "2024-02-01",
        "primary_failure_mode": "None simulated",
        "fault_mode": "Normal",
        "fault_onset": None,
        "failure_type": None,
        "root_cause": None,
        "downtime_hours": 0,
    },
    {
        "machine_id": "M-103",
        "scenario": "coupling_misalignment",
        "machine_name": "Cooling Water Centrifugal Pump 103",
        "machine_type": "Centrifugal Pump",
        "criticality": "High",
        "manufacturer": "Simulated Manufacturer",
        "installation_date": "2024-03-01",
        "primary_failure_mode": "Coupling Misalignment",
        "fault_mode": "Coupling_Misalignment",
        "fault_onset": 0.30,
        "failure_type": "Coupling Misalignment Failure",
        "root_cause": "Simulated progressive coupling misalignment",
        "downtime_hours": 2,
    },
]

AI_SERVICE_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = AI_SERVICE_ROOT / "data"
TELEMETRY_DIR = DATA_ROOT / "telemetry"
EQUIPMENT_DIR = DATA_ROOT / "equipment"
MAINTENANCE_DIR = DATA_ROOT / "maintenance"
FAILURE_DIR = DATA_ROOT / "failures"

TELEMETRY_FILE = TELEMETRY_DIR / "m101_sensor_telemetry.csv"
EQUIPMENT_FILE = EQUIPMENT_DIR / "equipment_metadata.csv"
MAINTENANCE_FILE = MAINTENANCE_DIR / "maintenance_history.csv"
FAILURE_FILE = FAILURE_DIR / "failure_events.csv"


def create_directories() -> None:
    for directory in (
        TELEMETRY_DIR, EQUIPMENT_DIR, MAINTENANCE_DIR, FAILURE_DIR
    ):
        directory.mkdir(parents=True, exist_ok=True)


def generate_timestamps() -> pd.DatetimeIndex:
    return pd.date_range(
        start=START_DATE,
        periods=RECORDS_PER_MACHINE,
        freq=SAMPLING_INTERVAL,
    )


def calculate_fault_severity(
    progress: np.ndarray,
    fault_onset: float | None,
) -> np.ndarray:
    """Gradual quadratic fault progression from onset to end of period."""
    if fault_onset is None:
        return np.zeros_like(progress, dtype=float)

    normalized = np.clip(
        (progress - fault_onset) / (1.0 - fault_onset),
        0.0,
        1.0,
    )
    return normalized ** 2


def conditions_from_severity(severity: np.ndarray) -> np.ndarray:
    return np.select(
        [
            severity < 0.05,
            severity < 0.30,
            severity < 0.60,
            severity < 1.0,
        ],
        ["Healthy", "Degraded", "Warning", "Critical"],
        default="Failure",
    )


def get_failure_indices(machine: dict) -> list[int]:
    """Return deterministic, well-spaced failure indices for each faulted machine."""
    if machine["failure_type"] is None:
        return []
    # One event in each chronological partition: train, train, validation, test.
    fractions = (0.20, 0.42, 0.70, 0.90)
    return [int(round(f * (RECORDS_PER_MACHINE - 1))) for f in fractions]


def generate_machine_telemetry(
    machine: dict,
    timestamps: pd.DatetimeIndex,
    seed: int,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = len(timestamps)
    failure_indices = get_failure_indices(machine)
    severity = np.zeros(n, dtype=float)

    # Each event has a 14-day degradation cycle followed by corrective
    # maintenance/recovery. Severity is generated from the current/past
    # position in that cycle; future event times are used only for labels.
    degradation_records = int(pd.Timedelta(days=14) / pd.Timedelta(SAMPLING_INTERVAL))
    for event_index in failure_indices:
        start_index = max(0, event_index - degradation_records)
        if event_index > start_index:
            episode = np.linspace(0.0, 1.0, event_index - start_index + 1)
            severity[start_index:event_index + 1] = np.maximum(
                severity[start_index:event_index + 1], episode ** 2
            )

    def noise(scale: float) -> np.ndarray:
        return rng.normal(0.0, scale, n)

    # Common healthy operating baseline.
    bearing_temperature = 67.0 + noise(0.7)
    motor_temperature = 78.0 + noise(0.8)
    vibration = 3.1 + noise(0.20)
    pressure = 6.2 + noise(0.05)
    flow = 126.0 + noise(0.8)
    rpm = 1450.0 + noise(1.0)
    humidity = 45.0 + noise(2.0)
    motor_current = 58.0 + noise(0.6)
    energy_consumption = 31.0 + noise(0.4)
    ambient_temperature = 25.0 + noise(1.5)
    suction_pressure = 2.1 + noise(0.04)

    scenario = machine["scenario"]
    if scenario == "bearing_degradation":
        bearing_temperature += 25.0 * severity
        motor_temperature += 15.0 * severity
        vibration += 9.5 * severity
        pressure -= 0.35 * severity
        flow -= 5.0 * severity
        rpm -= 3.0 * severity
        motor_current += 8.0 * severity
        energy_consumption += 5.0 * severity
        suction_pressure -= 0.12 * severity
    elif scenario == "coupling_misalignment":
        vibration += 5.2 * severity
        bearing_temperature += 7.0 * severity
        motor_temperature += 8.0 * severity
        motor_current += 6.5 * severity
        energy_consumption += 3.5 * severity
        rpm -= 4.0 * severity
    elif scenario != "normal":
        raise ValueError(f"Unknown scenario: {scenario}")

    pressure = np.clip(pressure, 0.1, None)
    flow = np.clip(flow, 0.1, None)
    rpm = np.clip(rpm, 0.1, None)
    motor_current = np.clip(motor_current, 0.1, None)
    energy_consumption = np.clip(energy_consumption, 0.1, None)
    suction_pressure = np.clip(suction_pressure, 0.1, None)

    fault_modes = np.where(
        severity >= 0.05, machine["fault_mode"], "Normal"
    ) if failure_indices else np.full(n, "Normal", dtype=object)

    return pd.DataFrame({
        "timestamp": timestamps,
        "machine_id": machine["machine_id"],
        "bearing_temperature": bearing_temperature,
        "motor_temperature": motor_temperature,
        "vibration": vibration,
        "pressure": pressure,
        "flow": flow,
        "rpm": rpm,
        "humidity": humidity,
        "motor_current": motor_current,
        "energy_consumption": energy_consumption,
        "ambient_temperature": ambient_temperature,
        "suction_pressure": suction_pressure,
        "condition": conditions_from_severity(severity),
        "fault_mode": fault_modes,
        "fault_severity": severity,
    })


def add_ml_labels(
    df: pd.DataFrame,
    machine: dict,
    failure_times: list[pd.Timestamp],
) -> pd.DataFrame:
    """Create event, next-24-hour, RUL and anomaly labels from event times."""
    df = df.copy()
    timestamps = pd.to_datetime(df["timestamp"])
    event_times = pd.DatetimeIndex(failure_times).sort_values()

    if len(event_times) == 0:
        df["rul_hours"] = np.nan
        df["failure"] = 0
        df["failure_within_24h"] = 0
    else:
        # Find the next failure at or after each observation.
        positions = event_times.searchsorted(timestamps, side="left")
        has_future_event = positions < len(event_times)
        next_event_ns = np.full(len(df), np.datetime64("NaT"), dtype="datetime64[ns]")
        valid_rows = np.flatnonzero(has_future_event)
        next_event_ns[valid_rows] = event_times.values[positions[valid_rows]]
        next_events = pd.to_datetime(next_event_ns)

        remaining_hours = (
            next_events - timestamps
        ).dt.total_seconds() / 3600.0
        df["rul_hours"] = remaining_hours
        df.loc[~has_future_event, "rul_hours"] = np.nan

        event_ns = set(event_times.values)
        df["failure"] = timestamps.isin(event_times).astype(int)
        df["failure_within_24h"] = (
            has_future_event
            & (remaining_hours >= 0.0)
            & (remaining_hours <= 24.0)
        ).astype(int)

    df["anomaly"] = (
        (df["fault_severity"] >= 0.05)
        | (df["vibration"] > 7.1)
        | (df["bearing_temperature"] > 85.0)
    ).astype(int)
    return df


def introduce_missing_values(
    df: pd.DataFrame,
    rng: np.random.Generator,
    missing_rate: float = 0.01,
) -> pd.DataFrame:
    """Introduce missing values in sensor columns only."""
    if not 0.0 <= missing_rate < 1.0:
        raise ValueError("missing_rate must be between 0 and 1.")

    df = df.copy()
    sensor_columns = [
        "bearing_temperature",
        "motor_temperature",
        "vibration",
        "pressure",
        "flow",
        "rpm",
        "humidity",
        "motor_current",
        "energy_consumption",
        "ambient_temperature",
        "suction_pressure",
    ]

    for column in sensor_columns:
        mask = rng.random(len(df)) < missing_rate
        df.loc[mask, column] = np.nan

    return df


def generate_equipment_metadata() -> pd.DataFrame:
    records = []
    for machine in MACHINE_SCENARIOS:
        records.append({
            "machine_id": machine["machine_id"],
            "machine_name": machine["machine_name"],
            "machine_type": machine["machine_type"],
            "criticality": machine["criticality"],
            "manufacturer": machine["manufacturer"],
            "installation_date": machine["installation_date"],
            "primary_failure_mode": machine["primary_failure_mode"],
            "sampling_interval": SAMPLING_INTERVAL,
            "data_source": "Synthetic Sensor Telemetry",
            "scenario": machine["scenario"],
        })
    return pd.DataFrame(records)


def generate_maintenance_history(
    timestamps: pd.DatetimeIndex,
) -> pd.DataFrame:
    """Generate inspection and corrective-maintenance records for each cycle."""
    records = []
    for machine in MACHINE_SCENARIOS:
        machine_id = machine["machine_id"]
        if machine["failure_type"] is None:
            records.extend([
                (f"MNT-{machine_id}-001", machine_id, "2026-03-10",
                 "Routine Inspection", "Routine inspection; operating condition normal", "Completed"),
                (f"MNT-{machine_id}-002", machine_id, "2026-06-10",
                 "Lubrication", "Scheduled preventive lubrication", "Completed"),
            ])
            continue

        for event_number, event_index in enumerate(get_failure_indices(machine), start=1):
            event_time = timestamps[event_index]
            inspection_time = event_time - pd.Timedelta(days=3)
            maintenance_time = event_time + pd.Timedelta(hours=machine["downtime_hours"])
            records.append((
                f"MNT-{machine_id}-{event_number:03d}-I", machine_id,
                inspection_time.strftime("%Y-%m-%d"), "Condition Inspection",
                f"Elevated {machine['primary_failure_mode'].lower()} indicators; planned intervention",
                "Completed",
            ))
            records.append((
                f"MNT-{machine_id}-{event_number:03d}-C", machine_id,
                maintenance_time.strftime("%Y-%m-%d"), "Corrective Maintenance",
                f"Simulated {machine['primary_failure_mode'].lower()} repair and return to service",
                "Completed",
            ))

    return pd.DataFrame(
        records,
        columns=[
            "maintenance_id", "machine_id", "maintenance_date",
            "maintenance_type", "description", "status",
        ],
    )


def generate_failure_events(
    timestamps: pd.DatetimeIndex,
) -> pd.DataFrame:
    """Generate repeated, deterministic simulated failure events."""
    records = []
    for machine in MACHINE_SCENARIOS:
        for event_number, event_index in enumerate(get_failure_indices(machine), start=1):
            records.append({
                "failure_id": f"FAIL-{machine['machine_id']}-{event_number:03d}",
                "machine_id": machine["machine_id"],
                "failure_date": timestamps[event_index],
                "failure_type": machine["failure_type"],
                "root_cause": machine["root_cause"],
                "downtime_hours": machine["downtime_hours"],
                "data_source": "Synthetic Failure Event",
            })
    return pd.DataFrame(records)


def validate_datasets(
    telemetry: pd.DataFrame,
    equipment: pd.DataFrame,
    maintenance: pd.DataFrame,
    failures: pd.DataFrame,
    timestamps: pd.DatetimeIndex,
) -> None:
    expected_machines = {
        machine["machine_id"] for machine in MACHINE_SCENARIOS
    }
    actual_machines = set(telemetry["machine_id"].unique())

    if actual_machines != expected_machines:
        raise ValueError(
            f"Expected machines {expected_machines}; found {actual_machines}"
        )

    counts = telemetry.groupby("machine_id").size()
    for machine_id in expected_machines:
        if counts.get(machine_id, 0) != RECORDS_PER_MACHINE:
            raise ValueError(
                f"{machine_id}: expected {RECORDS_PER_MACHINE} records, "
                f"found {counts.get(machine_id, 0)}"
            )

    if telemetry.duplicated(["machine_id", "timestamp"]).any():
        raise ValueError("Duplicate machine/timestamp records detected.")

    if telemetry["timestamp"].isna().any():
        raise ValueError("Missing timestamps detected.")

    if set(equipment["machine_id"]) != expected_machines:
        raise ValueError("Equipment metadata does not cover all machines.")

    if not set(maintenance["machine_id"]).issubset(expected_machines):
        raise ValueError("Unknown machine in maintenance history.")

    expected_failure_machines = {
        m["machine_id"] for m in MACHINE_SCENARIOS
        if m["failure_type"] is not None
    }
    if set(failures["machine_id"]) != expected_failure_machines:
        raise ValueError("Failure-event machine IDs are inconsistent.")

    if telemetry["rul_hours"].dropna().lt(0).any():
        raise ValueError("Negative RUL values detected.")

    if telemetry["timestamp"].min() != timestamps[0]:
        raise ValueError("Unexpected first timestamp.")

    if telemetry["timestamp"].max() != timestamps[-1]:
        raise ValueError("Unexpected final timestamp.")


def save_datasets(
    telemetry: pd.DataFrame,
    equipment: pd.DataFrame,
    maintenance: pd.DataFrame,
    failures: pd.DataFrame,
) -> None:
    """Save to the existing filenames to preserve SensorService compatibility."""
    telemetry.to_csv(TELEMETRY_FILE, index=False)
    equipment.to_csv(EQUIPMENT_FILE, index=False)
    maintenance.to_csv(MAINTENANCE_FILE, index=False)
    failures.to_csv(FAILURE_FILE, index=False)

    print("\nSaved CSV files:")
    print("Telemetry:", TELEMETRY_FILE)
    print("Equipment:", EQUIPMENT_FILE)
    print("Maintenance:", MAINTENANCE_FILE)
    print("Failures:", FAILURE_FILE)


def display_summary(
    telemetry: pd.DataFrame,
    equipment: pd.DataFrame,
    maintenance: pd.DataFrame,
    failures: pd.DataFrame,
) -> None:
    print("\n" + "=" * 65)
    print("INDUSTRIAL AI MULTI-MACHINE DATASET GENERATION COMPLETED")
    print("=" * 65)
    print("Records per machine:", f"{RECORDS_PER_MACHINE:,}")
    print("Machines:", len(MACHINE_SCENARIOS))
    print("Total telemetry records:", f"{len(telemetry):,}")
    print("Sampling interval:", SAMPLING_INTERVAL)
    print("Start timestamp:", telemetry["timestamp"].min())
    print("End timestamp:", telemetry["timestamp"].max())

    print("\nRECORD COUNTS BY MACHINE")
    print(telemetry["machine_id"].value_counts().sort_index().to_string())

    print("\nOPERATING CONDITIONS BY MACHINE")
    print(pd.crosstab(
        telemetry["machine_id"], telemetry["condition"]
    ).to_string())

    print("\nFAULT MODES BY MACHINE")
    print(pd.crosstab(
        telemetry["machine_id"], telemetry["fault_mode"]
    ).to_string())

    print("\nFAILURE LABEL COUNTS BY MACHINE")
    print(telemetry.groupby("machine_id")["failure"]
          .value_counts().unstack(fill_value=0).to_string())

    print("\nANOMALY LABEL COUNTS BY MACHINE")
    print(telemetry.groupby("machine_id")["anomaly"]
          .value_counts().unstack(fill_value=0).to_string())

    sensor_columns = [
        "bearing_temperature", "motor_temperature", "vibration",
        "pressure", "flow", "rpm", "humidity", "motor_current",
        "energy_consumption", "ambient_temperature", "suction_pressure",
    ]
    print("\nMISSING SENSOR VALUES")
    print(telemetry[sensor_columns].isna().sum().to_string())

    print("\nOTHER DATASET COUNTS")
    print("Equipment metadata:", len(equipment))
    print("Maintenance records:", len(maintenance))
    print("Failure events:", len(failures))
    print("\nOutput directory:", DATA_ROOT)
    print("=" * 65)


def main() -> None:
    print("Starting multi-machine synthetic dataset generation.")
    print("WARNING: Existing CSV files with these names will be overwritten.")

    for directory in (
        TELEMETRY_DIR, EQUIPMENT_DIR, MAINTENANCE_DIR, FAILURE_DIR
    ):
        directory.mkdir(parents=True, exist_ok=True)

    timestamps = generate_timestamps()
    machine_frames = []

    for index, machine in enumerate(MACHINE_SCENARIOS):
        print(
            f"Generating {machine['machine_id']} "
            f"({machine['scenario']})..."
        )
        frame = generate_machine_telemetry(
            machine, timestamps, RANDOM_SEED + index
        )
        failure_times = [
            timestamps[i] for i in get_failure_indices(machine)
        ]
        frame = add_ml_labels(frame, machine, failure_times)

        missing_rng = np.random.default_rng(RANDOM_SEED + 100 + index)
        frame = introduce_missing_values(
            frame, missing_rng, missing_rate=0.01
        )
        machine_frames.append(frame)

    telemetry = pd.concat(machine_frames, ignore_index=True)
    telemetry = telemetry.sort_values(
        ["timestamp", "machine_id"]
    ).reset_index(drop=True)

    equipment = generate_equipment_metadata()
    maintenance = generate_maintenance_history(timestamps)
    failures = generate_failure_events(timestamps)

    validate_datasets(
        telemetry, equipment, maintenance, failures, timestamps
    )
    save_datasets(telemetry, equipment, maintenance, failures)
    display_summary(telemetry, equipment, maintenance, failures)


if __name__ == "__main__":
    main()
