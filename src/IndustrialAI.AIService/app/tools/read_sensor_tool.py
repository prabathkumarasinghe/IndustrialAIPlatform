
import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.services.sensor_service import SensorService
from app.tools.base_tool import BaseTool


class ReadSensorTool(BaseTool):

    def __init__(
        self,
        sensor_service: SensorService,
        history_limit: int = 5,
    ) -> None:
        self._sensor_service = sensor_service
        self._history_limit = history_limit

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="read_sensor",
            description=(
                "Reads the latest sensor readings and recent "
                "historical records for an industrial machine."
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
            raise ValueError("machine_id is required")

        machine_id = machine_id.upper()

        # Retrieve latest sensor readings
        readings = await self._call_service(
            self._sensor_service.get_latest_readings,
            machine_id,
        )

        # Retrieve recent historical readings
        history = await self._get_history(machine_id)

        # Preserve the existing service response structure
        if isinstance(readings, dict) and "readings" in readings:
            result = dict(readings)
            result["history"] = history
            return result

        return {
            "machine_id": machine_id,
            "readings": readings,
            "history": history,
        }

    async def _call_service(
        self,
        method: Any,
        *args: Any,
        **kwargs: Any,
    ) -> Any:

        result = method(*args, **kwargs)

        if inspect.isawaitable(result):
            result = await result

        return result

    async def _get_history(
        self,
        machine_id: str,
    ) -> list[dict]:

        method = self._sensor_service.get_historical_readings

        # Check whether the service supports a limit parameter
        parameters = inspect.signature(method).parameters

        if (
            "limit" in parameters
            or any(
                p.kind == inspect.Parameter.VAR_KEYWORD
                for p in parameters.values()
            )
        ):
            history = await self._call_service(
                method,
                machine_id,
                limit=self._history_limit,
            )
        else:
            history = await self._call_service(
                method,
                machine_id,
            )

        return history or []
