
from pydantic import BaseModel, Field

from app.schemas.anomaly_response import AnomalyResponse
from app.schemas.remaining_life_response import RemainingLifeResponse


class PredictionResponse(BaseModel):
    machine_id: str

    anomaly: AnomalyResponse

    equipment_failure: bool
    failure_probability: float
    prediction_confidence: float | None = None

    failure_mode: str | None = None

    remaining_useful_life: RemainingLifeResponse

    maintenance_priority: str

    recommendations: list[str] = Field(default_factory=list)
    required_spare_parts: list[str] = Field(default_factory=list)
    estimated_downtime_hours: float | None = None
    maintenance_decision: dict = Field(default_factory=dict)
