from app.schemas.prediction_request import PredictionRequest
from app.schemas.remaining_life_response import RemainingLifeResponse


def estimate_remaining_life(
    request: PredictionRequest,
    failure_probability: float,
) -> RemainingLifeResponse:
    temperature = request.temperature
    vibration = request.vibration

    if temperature > 90 and vibration > 10:
        return RemainingLifeResponse(
            estimated_hours=6,
            range_text="2-8 hours",
            confidence=0.90,
        )

    if temperature > 85 and vibration > 7.1:
        return RemainingLifeResponse(
            estimated_hours=18,
            range_text="12-24 hours",
            confidence=0.80,
        )

    if failure_probability >= 0.75:
        return RemainingLifeResponse(
            estimated_hours=48,
            range_text="24-72 hours",
            confidence=0.65,
        )

    if failure_probability >= 0.50:
        return RemainingLifeResponse(
            estimated_hours=168,
            range_text="3-7 days",
            confidence=0.55,
        )

    return RemainingLifeResponse(
        estimated_hours=None,
        range_text="No immediate RUL limit identified",
        confidence=max(
            failure_probability,
            1.0 - failure_probability,
        ),
    )


class RemainingLifeService:
    def estimate(self, request):
        failure_probability = getattr(
            request,
            "failure_probability",
            0.0,
        )

        return estimate_remaining_life(
            request=request,
            failure_probability=failure_probability,
        )
