from datetime import datetime
from typing import List, Dict


class MaintenanceService:
    """
    Provides maintenance history and recommendations.
    Replace with a database lookup in future phases.
    """

    def __init__(self):
        self.records = {
            "M-101": [
                {
                    "date": "2026-04-12",
                    "type": "Preventive Maintenance",
                    "description": "Replaced cooling fan."
                },
                {
                    "date": "2026-02-20",
                    "type": "Inspection",
                    "description": "Checked motor bearings."
                }
            ],
            "M-102": [
                {
                    "date": "2026-05-01",
                    "type": "Repair",
                    "description": "Replaced hydraulic pump."
                }
            ]
        }

    def get_history(self, machine_id: str) -> List[Dict]:
        """
        Return maintenance history for a machine.
        """
        return self.records.get(machine_id, [])

    def get_last_maintenance(self, machine_id: str):
        history = self.get_history(machine_id)

        if not history:
            return None

        return history[0]

    def days_since_last_maintenance(self, machine_id: str):
        last = self.get_last_maintenance(machine_id)

        if last is None:
            return None

        last_date = datetime.strptime(last["date"], "%Y-%m-%d")

        return (datetime.now() - last_date).days

    def recommend(self, machine_id: str) -> str:
        days = self.days_since_last_maintenance(machine_id)

        if days is None:
            return "No maintenance history found."

        if days > 180:
            return "Maintenance is overdue."

        if days > 90:
            return "Schedule maintenance soon."

        return "Maintenance status is normal."