
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.schemas.prediction_request import PredictionRequest
from app.services.prediction_service import PredictionService
from app.tools.base_tool import BaseTool


class PredictFailureTool(BaseTool):
    def __init__(
        self,
        prediction_service: PredictionService,
    ) -> None:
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
                    "machine_id": {"type": "string"},
                    "sensor_readings": {"type": "object"},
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
            arguments.get("sensor_readings")
            or self._get_evidence(context, "read_sensor")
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
                "Sensor readings are required for prediction."
            )

        request = PredictionRequest(
            machine_id=machine_id,
            temperature=float(readings["temperature"]),
            vibration=float(readings["vibration"]),
            pressure=float(readings["pressure"]),
            rpm=float(readings["rpm"]),
            humidity=readings.get("humidity"),
            flow_rate=readings.get("flow_rate"),
            motor_temperature=readings.get(
                "motor_temperature"
            ),
        )

        # IMPORTANT: PredictionService.predict() is asynchronous.
        result = await self._prediction_service.predict(
            request
        )

        return result.model_dump()

    @staticmethod
    def _get_evidence(
        context: AgentContext,
        key: str,
    ) -> dict[str, Any] | None:

        evidence = getattr(context, "evidence", None)

        if isinstance(evidence, dict) and evidence.get(key):
            return evidence[key]

        for result in reversed(context.tool_results):
            if (
                result.tool_name == key
                and result.status == "success"
            ):
                return result.output

        return None
