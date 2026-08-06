import logging
import re
from typing import Any
from uuid import uuid4

from app.agents.models import AgentContext
from app.models.agent_models import (
    AgentChatRequest,
    AgentChatResponse,
    SpecializedAgentExecution,
)


logger = logging.getLogger(__name__)


AGENT_EXECUTION_ORDER = (
    "sensor_agent",
    "prediction_agent",
    "knowledge_agent",
    "maintenance_agent",
    "reporting_agent",
)

EVIDENCE_AGENTS = {
    "sensor_agent",
    "prediction_agent",
    "knowledge_agent",
    "maintenance_agent",
}


def extract_machine_id(
    message: str,
) -> str | None:
    match = re.search(
        r"\b[A-Za-z]+-\d+\b",
        message,
        flags=re.IGNORECASE,
    )

    return (
        match.group(0).upper()
        if match
        else None
    )


class SupervisorAgent:
    def __init__(
        self,
        planner: Any,
        memory: Any,
        sensor_agent: Any,
        prediction_agent: Any,
        knowledge_agent: Any,
        maintenance_agent: Any,
        reporting_agent: Any,
        context_factory: Any,
    ) -> None:
        self._planner = planner
        self._memory = memory
        self._agents = {
            "sensor_agent": sensor_agent,
            "prediction_agent": prediction_agent,
            "knowledge_agent": knowledge_agent,
            "maintenance_agent": maintenance_agent,
            "reporting_agent": reporting_agent,
        }
        self._context_factory = context_factory

    async def execute(
        self,
        request: AgentChatRequest,
    ) -> AgentChatResponse:
        conversation_id = (
            request.conversation_id
            or str(uuid4())
        )

        machine_id = (
            request.machine_id
            or extract_machine_id(request.message)
        )

        if not machine_id:
            raise ValueError(
                "A machine ID is required."
            )

        context = self._context_factory(
            conversation_id=conversation_id,
            machine_id=machine_id,
            user_message=request.message,
        )
        context.evidence = {}
        context.metadata = {}

        plan = await self._planner.create_multi_agent_plan(
            message=request.message,
            machine_id=machine_id,
        )
        self._ensure_evidence_agent(
            plan
        )
        ordered_agents = self._order_agents(
            plan.agents
        )

        context.metadata["multi_agent_plan"] = plan
        context.metadata["agent_execution_order"] = (
            ordered_agents
        )

        agent_executions: list[
            SpecializedAgentExecution
        ] = []

        for agent_name in ordered_agents:
            agent = self._agents.get(agent_name)

            if agent is None:
                agent_executions.append(
                    SpecializedAgentExecution(
                        agent_name=agent_name,
                        status="failed",
                        summary="Agent is not registered.",
                        tools_used=[],
                        tool_executions=[],
                        output=None,
                        error=(
                            f"Agent '{agent_name}' is not registered."
                        ),
                    )
                )
                continue

            try:
                if agent_name == "prediction_agent":
                    result = await agent.execute(
                        machine_id=machine_id,
                        user_message=request.message,
                        context=context,
                        include_forecast=plan.include_forecast,
                    )

                elif agent_name == "reporting_agent":
                    citations = self._extract_citations(
                        context.evidence
                    )

                    result = await agent.execute(
                        machine_id=machine_id,
                        user_message=request.message,
                        context=context,
                        citations=citations,
                    )

                else:
                    result = await agent.execute(
                        machine_id=machine_id,
                        user_message=request.message,
                        context=context,
                    )

                agent_executions.append(result)

            except Exception as exception:
                logger.exception(
                    "Specialized agent '%s' failed.",
                    agent_name,
                )

                agent_executions.append(
                    SpecializedAgentExecution(
                        agent_name=agent_name,
                        status="failed",
                        summary="Agent execution failed.",
                        tools_used=[],
                        tool_executions=[],
                        output=None,
                        error=str(exception),
                    )
                )

        context.metadata["agent_executions"] = agent_executions

        report_execution = next(
            (
                execution
                for execution in reversed(
                    agent_executions
                )
                if execution.agent_name
                == "reporting_agent"
                and execution.status == "success"
            ),
            None,
        )

        answer = self._extract_answer(
            report_execution
        )

        agents_used = [
            execution.agent_name
            for execution in agent_executions
            if execution.status == "success"
        ]

        tool_executions = [
            tool_execution
            for agent_execution in agent_executions
            for tool_execution in (
                agent_execution.tool_executions
            )
        ]

        tools_used = list(dict.fromkeys(
            execution.tool_name
            for execution in tool_executions
            if execution.status == "success"
        ))

        await self._save_memory(
            context=context,
            answer=answer,
        )

        return AgentChatResponse(
            conversation_id=conversation_id,
            answer=answer,
            machine_id=machine_id,
            agents_used=agents_used,
            tools_used=tools_used,
            agent_executions=agent_executions,
            executions=tool_executions,
        )

    async def run(
        self,
        request: AgentChatRequest,
    ) -> AgentChatResponse:
        return await self.execute(request)

    @staticmethod
    def _order_agents(
        agents: list[str],
    ) -> list[str]:
        requested_agents = list(
            dict.fromkeys(agents)
        )
        known_agents = [
            agent_name
            for agent_name in AGENT_EXECUTION_ORDER
            if agent_name in requested_agents
        ]
        unknown_agents = [
            agent_name
            for agent_name in requested_agents
            if agent_name not in AGENT_EXECUTION_ORDER
        ]

        if "reporting_agent" not in known_agents:
            known_agents.append(
                "reporting_agent"
            )

        return [
            *[
                agent_name
                for agent_name in known_agents
                if agent_name != "reporting_agent"
            ],
            *unknown_agents,
            "reporting_agent",
        ]

    @staticmethod
    def _ensure_evidence_agent(
        plan: Any,
    ) -> None:
        if any(
            agent_name in EVIDENCE_AGENTS
            for agent_name in plan.agents
        ):
            return

        plan.agents.insert(
            0,
            "knowledge_agent",
        )

    async def _save_memory(
        self,
        context: Any,
        answer: str,
    ) -> None:
        context.metadata["answer"] = answer

        if isinstance(context, AgentContext):
            await self._memory.save(context)
            return

        await self._memory.save(
            conversation_id=context.conversation_id,
            machine_id=context.machine_id,
            user_message=context.user_message,
            answer=answer,
            evidence=context.evidence,
        )

    @staticmethod
    def _extract_answer(
        report_execution: SpecializedAgentExecution | None,
    ) -> str:
        if report_execution is None:
            return (
                "The investigation completed, but the "
                "report could not be generated."
            )

        output = report_execution.output

        if isinstance(output, dict):
            return (
                output.get("answer")
                or output.get("report")
                or "Investigation completed."
            )

        if isinstance(output, str):
            return output

        return "Investigation completed."

    @staticmethod
    def _extract_citations(
        evidence: dict[str, Any],
    ) -> list[dict[str, Any]]:
        knowledge = evidence.get(
            "search_knowledge",
            {},
        )

        if not isinstance(knowledge, dict):
            return []

        documents = knowledge.get(
            "documents",
            [],
        )

        if not isinstance(documents, list):
            return []

        citations: list[dict[str, Any]] = []

        for document in documents:
            if not isinstance(document, dict):
                continue

            metadata = document.get(
                "metadata",
                {},
            )

            if not isinstance(metadata, dict):
                metadata = {}

            citations.append({
                "document_name": document.get(
                    "document_name"
                ),
                "page_number": document.get(
                    "page_number"
                ),
                "source_url": document.get(
                    "source_url"
                ),
                "reranker_score": (
                    metadata.get("reranker_score")
                    or document.get("reranker_score")
                ),
            })

        return citations


MultiAgentSupervisor = SupervisorAgent
