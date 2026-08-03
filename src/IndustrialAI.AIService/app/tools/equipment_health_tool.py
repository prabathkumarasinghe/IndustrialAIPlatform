from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.services.equipment_health_service import (
    EquipmentHealthService,
)
from app.tools.base_tool import BaseTool


class EquipmentHealthTool(BaseTool):
    def __init__(
        self,
        health_service: EquipmentHealthService,
    ) -> None:
        self._health_service = health_service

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
        machine_id = (
            arguments.get("machine_id")
            or context.machine_id
        )

        sensor_output = (
            self._get_evidence(context, "read_sensor")
            or self._get_evidence(context, "sensor_readings")
            or {}
        )

        readings = sensor_output.get(
            "readings",
            sensor_output,
        )

        if not machine_id:
            raise ValueError(
                "Machine ID is required."
            )

        if not readings:
            raise ValueError(
                "Sensor readings are required."
            )

        return self._health_service.calculate(
            machine_id=machine_id,
            readings=readings,
        )

    @staticmethod
    def _get_evidence(
        context: AgentContext,
        key: str,
    ) -> dict[str, Any] | None:
        evidence = getattr(context, "evidence", None)

        if isinstance(evidence, dict) and evidence.get(key):
            return evidence[key]

        for result in reversed(context.tool_results):
            if result.tool_name == key and result.status == "success":
                return result.output

        return None
