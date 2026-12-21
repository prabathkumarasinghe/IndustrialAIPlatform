
from app.schemas.prediction_request import PredictionRequest
from app.schemas.remaining_life_response import RemainingLifeResponse


def estimate_remaining_life(
    request: PredictionRequest,
    failure_probability: float,
) -> RemainingLifeResponse:
    """
    Estimate remaining useful life using configured rules.

    Important:
        This is a rule-based heuristic, not a validated
        remaining useful life prediction model.
    """

    temperature = request.temperature
    vibration = request.vibration

    estimated_hours = None
    range_text = "No immediate RUL limit identified"
    estimation_rule = "NoThresholdTriggered"

    # Rule 1: Critical temperature and vibration.
    if temperature > 90 and vibration > 10:
        estimated_hours = 6
        range_text = "2-8 hours"
        estimation_rule = "CriticalTemperatureAndVibration"

    # Rule 2: High temperature and vibration.
    elif temperature > 85 and vibration > 7.1:
        estimated_hours = 18
        range_text = "12-24 hours"
        estimation_rule = "HighTemperatureAndVibration"

    # Rule 3: High failure probability.
    elif failure_probability >= 0.75:
        estimated_hours = 48
        range_text = "24-72 hours"
        estimation_rule = "HighFailureProbability"

    # Rule 4: Moderate failure probability.
    elif failure_probability >= 0.50:
        estimated_hours = 168
        range_text = "3-7 days"
        estimation_rule = "ModerateFailureProbability"

    return RemainingLifeResponse(
        estimated_hours=estimated_hours,
        range_text=range_text,
        confidence=None,
        estimation_method="RuleBasedHeuristic",
        validation_status="NotValidated",
        estimation_rule=estimation_rule,
    )


class RemainingLifeService:

    def estimate(
        self,
        request: PredictionRequest,
        failure_probability: float = 0.0,
    ) -> RemainingLifeResponse:

        return estimate_remaining_life(
            request=request,
            failure_probability=failure_probability,
        )
