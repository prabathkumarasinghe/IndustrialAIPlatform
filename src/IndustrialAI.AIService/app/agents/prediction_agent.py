import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class PredictionAgent:
    name = "prediction_agent"
    tool_names = frozenset(
        {
            "predict_failure",
            "forecast",
        }
    )

    def __init__(
        self,
        predict_failure_tool: Any,
        forecast_tool: Any,
    ) -> None:
        self._predict_failure_tool = predict_failure_tool
        self._forecast_tool = forecast_tool

    def can_handle(
        self,
        tool_name: str,
    ) -> bool:
        return tool_name in self.tool_names

    async def execute(
        self,
        machine_id: str,
        user_message: str,
        context: Any,
        include_forecast: bool = False,
    ) -> SpecializedAgentExecution:
        executions: list[ToolExecutionResponse] = []
        combined_output: dict[str, Any] = {}

        self._ensure_evidence_store(context)

        if "read_sensor" not in context.evidence:
            return SpecializedAgentExecution(
                agent_name=self.name,
                status="skipped",
                summary=(
                    "Prediction was skipped because sensor "
                    "evidence was unavailable."
                ),
                tools_used=[],
                tool_executions=[],
                output=None,
                error="Missing sensor evidence.",
            )

        try:
            prediction_output = (
                await self._predict_failure_tool.execute(
                    arguments={
                        "machine_id": machine_id,
                        "message": user_message,
                    },
                    context=context,
                )
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="predict_failure",
                    status="success",
                    output=prediction_output,
                    error=None,
                )
            )

            combined_output["failure_prediction"] = (
                prediction_output
            )

            context.evidence["predict_failure"] = (
                prediction_output
            )

        except Exception as exception:
            logger.exception(
                "PredictionAgent failure prediction failed."
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="predict_failure",
                    status="failed",
                    output=None,
                    error=str(exception),
                )
            )

        if include_forecast:
            try:
                forecast_output = await self._forecast_tool.execute(
                    arguments={
                        "machine_id": machine_id,
                        "message": user_message,
                    },
                    context=context,
                )

                executions.append(
                    ToolExecutionResponse(
                        tool_name="forecast",
                        status="success",
                        output=forecast_output,
                        error=None,
                    )
                )

                combined_output["forecast"] = forecast_output
                context.evidence["forecast"] = forecast_output

            except Exception as exception:
                logger.exception(
                    "PredictionAgent forecast failed."
                )

                executions.append(
                    ToolExecutionResponse(
                        tool_name="forecast",
                        status="failed",
                        output=None,
                        error=str(exception),
                    )
                )

        successful_tools = [
            execution.tool_name
            for execution in executions
            if execution.status == "success"
        ]

        return SpecializedAgentExecution(
            agent_name=self.name,
            status=(
                "success"
                if successful_tools
                else "failed"
            ),
            summary=(
                "Estimated failure risk, failure mode, "
                "remaining useful life and future condition."
            ),
            tools_used=successful_tools,
            tool_executions=executions,
            output=combined_output,
            error=None,
        )

    async def run(
        self,
        steps: list[PlanStep],
        context: AgentContext,
    ) -> SpecializedAgentExecution:
        for step in steps:
            if not self.can_handle(step.tool_name):
                raise ValueError(
                    f"{self.name} cannot execute tool '{step.tool_name}'."
                )

        machine_id = (
            context.machine_id
            or self._find_machine_id(steps)
        )

        if not machine_id:
            raise ValueError(
                "machine_id is required for PredictionAgent."
            )

        include_forecast = any(
            step.tool_name == "forecast"
            for step in steps
        )

        return await self.execute(
            machine_id=machine_id,
            user_message=context.user_message,
            context=context,
            include_forecast=include_forecast,
        )

    @staticmethod
    def _find_machine_id(
        steps: list[PlanStep],
    ) -> str | None:
        for step in steps:
            machine_id = step.arguments.get(
                "machine_id"
            )

            if machine_id:
                return str(machine_id)

        return None

    @staticmethod
    def _ensure_evidence_store(
        context: Any,
    ) -> None:
        if not hasattr(context, "evidence"):
            context.evidence = {}
