from typing import Any


class EquipmentHealthService:
    """
    Calculates an equipment health score and status using sensor readings.
    """

    def calculate_health(
        self,
        temperature: float,
        vibration: float,
        pressure: float | None = None,
    ) -> dict[str, Any]:
        health_score = 100.0
        issues: list[str] = []

        # Temperature evaluation
        if temperature >= 100:
            health_score -= 40
            issues.append("Critical temperature detected.")
        elif temperature >= 85:
            health_score -= 25
            issues.append("High temperature detected.")
        elif temperature >= 70:
            health_score -= 10
            issues.append("Temperature is above the normal range.")

        # Vibration evaluation
        if vibration >= 12:
            health_score -= 40
            issues.append("Critical vibration detected.")
        elif vibration >= 8:
            health_score -= 25
            issues.append("High vibration detected.")
        elif vibration >= 5:
            health_score -= 10
            issues.append("Vibration is above the normal range.")

        # Pressure evaluation
        if pressure is not None:
            if pressure >= 150:
                health_score -= 20
                issues.append("Pressure is critically high.")
            elif pressure >= 120:
                health_score -= 10
                issues.append("Pressure is above the normal range.")
            elif pressure <= 20:
                health_score -= 15
                issues.append("Pressure is critically low.")

        health_score = max(0.0, min(100.0, health_score))
        status = self._get_status(health_score)

        return {
            "health_score": round(health_score, 2),
            "status": status,
            "temperature": temperature,
            "vibration": vibration,
            "pressure": pressure,
            "issues": issues,
            "recommendation": self._get_recommendation(status),
        }

    @staticmethod
    def _get_status(health_score: float) -> str:
        if health_score >= 80:
            return "Healthy"

        if health_score >= 60:
            return "Warning"

        if health_score >= 40:
            return "Critical"

        return "Failure Risk"

    @staticmethod
    def _get_recommendation(status: str) -> str:
        recommendations = {
            "Healthy": "Equipment is operating normally. Continue regular monitoring.",
            "Warning": "Inspect the equipment and increase monitoring frequency.",
            "Critical": "Schedule maintenance as soon as possible.",
            "Failure Risk": "Stop the equipment safely and perform an immediate inspection.",
        }

        return recommendations[status]