from pydantic import BaseModel


class MaintenanceAdviceResponse(BaseModel):
    recommendation: str
    priority: str
    maintenance_priority: str
    inspection_recommendation: str
    replacement_recommendation: str
