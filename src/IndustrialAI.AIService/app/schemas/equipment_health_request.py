from pydantic import BaseModel, Field


class EquipmentHealthRequest(BaseModel):

    machine_id: str = Field(
        ...,
        min_length=1,
        description="Unique equipment identifier, e.g. M-101",
    )

    readings: dict[str, float] = Field(
        ...,
        description="Current equipment sensor readings",
    )

    overdue_maintenance: bool | None = None

    open_critical_alert: bool | None = None