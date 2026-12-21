from pydantic import BaseModel


class MaintenanceStatus(BaseModel):
    overdue: bool | None
    verified: bool


class AlertStatus(BaseModel):
    open_critical: bool | None
    verified: bool


class EquipmentHealthResponse(BaseModel):
    machine_id: str
    health_score: float
    status: str
    issues: list[str]
    shutdown_required: bool
    recommendation: str
    maintenance_status: MaintenanceStatus
    alert_status: AlertStatus