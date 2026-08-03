from typing import Any

from pydantic import BaseModel


class ForecastResponse(BaseModel):
    machine_id: str | None = None
    metric: str | None = None
    forecast_horizon_hours: int | None = None
    values: list[dict[str, Any]] | None = None
    trend: str | None = None
    threshold_breach_expected: bool | None = None
    forecast: list[float] | None = None
