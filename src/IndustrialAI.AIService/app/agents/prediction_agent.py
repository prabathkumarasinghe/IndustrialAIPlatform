
import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.agents.execution_tracker import AgentExecutionTracker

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
        execution_tracker: AgentExecutionTracker,
    ) -> None:
        self._predict_failure_tool = predict_failure_tool
        self._forecast_tool = forecast_tool
        self._execution_tracker = execution_tracker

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

        # 1. Validate sensor evidence.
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

        # 2. Execute failure prediction with tracking.
        (
            prediction_execution,
            prediction_output,
            prediction_error,
        ) = await self._execution_tracker.execute_tool(
            tool_name="predict_failure",
            tool=self._predict_failure_tool,
            arguments={
                "machine_id": machine_id,
                "message": user_message,
            },
            context=context,
        )

        executions.append(prediction_execution)

        if prediction_error:
            logger.error(
                "PredictionAgent failure prediction failed: %s",
                prediction_error,
            )
        else:
            combined_output["failure_prediction"] = (
                prediction_output
            )

            context.evidence["predict_failure"] = (
                prediction_output
            )

        # 3. Execute forecasting only when requested.
        if include_forecast:

            (
                forecast_execution,
                forecast_output,
                forecast_error,
            ) = await self._execution_tracker.execute_tool(
                tool_name="forecast",
                tool=self._forecast_tool,
                arguments={
                    "machine_id": machine_id,
                    "message": user_message,
                },
                context=context,
            )

            executions.append(forecast_execution)

            if forecast_error:
                logger.error(
                    "PredictionAgent forecast failed: %s",
                    forecast_error,
                )
            else:
                combined_output["forecast"] = forecast_output

                context.evidence["forecast"] = forecast_output

        # 4. Collect successful tool executions.
        successful_tools = [
            execution.tool_name
            for execution in executions
            if execution.status == "success"
        ]

        agent_status = (
            "success"
            if successful_tools
            else "failed"
        )

        return SpecializedAgentExecution(
            agent_name=self.name,
            status=agent_status,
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
                    f"{self.name} cannot execute tool "
                    f"'{step.tool_name}'."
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
            machine_id = step.arguments.get("machine_id")

            if machine_id:
                return str(machine_id)

        return None

    @staticmethod
    def _ensure_evidence_store(
        context: Any,
    ) -> None:

        if not hasattr(context, "evidence"):
            context.evidence = {}
