import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class KnowledgeAgent:
    name = "knowledge_agent"
    tool_names = frozenset(
        {
            "search_knowledge",
        }
    )

    def __init__(
        self,
        search_knowledge_tool: Any,
    ) -> None:
        self._search_knowledge_tool = search_knowledge_tool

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
    ) -> SpecializedAgentExecution:
        self._ensure_evidence_store(context)

        try:
            output = await self._search_knowledge_tool.execute(
                arguments={
                    "machine_id": machine_id,
                    "query": user_message,
                    "message": user_message,
                },
                context=context,
            )

            context.evidence["search_knowledge"] = output

            execution = ToolExecutionResponse(
                tool_name="search_knowledge",
                status="success",
                output=output,
                error=None,
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="success",
                summary=(
                    "Retrieved relevant equipment manuals, "
                    "SOPs and safety guidance."
                ),
                tools_used=["search_knowledge"],
                tool_executions=[execution],
                output=output,
                error=None,
            )

        except Exception as exception:
            logger.exception(
                "KnowledgeAgent execution failed."
            )

            execution = ToolExecutionResponse(
                tool_name="search_knowledge",
                status="failed",
                output=None,
                error=str(exception),
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="failed",
                summary="Knowledge retrieval failed.",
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
        for step in steps:
            if not self.can_handle(step.tool_name):
                raise ValueError(
                    f"{self.name} cannot execute tool '{step.tool_name}'."
                )

        machine_id = (
            context.machine_id
            or self._find_machine_id(steps)
        )

        return await self.execute(
            machine_id=machine_id or "",
            user_message=context.user_message,
            context=context,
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
