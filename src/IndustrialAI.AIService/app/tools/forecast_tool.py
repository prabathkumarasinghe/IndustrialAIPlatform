import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.schemas.forecast_request import ForecastRequest
from app.services.forecast_service import ForecastService
from app.tools.base_tool import BaseTool


class ForecastTool(BaseTool):
    def __init__(self, forecast_service: ForecastService) -> None:
        self._forecast_service = forecast_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="forecast",
            description=(
                "Forecasts future temperature, vibration, pressure or other "
                "sensor values for a machine."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "machine_id": {"type": "string"},
                    "metric": {
                        "type": "string",
                        "enum": [
                            "temperature",
                            "vibration",
                            "pressure",
                        ],
                    },
                    "hours": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 168,
                    },
                },
                "required": ["machine_id", "metric"],
            },
        )

    async def execute(
        self,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> dict[str, Any]:
        machine_id = arguments.get("machine_id") or context.machine_id
        metric = arguments.get("metric", "temperature")
        hours = int(arguments.get("hours", 24))

        if not machine_id:
            raise ValueError("machine_id is required")

        history = arguments.get("history")

        if history is None:
            history = self._find_history(
                context=context,
            )

        if hasattr(self._forecast_service, "forecast_machine_metric"):
            forecast = self._forecast_service.forecast_machine_metric(
                machine_id=machine_id,
                metric=metric,
                hours=hours,
                history=history,
            )
        else:
            values = arguments.get("values")

            if history is not None:
                values = [
                    float(item[metric])
                    for item in history
                    if metric in item
                ]

            if values is None:
                values = self._find_metric_values(
                    context=context,
                    metric=metric,
                )

            forecast = self._forecast_service.forecast(
                ForecastRequest(
                    values=values,
                    periods=hours,
                )
            )

        if inspect.isawaitable(forecast):
            forecast = await forecast

        if isinstance(forecast, dict):
            return forecast

        return {
            "machine_id": machine_id,
            "metric": metric,
            "hours": hours,
            "result": forecast,
        }

    @staticmethod
    def _find_history(
        context: AgentContext,
    ) -> list[dict] | None:
        for result in reversed(context.tool_results):
            if (
                result.tool_name == "read_sensor"
                and result.status == "success"
                and isinstance(result.output, dict)
            ):
                history = result.output.get("history")

                if isinstance(history, list):
                    return history

        return None

    @staticmethod
    def _find_metric_values(
        context: AgentContext,
        metric: str,
    ) -> list[float]:
        for result in reversed(context.tool_results):
            if (
                result.tool_name == "read_sensor"
                and result.status == "success"
                and isinstance(result.output, dict)
            ):
                readings = result.output.get("readings", {})

                if isinstance(readings, dict) and metric in readings:
                    return [
                        float(readings[metric])
                    ]

        return [0.0]
