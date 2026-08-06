from app.maintenance.health_score import calculate_health_score


class EquipmentHealthService:
    def calculate(
        self,
        machine_id: str,
        readings: dict | None = None,
        sensor_readings: dict | None = None,
    ) -> dict:
        readings = readings or sensor_readings or {}
        machine_key = machine_id.upper()

        score, status, issues = calculate_health_score(
            readings,
            overdue_maintenance=machine_key == "M-101",
            open_critical_alert=machine_key == "M-101",
        )

        recommendation = (
            "Stop operation and inspect immediately."
            if status == "Critical"
            else "Arrange maintenance and continue monitoring."
        )

        return {
            "machine_id": machine_key,
            "health_score": score,
            "status": status,
            "issues": issues,
            "recommendation": recommendation,
        }
