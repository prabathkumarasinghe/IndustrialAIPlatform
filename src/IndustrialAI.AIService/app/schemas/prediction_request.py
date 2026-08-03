from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    machine_id: str = Field(min_length=1)

    temperature: float
    vibration: float
    pressure: float
    rpm: float

    humidity: float | None = None
    flow_rate: float | None = None
    motor_temperature: float | None = None
