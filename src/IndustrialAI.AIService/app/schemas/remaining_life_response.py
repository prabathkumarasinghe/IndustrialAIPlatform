from pydantic import BaseModel


class RemainingLifeResponse(BaseModel):
    estimated_hours: float | None = None
    range_text: str
    confidence: float
