def calculate_health_score(
    readings: dict,
    overdue_maintenance: bool = False,
    open_critical_alert: bool = False,
) -> tuple[int, str, list[str]]:
    score = 100
    issues: list[str] = []

    temperature = float(readings.get("temperature", 0))
    vibration = float(readings.get("vibration", 0))
    pressure = float(readings.get("pressure", 0))
    flow_rate = float(readings.get("flow_rate", 0))
    motor_temperature = float(
        readings.get("motor_temperature", 0)
    )
    motor_current = float(
        readings.get("motor_current", 0)
    )

    if temperature > 85:
        score -= 25
        issues.append("Critical bearing temperature.")
    elif temperature > 75:
        score -= 10
        issues.append("Elevated bearing temperature.")

    if vibration > 7.1:
        score -= 25
        issues.append("Critical vibration.")
    elif vibration > 4.5:
        score -= 10
        issues.append("Elevated vibration.")

    if pressure < 5.0 or pressure > 7.0:
        score -= 15
        issues.append("Pressure outside operating limits.")

    if flow_rate < 100 or flow_rate > 145:
        score -= 15
        issues.append("Flow rate outside operating limits.")

    if motor_temperature > 105:
        score -= 20
        issues.append("Critical motor temperature.")
    elif motor_temperature > 90:
        if not (temperature > 90 or vibration > 10):
            score -= 10
        issues.append("Elevated motor temperature.")

    if motor_current > 80:
        score -= 10
        issues.append("High motor current.")

    if temperature > 90:
        score -= 10
        issues.append(
            "Bearing temperature exceeds the shutdown threshold."
        )

    if vibration > 10:
        score -= 10
        issues.append(
            "Vibration exceeds the shutdown threshold."
        )

    if overdue_maintenance:
        score -= 10
        issues.append("High-priority maintenance is overdue.")

    if open_critical_alert:
        score -= 10
        issues.append("A critical alert is open.")

    score = max(0, min(100, score))

    if score >= 80:
        status = "Healthy"
    elif score >= 60:
        status = "Degraded"
    elif score >= 40:
        status = "Poor"
    else:
        status = "Critical"

    return score, status, issues


class HealthScoreService:
    def calculate(self, request):
        readings = (
            request
            if isinstance(request, dict)
            else request.model_dump()
        )
        score, status, issues = calculate_health_score(readings)

        return {
            "health_score": score,
            "status": status,
            "issues": issues,
        }
