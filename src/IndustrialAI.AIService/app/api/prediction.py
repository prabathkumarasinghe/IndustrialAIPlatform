
from fastapi import APIRouter, Depends, HTTPException

from app.schemas.prediction_request import PredictionRequest
from app.schemas.prediction_response import PredictionResponse
from app.services.prediction_service import PredictionService


router = APIRouter(
    prefix="/api/prediction",
    tags=["Prediction"],
)


def get_prediction_service() -> PredictionService:
    return PredictionService()


@router.post(
    "/predictive-maintenance",
    response_model=PredictionResponse,
)
async def predictive_maintenance(
    request: PredictionRequest,
    service: PredictionService = Depends(
        get_prediction_service
    ),
) -> PredictionResponse:
    try:
        # Await the asynchronous prediction method.
        result = await service.predict(request)

        return result

    except ValueError as exception:
        raise HTTPException(
            status_code=400,
            detail=str(exception),
        ) from exception

    except Exception as exception:
        raise HTTPException(
            status_code=500,
            detail=(
                "Predictive-maintenance analysis failed: "
                f"{exception}"
            ),
        ) from exception
