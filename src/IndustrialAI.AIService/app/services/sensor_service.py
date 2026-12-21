
import csv
from pathlib import Path
from typing import Any


class SensorService:

    def __init__(self) -> None:
        # IndustrialAI.AIService/data/telemetry/
        self._csv_path = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "telemetry"
            / "m101_sensor_telemetry.csv"
        )

        # Cache dataset to avoid repeated CSV reads.
        self._cached_rows: list[dict[str, Any]] | None = None

    # --------------------------------------------------
    # 1. LOAD DATASET
    # --------------------------------------------------

    def _load_data(self) -> list[dict[str, Any]]:

        if self._cached_rows is not None:
            return self._cached_rows

        if not self._csv_path.exists():
            raise FileNotFoundError(
                f"Sensor dataset not found: {self._csv_path}"
            )

        with self._csv_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)
            self._cached_rows = list(reader)

        if not self._cached_rows:
            raise ValueError(
                "The sensor telemetry dataset is empty."
            )

        return self._cached_rows

    # --------------------------------------------------
    # 2. EXTRACT SENSOR VALUES
    # --------------------------------------------------

    @staticmethod
    def _get_value(
        row: dict[str, Any],
        *column_names: str
    ) -> Any:

        for column in column_names:

            value = row.get(column)

            if value is not None and str(value).strip() != "":

                try:
                    return float(value)

                except (ValueError, TypeError):
                    return value

        return None

    @staticmethod
    def _build_readings(
        row: dict[str, Any]
    ) -> dict[str, Any]:

        readings = {

            "temperature": SensorService._get_value(
                row,
                "bearing_temperature",
                "temperature"
            ),

            "motor_temperature": SensorService._get_value(
                row,
                "motor_temperature"
            ),

            "vibration": SensorService._get_value(
                row,
                "vibration"
            ),

            "pressure": SensorService._get_value(
                row,
                "pressure"
            ),

            "flow_rate": SensorService._get_value(
                row,
                "flow",
                "flow_rate"
            ),

            "rpm": SensorService._get_value(
                row,
                "rpm"
            ),

            "humidity": SensorService._get_value(
                row,
                "humidity"
            ),

            "motor_current": SensorService._get_value(
                row,
                "motor_current"
            ),

            "energy_consumption": SensorService._get_value(
                row,
                "energy_consumption"
            ),
        }

        # Include available dataset labels.
        for label in (
            "operating_condition",
            "condition",
            "health_status",
            "failure",
            "failure_label",
        ):

            if row.get(label) not in (None, ""):
                readings[label] = row[label]

        return readings

    # --------------------------------------------------
    # 3. GET MACHINE RECORDS
    # --------------------------------------------------

    def _get_machine_rows(
        self,
        machine_id: str
    ) -> list[dict[str, Any]]:

        machine_key = machine_id.strip().upper()

        rows = [
            row
            for row in self._load_data()
            if (row.get("machine_id") or "").strip().upper()
            == machine_key
        ]

        if not rows:
            raise ValueError(
                f"No sensor data found for machine {machine_key}. "
                "Check whether this machine exists in the CSV dataset."
            )

        # Sort chronologically.
        rows.sort(
            key=lambda row: row.get("timestamp", "")
        )

        return rows

    # --------------------------------------------------
    # 4. GET LATEST SENSOR READINGS
    # --------------------------------------------------

    async def get_latest_readings(
        self,
        machine_id: str
    ) -> dict:

        machine_key = machine_id.strip().upper()
        rows = self._get_machine_rows(machine_key)

        latest_row = rows[-1]

        return {
            "machine_id": machine_key,
            "timestamp": latest_row.get("timestamp"),
            "readings": self._build_readings(latest_row),
        }

    # --------------------------------------------------
    # 5. GET SENSOR DATA
    # --------------------------------------------------

    async def get_sensor_data(
        self,
        machine_id: str
    ) -> dict:

        sensor_output = await self.get_latest_readings(
            machine_id
        )

        return sensor_output["readings"]

    # --------------------------------------------------
    # 6. GET HISTORICAL READINGS
    # --------------------------------------------------

    async def get_historical_readings(
        self,
        machine_id: str,
        limit: int = 100
    ) -> list[dict]:

        if limit < 1:
            raise ValueError(
                "Limit must be greater than zero."
            )

        rows = self._get_machine_rows(machine_id)
        selected_rows = rows[-limit:]

        history = []

        for row in selected_rows:

            history.append({
                "timestamp": row.get("timestamp"),
                **self._build_readings(row),
            })

        return history

    # --------------------------------------------------
    # 7. GET HISTORICAL TELEMETRY
    #    Used by anomaly detection and feature engineering.
    # --------------------------------------------------

    async def get_historical_telemetry(
        self,
        machine_id: str,
        limit: int = 40
    ) -> list[dict[str, Any]]:

        if limit < 37:
            raise ValueError(
                "At least 37 telemetry records are required "
                "to calculate the three-hour time-series features."
            )

        machine_key = machine_id.strip().upper()
        rows = self._get_machine_rows(machine_key)
        selected_rows = rows[-limit:]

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

        history = []

        for row in selected_rows:

            # IMPORTANT: machine_id is required by
            # FeatureEngineering.create_time_series_features().
            telemetry = {
                "machine_id": machine_key,
                "timestamp": row.get("timestamp"),
            }

            for column in sensor_columns:

                value = row.get(column)

                if value is None or str(value).strip() == "":
                    telemetry[column] = None
                    continue

                try:
                    telemetry[column] = float(value)

                except (ValueError, TypeError) as exc:
                    raise ValueError(
                        f"Invalid numeric value in column "
                        f"'{column}': {value}"
                    ) from exc

            history.append(telemetry)

        return history

    # --------------------------------------------------
    # 8. GET ALL MACHINES
    # --------------------------------------------------

    def get_all_machines(self) -> list[str]:

        rows = self._load_data()

        machine_ids = {
            (row.get("machine_id") or "").strip().upper()
            for row in rows
            if row.get("machine_id")
        }

        return sorted(machine_ids)

    # --------------------------------------------------
    # 9. UPDATE SENSOR DATA
    # --------------------------------------------------

    def update_sensor_data(
        self,
        machine_id: str,
        data: dict
    ) -> None:

        raise NotImplementedError(
            "The CSV dataset is currently read-only."
        )
