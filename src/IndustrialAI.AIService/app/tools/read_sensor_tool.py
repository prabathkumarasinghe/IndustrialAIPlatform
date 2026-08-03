import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.services.sensor_service import SensorService
from app.tools.base_tool import BaseTool


class ReadSensorTool(BaseTool):
    def __init__(self, sensor_service: SensorService) -> None:
        self._sensor_service = sensor_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="read_sensor",
            description=(
                "Reads the latest temperature, vibration, pressure and other "
                "sensor readings for a machine."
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

        if hasattr(self._sensor_service, "get_latest_readings"):
            readings = self._sensor_service.get_latest_readings(machine_id)
        else:
            readings = self._sensor_service.get_sensor_data(machine_id)

        if inspect.isawaitable(readings):
            readings = await readings

        if isinstance(readings, dict) and "readings" in readings:
            history = await self._get_history(machine_id)

            if history is not None:
                readings["history"] = history

            return readings

        history = await self._get_history(machine_id)

        return {
            "machine_id": machine_id,
            "readings": readings,
            "history": history,
        }

    async def _get_history(
        self,
        machine_id: str,
    ) -> list[dict] | None:
        if not hasattr(self._sensor_service, "get_historical_readings"):
            return None

        history = self._sensor_service.get_historical_readings(machine_id)

        if inspect.isawaitable(history):
            history = await history

        return history
