import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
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
    ) -> None:
        self._generate_report_tool = (
            generate_report_tool
        )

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

        try:
            report_output = (
                await self._generate_report_tool.execute(
                    arguments={
                        "user_question": user_message,
                        "machine_id": machine_id,
                        "evidence": context.evidence,
                        "citations": citations,
                    },
                    context=context,
                )
            )

            context.evidence["generate_report"] = (
                report_output
            )

            execution = ToolExecutionResponse(
                tool_name="generate_report",
                status="success",
                output=report_output,
                error=None,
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

        except Exception as exception:
            logger.exception(
                "ReportingAgent execution failed."
            )

            execution = ToolExecutionResponse(
                tool_name="generate_report",
                status="failed",
                output=None,
                error=str(exception),
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="failed",
                summary="Final report generation failed.",
                tools_used=[],
                tool_executions=[execution],
                output=None,
                error=str(exception),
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
                f"{self.name} cannot execute tool '{step.tool_name}'."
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
