from typing import Dict, List


class SensorService:
    """
    Simulates reading live sensor data.
    In later phases this will read from Azure SQL,
    IoT Hub, or an API.
    """

    def __init__(self):
        self.sensor_data = {
            "M-101": {
                "temperature": 92.5,
                "vibration": 8.4,
                "pressure": 125.0,
                "rpm": 1480,
                "humidity": 48.0,
            },
            "M-102": {
                "temperature": 65.2,
                "vibration": 3.1,
                "pressure": 98.0,
                "rpm": 1500,
                "humidity": 42.0,
            },
        }

    def get_sensor_data(self, machine_id: str) -> Dict:
        """
        Return sensor readings for a machine.
        """
        return self.sensor_data.get(
            machine_id,
            {
                "temperature": 0.0,
                "vibration": 0.0,
                "pressure": 0.0,
                "rpm": 0,
                "humidity": 0.0,
            },
        )

    def get_all_machines(self) -> List[str]:
        """
        Return all available machine IDs.
        """
        return list(self.sensor_data.keys())

    def update_sensor_data(self, machine_id: str, data: Dict):
        """
        Update sensor readings.
        """
        self.sensor_data[machine_id] = data