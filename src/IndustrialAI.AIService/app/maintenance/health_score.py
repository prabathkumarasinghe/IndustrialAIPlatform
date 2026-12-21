
from typing import Any


def _get_numeric_value(
    readings: dict[str, Any],
    key: str,
) -> float:
    """
    Safely retrieve a numeric sensor value.

    Missing or invalid readings raise an error instead
    of silently being treated as zero.
    """

    value = readings.get(key)

    if value is None:
        raise ValueError(
            f"Required sensor reading '{key}' is missing."
        )

    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Invalid numeric value for sensor '{key}': {value}"
        ) from exc


def calculate_health_score(
    readings: dict[str, Any],
    overdue_maintenance: bool = False,
    open_critical_alert: bool = False,
) -> tuple[int, str, list[str]]:
    """
    Calculate equipment health using sensor readings
    and verified maintenance/alert information.

    Safety shutdown conditions are evaluated separately
    from the numerical health score.
    """

    if not isinstance(readings, dict):
        raise ValueError("Sensor readings must be a dictionary.")

    score = 100
    issues: list[str] = []

    temperature = _get_numeric_value(
        readings, "temperature"
    )

    vibration = _get_numeric_value(
        readings, "vibration"
    )

    pressure = _get_numeric_value(
        readings, "pressure"
    )

    flow_rate = _get_numeric_value(
        readings, "flow_rate"
    )

    motor_temperature = _get_numeric_value(
        readings, "motor_temperature"
    )

    motor_current = _get_numeric_value(
        readings, "motor_current"
    )

    # 1. Bearing temperature
    if temperature > 85:
        score -= 25
        issues.append("Critical bearing temperature.")

    elif temperature > 75:
        score -= 10
        issues.append("Elevated bearing temperature.")

    # 2. Vibration
    if vibration > 7.1:
        score -= 25
        issues.append("Critical vibration.")

    elif vibration > 4.5:
        score -= 10
        issues.append("Elevated vibration.")

    # 3. Pressure
    if pressure < 5.0 or pressure > 7.0:
        score -= 15
        issues.append("Pressure outside operating limits.")

    # 4. Flow rate
    if flow_rate < 100 or flow_rate > 145:
        score -= 15
        issues.append("Flow rate outside operating limits.")

    # 5. Motor temperature
    if motor_temperature > 105:
        score -= 20
        issues.append("Critical motor temperature.")

    elif motor_temperature > 90:
        score -= 10
        issues.append("Elevated motor temperature.")

    # 6. Motor current
    if motor_current > 80:
        score -= 10
        issues.append("High motor current.")

    # 7. Maintenance evidence
    if overdue_maintenance:
        score -= 10
        issues.append("High-priority maintenance is overdue.")

    # 8. Critical alert evidence
    if open_critical_alert:
        score -= 10
        issues.append("A critical alert is open.")

    score = max(0, min(100, score))

    # Safety thresholds are independent of the score.
    shutdown_required = (
        temperature > 90
        or vibration > 10
    )

    if shutdown_required:
        issues.append(
            "A sensor reading exceeds a shutdown threshold."
        )

    # Numerical health classification
    if score >= 80:
        status = "Healthy"

    elif score >= 60:
        status = "Degraded"

    elif score >= 40:
        status = "Poor"

    else:
        status = "Critical"

    # Safety override
    if shutdown_required:
        status = "Critical"

    return score, status, issues
