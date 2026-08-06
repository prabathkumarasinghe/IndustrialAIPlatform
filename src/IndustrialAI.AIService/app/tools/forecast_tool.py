import inspect
import re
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
        message = str(
            arguments.get("message")
            or getattr(context, "user_message", "")
        )
        metrics = self._resolve_metrics(
            arguments=arguments,
            message=message,
        )
        hours = self._resolve_hours(
            arguments=arguments,
            message=message,
        )

        if not machine_id:
            raise ValueError("machine_id is required")

        history = arguments.get("history")

        if history is None:
            history = self._find_history(
                context=context,
            )

        if hasattr(self._forecast_service, "forecast_machine_metric"):
            metric_forecasts = [
                self._forecast_metric(
                    machine_id=machine_id,
                    metric=metric,
                    hours=hours,
                    history=history,
                )
                for metric in metrics
            ]

            resolved_forecasts = []

            for forecast in metric_forecasts:
                if inspect.isawaitable(forecast):
                    forecast = await forecast

                resolved_forecasts.append(forecast)

            return self._combine_metric_forecasts(
                machine_id=machine_id,
                hours=hours,
                forecasts=resolved_forecasts,
            )

        metric = metrics[0]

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

    def _forecast_metric(
        self,
        machine_id: str,
        metric: str,
        hours: int,
        history: list[dict] | None,
    ) -> dict:
        return self._forecast_service.forecast_machine_metric(
            machine_id=machine_id,
            metric=metric,
            hours=hours,
            history=history,
        )

    @staticmethod
    def _combine_metric_forecasts(
        machine_id: str,
        hours: int,
        forecasts: list[dict],
    ) -> dict[str, Any]:
        output: dict[str, Any] = {
            "machine_id": machine_id.upper(),
            "forecast_horizon_hours": hours,
            "threshold_breach_expected": any(
                bool(
                    forecast.get(
                        "threshold_breach_expected"
                    )
                )
                for forecast in forecasts
            ),
        }

        for forecast in forecasts:
            metric = forecast.get("metric")

            if not metric:
                continue

            output[f"{metric}_forecast"] = [
                {
                    "hour": item.get("hour"),
                    "value": item.get(
                        "predicted_value",
                        item.get("value"),
                    ),
                }
                for item in forecast.get("values", [])
                if isinstance(item, dict)
            ]
            output[f"{metric}_trend"] = str(
                forecast.get("trend", "stable")
            ).lower()

        return output

    @staticmethod
    def _resolve_metrics(
        arguments: dict[str, Any],
        message: str,
    ) -> list[str]:
        metric = arguments.get("metric")

        if isinstance(metric, str) and metric.strip():
            return [metric.strip().lower()]

        text = message.lower()
        metrics = [
            candidate
            for candidate in (
                "temperature",
                "vibration",
                "pressure",
            )
            if candidate in text
        ]

        return metrics or ["temperature"]

    @staticmethod
    def _resolve_hours(
        arguments: dict[str, Any],
        message: str,
    ) -> int:
        hours = arguments.get("hours")

        if hours is not None:
            return int(hours)

        text = message.lower()

        if "six" in text and "hour" in text:
            return 6

        match = re.search(
            r"next\s+(\d+)\s+hours?",
            text,
        )

        if match:
            return int(match.group(1))

        return 24

    @staticmethod
    def _find_history(
        context: AgentContext,
    ) -> list[dict] | None:
        evidence = getattr(
            context,
            "evidence",
            {},
        )

        if isinstance(evidence, dict):
            sensor_evidence = evidence.get(
                "read_sensor"
            )

            if isinstance(sensor_evidence, dict):
                history = sensor_evidence.get(
                    "history"
                )

                if isinstance(history, list):
                    return history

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
