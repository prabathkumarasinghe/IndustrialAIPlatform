import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.services.equipment_health_service import EquipmentHealthService
from app.tools.base_tool import BaseTool


class EquipmentHealthTool(BaseTool):
    def __init__(
        self,
        equipment_health_service: EquipmentHealthService,
    ) -> None:
        self._equipment_health_service = equipment_health_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="equipment_health",
            description=(
                "Calculates the machine health score and identifies unhealthy "
                "sensor conditions."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "machine_id": {"type": "string"}
                },
                "required": ["machine_id"],
            },
        )

    async def execute(
        self,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> dict[str, Any]:
        machine_id = arguments.get("machine_id") or context.machine_id

        if not machine_id:
            raise ValueError("machine_id is required")

        sensor_readings = None

        for result in reversed(context.tool_results):
            if (
                result.tool_name == "read_sensor"
                and result.status == "success"
                and result.output
            ):
                sensor_readings = result.output.get("readings")
                break

        if hasattr(self._equipment_health_service, "calculate"):
            health = self._equipment_health_service.calculate(
                machine_id=machine_id,
                sensor_readings=sensor_readings,
            )
        else:
            sensor_readings = sensor_readings or {}
            health = self._equipment_health_service.calculate_health(
                temperature=float(
                    sensor_readings.get("temperature", 0.0)
                ),
                vibration=float(
                    sensor_readings.get("vibration", 0.0)
                ),
                pressure=(
                    float(sensor_readings["pressure"])
                    if sensor_readings.get("pressure") is not None
                    else None
                ),
            )

        if inspect.isawaitable(health):
            health = await health

        return health
