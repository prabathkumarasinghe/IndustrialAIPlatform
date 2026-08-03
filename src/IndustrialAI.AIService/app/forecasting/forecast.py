class ForecastService:
    def predict(
        self,
        values: list[float],
        periods: int,
    ) -> list[float]:
        if not values:
            return [0.0 for _ in range(periods)]

        if len(values) == 1:
            return [round(values[0], 2) for _ in range(periods)]

        slope = (values[-1] - values[0]) / (len(values) - 1)

        return [
            round(values[-1] + slope * hour, 2)
            for hour in range(1, periods + 1)
        ]
