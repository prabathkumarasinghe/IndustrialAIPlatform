from app.maintenance.health_score import calculate_health_score


class EquipmentHealthService:
    def calculate(
        self,
        machine_id: str,
        readings: dict | None = None,
        sensor_readings: dict | None = None,
    ) -> dict:
        readings = readings or sensor_readings or {}

        score, status, issues = calculate_health_score(
            readings,
            overdue_maintenance=True,
            open_critical_alert=True,
        )

        recommendation = (
            "Stop operation and inspect immediately."
            if status == "Critical"
            else "Arrange maintenance and continue monitoring."
        )

        return {
            "machine_id": machine_id,
            "health_score": score,
            "status": status,
            "issues": issues,
            "recommendation": recommendation,
        }
