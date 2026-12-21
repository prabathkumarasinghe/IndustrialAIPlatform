
from pydantic import BaseModel, Field


class RemainingLifeResponse(BaseModel):
    estimated_hours: float | None = None

    range_text: str

    # No calibrated confidence is currently available.
    confidence: float | None = None

    estimation_method: str = Field(
        default="RuleBasedHeuristic"
    )

    validation_status: str = Field(
        default="NotValidated"
    )

    estimation_rule: str = Field(
        default="NoThresholdTriggered"
    )
