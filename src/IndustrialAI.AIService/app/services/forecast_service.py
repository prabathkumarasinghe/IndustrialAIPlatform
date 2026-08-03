from app.forecasting.forecast import ForecastService as ForecastEngine


class ForecastService:
    def __init__(self):
        self.engine = ForecastEngine()

    def forecast(self, request):
        values = self.engine.predict(
            request.values,
            request.periods,
        )

        return {
            "forecast": values
        }

    def forecast_machine_metric(
        self,
        machine_id: str,
        metric: str,
        hours: int,
        history: list[dict] | None = None,
    ) -> dict:
        history = history or self._default_history(machine_id)
        observed_values = [
            float(item[metric])
            for item in history
            if metric in item
        ]
        predicted_values = self.engine.predict(
            values=observed_values,
            periods=hours,
        )
        values = [
            {
                "hour": index,
                "predicted_value": value,
            }
            for index, value in enumerate(
                predicted_values,
                start=1,
            )
        ]
        trend = self._trend(observed_values, predicted_values)

        return {
            "machine_id": machine_id.upper(),
            "metric": metric,
            "forecast_horizon_hours": hours,
            "values": values,
            "trend": trend,
            "threshold_breach_expected": self._threshold_breach_expected(
                metric=metric,
                values=predicted_values,
            ),
            "history": history,
        }

    @staticmethod
    def _trend(
        observed_values: list[float],
        predicted_values: list[float],
    ) -> str:
        values = observed_values + predicted_values

        if len(values) < 2:
            return "Stable"

        if values[-1] > values[0]:
            return "Increasing"

        if values[-1] < values[0]:
            return "Decreasing"

        return "Stable"

    @staticmethod
    def _threshold_breach_expected(
        metric: str,
        values: list[float],
    ) -> bool:
        thresholds = {
            "temperature": 90.0,
            "motor_temperature": 105.0,
            "vibration": 7.1,
            "pressure_low": 5.0,
            "pressure_high": 7.0,
        }

        if metric == "pressure":
            return any(
                value < thresholds["pressure_low"]
                or value > thresholds["pressure_high"]
                for value in values
            )

        threshold = thresholds.get(metric)

        if threshold is None:
            return False

        return any(value > threshold for value in values)

    @staticmethod
    def _default_history(machine_id: str) -> list[dict]:
        if machine_id.upper() == "M-101":
            return [
                {"timestamp": "2026-08-02T21:00:00Z", "temperature": 82.0},
                {"timestamp": "2026-08-02T22:00:00Z", "temperature": 85.3},
                {"timestamp": "2026-08-02T23:00:00Z", "temperature": 89.5},
                {"timestamp": "2026-08-03T00:00:00Z", "temperature": 92.0},
                {"timestamp": "2026-08-03T03:00:00Z", "temperature": 96.5},
            ]

        return []
