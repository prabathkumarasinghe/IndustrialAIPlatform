
import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.agents.execution_tracker import AgentExecutionTracker

from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class ReportingAgent:
    name = "reporting_agent"

    tool_names = frozenset(
        {
            "generate_report",
        }
    )

    def __init__(
        self,
        generate_report_tool: Any,
        execution_tracker: AgentExecutionTracker,
    ) -> None:
        self._generate_report_tool = (
            generate_report_tool
        )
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
        citations: list[dict[str, Any]],
    ) -> SpecializedAgentExecution:

        self._ensure_evidence_store(context)

        # 1. Generate the final investigation report
        # with automatic execution tracking.
        (
            execution,
            report_output,
            error,
        ) = await self._execution_tracker.execute_tool(
            tool_name="generate_report",
            tool=self._generate_report_tool,
            arguments={
                "user_question": user_message,
                "machine_id": machine_id,
                "evidence": context.evidence,
                "citations": citations,
            },
            context=context,
        )

        if error:
            logger.error(
                "ReportingAgent execution failed: %s",
                error,
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="failed",
                summary="Final report generation failed.",
                tools_used=[],
                tool_executions=[execution],
                output=None,
                error=error,
            )

        # 2. Store generated report in shared evidence.
        context.evidence["generate_report"] = (
            report_output
        )

        return SpecializedAgentExecution(
            agent_name=self.name,
            status="success",
            summary="Generated the final investigation report.",
            tools_used=["generate_report"],
            tool_executions=[execution],
            output=report_output,
            error=None,
        )

    async def run(
        self,
        steps: list[PlanStep],
        context: AgentContext,
    ) -> SpecializedAgentExecution:

        if len(steps) != 1:
            raise ValueError(
                f"{self.name} expects exactly one reporting step."
            )

        step = steps[0]

        if not self.can_handle(step.tool_name):
            raise ValueError(
                f"{self.name} cannot execute tool "
                f"'{step.tool_name}'."
            )

        citations = step.arguments.get(
            "citations",
            [],
        )

        if not isinstance(citations, list):
            citations = []

        return await self.execute(
            machine_id=context.machine_id or "",
            user_message=context.user_message,
            context=context,
            citations=citations,
        )

    async def generate_report(
        self,
        user_question: str,
        machine_id: str | None,
        evidence: dict[str, Any],
        citations: list[dict[str, Any]],
        context: AgentContext,
    ) -> SpecializedAgentExecution:

        self._ensure_evidence_store(context)

        context.evidence.update(evidence)

        return await self.execute(
            machine_id=machine_id or "",
            user_message=user_question,
            context=context,
            citations=citations,
        )

    @staticmethod
    def _ensure_evidence_store(
        context: Any,
    ) -> None:

        if not hasattr(context, "evidence"):
            context.evidence = {}
