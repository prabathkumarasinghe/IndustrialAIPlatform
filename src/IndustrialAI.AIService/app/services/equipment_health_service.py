
from typing import Any

from app.maintenance.health_score import (
    calculate_health_score,
    requires_emergency_shutdown,
)


class EquipmentHealthService:
    """
    Calculates equipment health using sensor readings,
    maintenance status, and critical alert status.
    """

    def calculate(
        self,
        machine_id: str,
        readings: dict[str, Any] | None = None,
        sensor_readings: dict[str, Any] | None = None,
        overdue_maintenance: bool | None = None,
        open_critical_alert: bool | None = None,
    ) -> dict[str, Any]:

        # 1. Validate machine ID
        if not isinstance(machine_id, str) or not machine_id.strip():
            raise ValueError(
                "A valid machine_id must be provided."
            )

        machine_key = machine_id.strip().upper()

        # 2. Select sensor readings
        if readings is not None:
            sensor_data = readings
        else:
            sensor_data = sensor_readings

        if not isinstance(sensor_data, dict) or not sensor_data:
            raise ValueError(
                "Sensor readings must be provided as a non-empty dictionary."
            )

        # 3. Validate maintenance and alert status
        if overdue_maintenance is not None and not isinstance(
            overdue_maintenance, bool
        ):
            raise ValueError(
                "overdue_maintenance must be True, False, or None."
            )

        if open_critical_alert is not None and not isinstance(
            open_critical_alert, bool
        ):
            raise ValueError(
                "open_critical_alert must be True, False, or None."
            )

        # 4. Calculate equipment health
        score, status, issues = calculate_health_score(
            readings=sensor_data,
            overdue_maintenance=overdue_maintenance,
            open_critical_alert=open_critical_alert,
        )

        # 5. Determine emergency shutdown using centralised rules
        shutdown_required = requires_emergency_shutdown(
            sensor_data
        )

        # 6. Generate maintenance recommendation
        if shutdown_required:
            recommendation = (
                "Immediate shutdown required. Follow the approved "
                "shutdown and lockout/tagout procedures. "
                "A qualified maintenance engineer must inspect "
                "the equipment before restart."
            )

        elif status == "Critical":
            recommendation = (
                "Critical equipment condition detected. "
                "Arrange an urgent maintenance inspection "
                "before continuing normal operation."
            )

        elif status == "Poor":
            recommendation = (
                "Equipment condition is poor. Schedule maintenance "
                "inspection and investigate the reported issues."
            )

        elif status == "Degraded":
            recommendation = (
                "Equipment condition is degraded. Increase monitoring "
                "and schedule preventive maintenance."
            )

        else:
            recommendation = (
                "Equipment is operating within the configured health "
                "limits. Continue monitoring and follow the routine "
                "maintenance schedule."
            )

        # 7. Return equipment health result
        # Existing API response fields are preserved.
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
