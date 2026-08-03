from datetime import datetime


class MaintenanceService:
    async def get_history(
        self,
        machine_id: str,
    ) -> dict:
        records = {
            "M-101": [
                {
                    "date": "2026-07-20",
                    "type": "Inspection",
                    "description": (
                        "Vibration increased from 5.8 to "
                        "7.4 mm/s RMS."
                    ),
                    "status": "Follow-up required",
                },
                {
                    "date": "2026-06-30",
                    "type": "Lubrication Service",
                    "description": (
                        "Darkened grease and bearing noise observed."
                    ),
                    "status": "Completed",
                },
                {
                    "date": "2026-05-15",
                    "type": "Alignment Check",
                    "description": (
                        "Minor coupling misalignment corrected."
                    ),
                    "status": "Completed",
                },
                {
                    "date": "2026-03-10",
                    "type": "Bearing Inspection",
                    "description": (
                        "Early wear marks found on drive-end bearing."
                    ),
                    "status": "Monitor",
                },
            ]
        }

        machine_key = machine_id.upper()
        machine_records = records.get(
            machine_key,
            [],
        )

        overdue_actions = [
            {
                "action": "Replace drive-end bearing",
                "due_date": "2026-07-25",
                "priority": "High",
            }
        ] if machine_key == "M-101" else []

        return {
            "machine_id": machine_key,
            "maintenance_records": machine_records,
            "overdue_actions": overdue_actions,
            "analysis": self._analyse_history(
                machine_records,
                overdue_actions,
            ),
        }

    async def get_last_maintenance(self, machine_id: str):
        history = await self.get_history(machine_id)
        records = history["maintenance_records"]

        if not records:
            return None

        return records[0]

    async def days_since_last_maintenance(self, machine_id: str):
        last = await self.get_last_maintenance(machine_id)

        if last is None:
            return None

        last_date = datetime.strptime(last["date"], "%Y-%m-%d")

        return (datetime.now() - last_date).days

    async def recommend(self, machine_id: str) -> str:
        days = await self.days_since_last_maintenance(machine_id)

        if days is None:
            return "No maintenance history found."

        if days > 180:
            return "Maintenance is overdue."

        if days > 90:
            return "Schedule maintenance soon."

        return "Maintenance status is normal."

    @staticmethod
    def _analyse_history(
        records: list[dict],
        overdue_actions: list[dict],
    ) -> dict:
        history_text = " ".join(
            record.get("description", "").lower()
            for record in records
        )
        completed_work = [
            record
            for record in records
            if record.get("status") == "Completed"
        ]

        return {
            "problem_happened_before": any(
                term in history_text
                for term in ("vibration", "bearing", "noise")
            ),
            "bearing_inspected": "bearing" in history_text,
            "vibration_increasing": "vibration increased" in history_text,
            "replacement_overdue": any(
                action.get("action") == "Replace drive-end bearing"
                for action in overdue_actions
            ),
            "completed_work": completed_work,
        }
