
from typing import Any

from app.maintenance.health_score import (
    calculate_health_score,
)


class EquipmentHealthService:

    def calculate(
        self,
        machine_id: str,
        readings: dict[str, Any] | None = None,
        sensor_readings: dict[str, Any] | None = None,
        overdue_maintenance: bool = False,
        open_critical_alert: bool = False,
    ) -> dict[str, Any]:

        machine_key = machine_id.strip().upper()

        if not machine_key:
            raise ValueError("Machine ID is required.")

        sensor_data = readings or sensor_readings

        if not sensor_data:
            raise ValueError(
                "Sensor readings are required."
            )

        score, status, issues = calculate_health_score(
            readings=sensor_data,
            overdue_maintenance=overdue_maintenance,
            open_critical_alert=open_critical_alert,
        )

        temperature = float(sensor_data["temperature"])
        vibration = float(sensor_data["vibration"])

        shutdown_required = (
            temperature > 90
            or vibration > 10
        )

        if shutdown_required:
            recommendation = (
                "Stop operation and inspect immediately. "
                "Follow the approved site shutdown and "
                "lockout/tagout procedure."
            )

        elif status == "Critical":
            recommendation = (
                "Arrange urgent engineering inspection "
                "before continued operation."
            )

        elif status == "Poor":
            recommendation = (
                "Arrange maintenance and investigate "
                "the identified equipment issues."
            )

        elif status == "Degraded":
            recommendation = (
                "Continue monitoring and schedule "
                "preventive maintenance."
            )

        else:
            recommendation = (
                "Continue normal operation and routine monitoring."
            )

        return {
            "machine_id": machine_key,
            "health_score": score,
            "status": status,
            "issues": issues,
            "shutdown_required": shutdown_required,
            "recommendation": recommendation,
            "maintenance_status": {
                "overdue": overdue_maintenance,
                "verified": overdue_maintenance is not None,
            },
            "alert_status": {
                "open_critical": open_critical_alert,
                "verified": open_critical_alert is not None,
            },
        }
