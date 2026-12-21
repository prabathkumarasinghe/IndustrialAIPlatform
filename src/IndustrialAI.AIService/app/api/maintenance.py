
from fastapi import APIRouter, HTTPException

from app.maintenance.remaining_life import RemainingLifeService
from app.maintenance.maintenance_advisor import MaintenanceAdvisor

from app.services.equipment_health_service import (
    EquipmentHealthService,
)

from app.schemas.maintenance_request import MaintenanceRequest
from app.schemas.maintenance_advice_response import (
    MaintenanceAdviceResponse,
)
from app.schemas.remaining_life_response import RemainingLifeResponse

from app.schemas.equipment_health_request import (
    EquipmentHealthRequest,
)
from app.schemas.equipment_health_response import (
    EquipmentHealthResponse,
)


router = APIRouter(
    tags=["Maintenance"]
)


# ----------------------------------------------------
# Service instances
# ----------------------------------------------------

remaining_life_service = RemainingLifeService()
advisor = MaintenanceAdvisor()
equipment_health_service = EquipmentHealthService()


# ----------------------------------------------------
# Remaining Useful Life
# ----------------------------------------------------

@router.post(
    "/remaining-life",
    response_model=RemainingLifeResponse
)
async def remaining_life(request: MaintenanceRequest):
    return remaining_life_service.estimate(request)


# ----------------------------------------------------
# Maintenance Advice
# ----------------------------------------------------

@router.post(
    "/maintenance-advice",
    response_model=MaintenanceAdviceResponse
)
async def maintenance_advice(request: MaintenanceRequest):
    return advisor.recommend(request)


# ----------------------------------------------------
# Equipment Health Assessment
# ----------------------------------------------------

@router.post(
    "/equipment-health",
    response_model=EquipmentHealthResponse,
)
async def equipment_health(
    request: EquipmentHealthRequest,
) -> EquipmentHealthResponse:

    try:
        result = equipment_health_service.calculate(
            machine_id=request.machine_id,
            readings=request.readings,
            overdue_maintenance=request.overdue_maintenance,
            open_critical_alert=request.open_critical_alert,
        )

        return EquipmentHealthResponse(**result)

    except ValueError as exception:
        raise HTTPException(
            status_code=400,
            detail=str(exception),
        ) from exception

    except Exception as exception:
        raise HTTPException(
            status_code=500,
            detail=f"Equipment health assessment failed: {exception}",
        ) from exception
