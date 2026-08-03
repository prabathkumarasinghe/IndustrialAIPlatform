from app.forecasting.forecast import ForecastService


class ProphetModel:
    def __init__(self) -> None:
        self._forecast_service = ForecastService()

    def forecast(
        self,
        values: list[float],
        periods: int,
    ) -> list[float]:
        return self._forecast_service.predict(
            values=values,
            periods=periods,
        )
