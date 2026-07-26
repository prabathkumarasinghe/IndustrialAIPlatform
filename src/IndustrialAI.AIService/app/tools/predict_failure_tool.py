import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.schemas.prediction_request import PredictionRequest
from app.services.prediction_service import PredictionService
from app.tools.base_tool import BaseTool


class PredictFailureTool(BaseTool):
    def __init__(self, prediction_service: PredictionService) -> None:
        self._prediction_service = prediction_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="predict_failure",
            description=(
                "Predicts machine failure probability, likely failure type, "
                "remaining useful life and confidence."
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

        sensor_output = self._find_previous_result(
            context,
            "read_sensor",
        )

        sensor_readings = (
            sensor_output.get("readings")
            if sensor_output
            else None
        )

        if hasattr(self._prediction_service, "predict_failure"):
            prediction = self._prediction_service.predict_failure(
                machine_id=machine_id,
                sensor_readings=sensor_readings,
            )
        else:
            sensor_readings = sensor_readings or {}
            prediction = self._prediction_service.predict(
                PredictionRequest(
                    machine_id=machine_id,
                    temperature=float(
                        sensor_readings.get("temperature", 0.0)
                    ),
                    vibration=float(
                        sensor_readings.get("vibration", 0.0)
                    ),
                    pressure=float(
                        sensor_readings.get("pressure", 0.0)
                    ),
                    runtime_hours=float(
                        sensor_readings.get("runtime_hours", 0.0)
                    ),
                )
            )

        if inspect.isawaitable(prediction):
            prediction = await prediction

        return prediction

    @staticmethod
    def _find_previous_result(
        context: AgentContext,
        tool_name: str,
    ) -> dict[str, Any] | None:
        for result in reversed(context.tool_results):
            if result.tool_name == tool_name and result.status == "success":
                return result.output
        return None
