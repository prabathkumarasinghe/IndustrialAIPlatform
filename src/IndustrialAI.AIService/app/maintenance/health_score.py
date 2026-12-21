
import math
from typing import Any


def calculate_health_score(
    readings: dict[str, Any],
    overdue_maintenance: bool | None = None,
    open_critical_alert: bool | None = None,
) -> tuple[int, str, list[str]]:
    """
    Calculate equipment health score and status.

    Existing scoring thresholds and return contract are preserved.

    Returns:
        tuple:
            health_score: int
            status: str
            issues: list[str]
    """

    # 1. Validate sensor readings
    if not isinstance(readings, dict) or not readings:
        raise ValueError("Sensor readings must be provided.")

    required_readings = ["temperature", "vibration"]

    validated_readings: dict[str, float] = {}

    for key in required_readings:
        if key not in readings:
            raise ValueError(
                f"Missing required sensor reading: {key}"
            )

        try:
            value = float(readings[key])
        except (TypeError, ValueError):
            raise ValueError(
                f"Invalid sensor reading: {key}"
            ) from None

        if not math.isfinite(value):
            raise ValueError(
                f"Sensor reading must be finite: {key}"
            )

        validated_readings[key] = value

    # 2. Validate optional motor current
    if "motor_current" in readings:
        try:
            motor_current = float(readings["motor_current"])
        except (TypeError, ValueError):
            raise ValueError(
                "Invalid motor_current reading."
            ) from None

        if not math.isfinite(motor_current):
            raise ValueError(
                "Invalid motor_current reading."
            )

        validated_readings["motor_current"] = motor_current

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

    temperature = validated_readings["temperature"]
    vibration = validated_readings["vibration"]

    score = 100
    issues: list[str] = []

    # 4. Temperature assessment
    if temperature > 85:
        score -= 25
        issues.append(
            "High equipment temperature detected."
        )
    elif temperature > 75:
        score -= 10
        issues.append(
            "Equipment temperature is elevated."
        )

    # 5. Vibration assessment
    if vibration > 7.1:
        score -= 25
        issues.append(
            "High vibration detected."
        )
    elif vibration > 4.5:
        score -= 10
        issues.append(
            "Vibration level is elevated."
        )

    # 6. Motor current assessment
    if "motor_current" in validated_readings:
        motor_current = validated_readings["motor_current"]

        if motor_current > 80:
            score -= 10
            issues.append(
                "High motor current detected."
            )
    else:
        issues.append(
            "Motor current reading is unavailable."
        )

    # 7. Missing sensor information
    if "flow_rate" not in readings:
        issues.append(
            "Flow rate reading is unavailable."
        )

    if "motor_temperature" not in readings:
        issues.append(
            "Motor temperature reading is unavailable."
        )

    # 8. Pressure assessment
    # Pressure remains unscored until units and thresholds
    # are confirmed for the equipment.
    if "pressure" in readings:
        issues.append(
            "Pressure reading requires unit and threshold verification."
        )
    else:
        issues.append(
            "Pressure reading is unavailable."
        )

    # 9. Maintenance status
    if overdue_maintenance is True:
        score -= 10
        issues.append(
            "Maintenance is overdue."
        )
    elif overdue_maintenance is None:
        issues.append(
            "Maintenance status not verified."
        )

    # 10. Critical alert status
    if open_critical_alert is True:
        score -= 10
        issues.append(
            "An open critical alert exists."
        )
    elif open_critical_alert is None:
        issues.append(
            "Critical alert status not verified."
        )

    # 11. Clamp score between 0 and 100
    score = max(0, min(100, score))

    # 12. Emergency shutdown assessment
    # Preserve existing thresholds.
    shutdown_required = (
        temperature > 90 or vibration > 10
    )

    # 13. Determine equipment health status
    if shutdown_required:
        status = "Critical"
    elif score >= 80:
        status = "Healthy"
    elif score >= 60:
        status = "Degraded"
    elif score >= 40:
        status = "Poor"
    else:
        status = "Critical"

    return score, status, issues


def requires_emergency_shutdown(
    readings: dict[str, Any],
) -> bool:
    """
    Determine whether configured emergency thresholds are exceeded.

    This function uses the same validated readings and thresholds
    as calculate_health_score().
    """

    if not isinstance(readings, dict) or not readings:
        raise ValueError("Sensor readings must be provided.")

    required_readings = ["temperature", "vibration"]

    values: dict[str, float] = {}

    for key in required_readings:
        if key not in readings:
            raise ValueError(
                f"Missing required sensor reading: {key}"
            )

        try:
            value = float(readings[key])
        except (TypeError, ValueError):
            raise ValueError(
                f"Invalid sensor reading: {key}"
            ) from None

        if not math.isfinite(value):
            raise ValueError(
                f"Sensor reading must be finite: {key}"
            )

        values[key] = value

    return (
        values["temperature"] > 90
        or values["vibration"] > 10
    )
