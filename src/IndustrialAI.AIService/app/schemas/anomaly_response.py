from pydantic import BaseModel


class AnomalyResponse(BaseModel):
    detected: bool
    score: float | None = None
    severity: str
