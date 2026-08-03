class SensorService:
    async def get_latest_readings(
        self,
        machine_id: str,
    ) -> dict:
        readings_by_machine = {
            "M-101": {
                "temperature": 96.5,
                "motor_temperature": 101.0,
                "vibration": 13.2,
                "pressure": 5.8,
                "flow_rate": 118.0,
                "rpm": 1447.0,
                "humidity": 48.0,
                "motor_current": 72.5,
                "energy_consumption": 38.4,
            },
            "M-102": {
                "temperature": 64.0,
                "motor_temperature": 78.0,
                "vibration": 3.2,
                "pressure": 6.1,
                "flow_rate": 126.0,
                "rpm": 1450.0,
                "humidity": 44.0,
                "motor_current": 58.0,
                "energy_consumption": 31.5,
            },
            "M-103": {
                "temperature": 81.0,
                "motor_temperature": 94.0,
                "vibration": 6.3,
                "pressure": 5.4,
                "flow_rate": 109.0,
                "rpm": 1410.0,
                "humidity": 51.0,
                "motor_current": 66.0,
                "energy_consumption": 35.8,
            },
        }

        machine_key = machine_id.upper()
        readings = readings_by_machine.get(machine_key)

        if readings is None:
            raise ValueError(
                f"No sensor readings found for {machine_id}."
            )

        return {
            "machine_id": machine_key,
            "timestamp": "2026-08-03T03:00:00Z",
            "readings": readings,
        }

    async def get_sensor_data(self, machine_id: str) -> dict:
        sensor_output = await self.get_latest_readings(machine_id)

        return sensor_output["readings"]

    async def get_historical_readings(
        self,
        machine_id: str,
    ) -> list[dict]:
        history_by_machine = {
            "M-101": [
                {"timestamp": "2026-08-02T21:00:00Z", "temperature": 82.0, "vibration": 5.8, "pressure": 6.4},
                {"timestamp": "2026-08-02T22:00:00Z", "temperature": 85.3, "vibration": 7.4, "pressure": 6.1},
                {"timestamp": "2026-08-02T23:00:00Z", "temperature": 89.5, "vibration": 9.2, "pressure": 5.9},
                {"timestamp": "2026-08-03T00:00:00Z", "temperature": 92.0, "vibration": 11.0, "pressure": 5.8},
                {"timestamp": "2026-08-03T03:00:00Z", "temperature": 96.5, "vibration": 13.2, "pressure": 5.8},
            ],
            "M-102": [
                {"timestamp": "2026-08-02T23:00:00Z", "temperature": 63.2, "vibration": 3.0, "pressure": 6.2},
                {"timestamp": "2026-08-03T00:00:00Z", "temperature": 63.5, "vibration": 3.1, "pressure": 6.2},
                {"timestamp": "2026-08-03T01:00:00Z", "temperature": 63.8, "vibration": 3.1, "pressure": 6.1},
                {"timestamp": "2026-08-03T02:00:00Z", "temperature": 63.9, "vibration": 3.2, "pressure": 6.1},
                {"timestamp": "2026-08-03T03:00:00Z", "temperature": 64.0, "vibration": 3.2, "pressure": 6.1},
            ],
            "M-103": [
                {"timestamp": "2026-08-02T23:00:00Z", "temperature": 76.0, "vibration": 4.8, "pressure": 5.8},
                {"timestamp": "2026-08-03T00:00:00Z", "temperature": 78.0, "vibration": 5.2, "pressure": 5.7},
                {"timestamp": "2026-08-03T01:00:00Z", "temperature": 79.2, "vibration": 5.8, "pressure": 5.6},
                {"timestamp": "2026-08-03T02:00:00Z", "temperature": 80.0, "vibration": 6.0, "pressure": 5.5},
                {"timestamp": "2026-08-03T03:00:00Z", "temperature": 81.0, "vibration": 6.3, "pressure": 5.4},
            ],
        }

        machine_key = machine_id.upper()
        history = history_by_machine.get(machine_key)

        if history is None:
            raise ValueError(
                f"No sensor history found for {machine_id}."
            )

        return history

    def get_all_machines(self) -> list[str]:
        return ["M-101", "M-102", "M-103"]

    def update_sensor_data(self, machine_id: str, data: dict) -> None:
        raise NotImplementedError(
            "Synthetic sensor readings are fixed for this test scenario."
        )
