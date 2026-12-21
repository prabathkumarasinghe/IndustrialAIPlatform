
from typing import Any

from app.agents.models import (
    AgentContext,
    ToolDefinition,
)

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
                "Calculates equipment health using sensor readings, "
                "identifies operating issues, and checks safety "
                "shutdown thresholds."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "machine_id": {
                        "type": "string"
                    }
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

        if not machine_id:
            raise ValueError(
                "Machine ID is required."
            )

        # Retrieve sensor evidence.
        sensor_output = (
            self._get_evidence(context, "read_sensor")
            or self._get_evidence(context, "sensor_readings")
        )

        if not isinstance(sensor_output, dict):
            raise ValueError(
                "Sensor evidence is unavailable. "
                "Execute read_sensor before equipment_health."
            )

        readings = sensor_output.get(
            "readings",
            sensor_output,
        )

        if not isinstance(readings, dict) or not readings:
            raise ValueError(
                "Valid sensor readings are required."
            )

        # Retrieve maintenance evidence.
        maintenance_output = (
            self._get_evidence(context, "maintenance_history")
            or self._get_evidence(context, "maintenance_status")
        )

        overdue_maintenance = self._extract_boolean(
            maintenance_output,
            "overdue",
        )

        # Retrieve alert evidence.
        alert_output = (
            self._get_evidence(context, "alert_status")
            or self._get_evidence(context, "alerts")
        )

        open_critical_alert = self._extract_boolean(
            alert_output,
            "open_critical",
        )

        # Calculate equipment health.
        result = self._health_service.calculate(
            machine_id=machine_id,
            readings=readings,
            overdue_maintenance=overdue_maintenance,
            open_critical_alert=open_critical_alert,
        )

        return result

    @staticmethod
    def _get_evidence(
        context: AgentContext,
        key: str,
    ) -> Any | None:

        evidence = getattr(
            context,
            "evidence",
            None,
        )

        if isinstance(evidence, dict):
            value = evidence.get(key)

            if value is not None:
                return value

        for tool_result in reversed(
            context.tool_results
        ):

            if (
                tool_result.tool_name == key
                and tool_result.status == "success"
            ):
                return tool_result.output

        return None

    @staticmethod
    def _extract_boolean(
        evidence: Any,
        key: str,
    ) -> bool | None:

        if not isinstance(evidence, dict):
            return None

        value = evidence.get(key)

        if isinstance(value, bool):
            return value

        return None
