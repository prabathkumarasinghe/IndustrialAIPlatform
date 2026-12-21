
import logging
import re
from typing import Any
from uuid import uuid4

from app.agents.agent_registry import AgentRegistry
from app.agents.execution_tracker import AgentExecutionTracker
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


# Agents that must execute before another agent.
AGENT_DEPENDENCIES = {
    "prediction_agent": [
        "sensor_agent",
    ],
    "maintenance_agent": [
        "sensor_agent",
        "prediction_agent",
    ],
    "reporting_agent": [],
}


def extract_machine_id(message: str) -> str | None:
    match = re.search(
        r"\b[A-Za-z]+-\d+\b",
        message,
        flags=re.IGNORECASE,
    )

    return match.group(0).upper() if match else None


class SupervisorAgent:

    def __init__(
        self,
        planner: Any,
        memory: Any,
        agent_registry: AgentRegistry,
        context_factory: Any,
        execution_tracker: AgentExecutionTracker | None = None,
    ) -> None:

        self._planner = planner
        self._memory = memory
        self._agent_registry = agent_registry
        self._context_factory = context_factory

        # Reuse an injected tracker or create one.
        self._execution_tracker = (
            execution_tracker or AgentExecutionTracker()
        )

    async def execute(
        self,
        request: AgentChatRequest,
    ) -> AgentChatResponse:

        # 1. Resolve conversation ID.
        conversation_id = (
            request.conversation_id or str(uuid4())
        )

        # 2. Resolve machine ID.
        machine_id = (
            request.machine_id
            or extract_machine_id(request.message)
        )

        if not machine_id:
            raise ValueError(
                "A machine ID is required."
            )

        # 3. Create shared investigation context.
        context = self._context_factory(
            conversation_id=conversation_id,
            machine_id=machine_id,
            user_message=request.message,
        )

        context.evidence = {}
        context.metadata = {}

        # 4. Generate multi-agent plan.
        plan = await self._planner.create_multi_agent_plan(
            message=request.message,
            machine_id=machine_id,
        )

        # 5. Enforce agent dependencies.
        self._ensure_required_agents(plan)

        # 6. Resolve execution order.
        ordered_agents = self._order_agents(
            plan.agents
        )

        context.metadata["multi_agent_plan"] = plan
        context.metadata["agent_execution_order"] = (
            ordered_agents
        )

        # 7. Execute specialist agents sequentially
        #    with dependency-aware failure recovery.
        agent_executions: list[
            SpecializedAgentExecution
        ] = []

        for agent_name in ordered_agents:

            # Start tracking before agent execution.
            tracked_execution = (
                self._execution_tracker.start_agent(
                    agent_name
                )
            )

            try:
                # Check whether all required dependencies
                # completed successfully.
                failed_dependencies = [
                    dependency
                    for dependency in AGENT_DEPENDENCIES.get(
                        agent_name,
                        [],
                    )
                    if not any(
                        execution.agent_name == dependency
                        and execution.status == "success"
                        for execution in agent_executions
                    )
                ]

                # Skip agents whose required dependencies
                # did not complete successfully.
                if failed_dependencies:

                    dependency_message = (
                        "Execution skipped because required "
                        "dependency/dependencies did not "
                        "complete successfully: "
                        + ", ".join(failed_dependencies)
                    )

                    logger.warning(
                        "Skipping agent '%s'. %s",
                        agent_name,
                        dependency_message,
                    )

                    tracked_execution = (
                        self._execution_tracker.complete_agent(
                            execution=tracked_execution,
                            status="skipped",
                            summary=(
                                "Agent skipped because "
                                "required dependencies failed."
                            ),
                            error=dependency_message,
                            tools_used=[],
                            tool_executions=[],
                        )
                    )

                    agent_executions.append(
                        tracked_execution
                    )

                    continue

                agent = self._agent_registry.get(
                    agent_name
                )

                # Prediction Agent.
                if agent_name == "prediction_agent":

                    result = await agent.execute(
                        machine_id=machine_id,
                        user_message=request.message,
                        context=context,
                        include_forecast=(
                            plan.include_forecast
                        ),
                    )

                # Reporting Agent.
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

                # Sensor, Knowledge, Maintenance,
                # and other registered agents.
                else:

                    result = await agent.execute(
                        machine_id=machine_id,
                        user_message=request.message,
                        context=context,
                    )

                # Complete tracking using the actual
                # specialist agent execution result.
                tracked_execution = (
                    self._execution_tracker.complete_agent(
                        execution=tracked_execution,
                        status=result.status,
                        summary=result.summary,
                        output=result.output,
                        error=result.error,
                        tools_used=result.tools_used,
                        tool_executions=result.tool_executions,
                    )
                )

                agent_executions.append(
                    tracked_execution
                )

            except Exception as exception:

                logger.exception(
                    "Specialized agent '%s' failed.",
                    agent_name,
                )

                # Record failed agent execution.
                tracked_execution = (
                    self._execution_tracker.complete_agent(
                        execution=tracked_execution,
                        status="failed",
                        summary="Agent execution failed.",
                        error=str(exception),
                        tools_used=[],
                        tool_executions=[],
                    )
                )

                agent_executions.append(
                    tracked_execution
                )

        # 8. Store execution history.
        context.metadata["agent_executions"] = (
            agent_executions
        )

        # 9. Find successful final report.
        report_execution = next(
            (
                execution
                for execution in reversed(
                    agent_executions
                )
                if (
                    execution.agent_name
                    == "reporting_agent"
                    and execution.status == "success"
                )
            ),
            None,
        )

        answer = self._extract_answer(
            report_execution
        )

        # 10. Collect successful agent names.
        agents_used = [
            execution.agent_name
            for execution in agent_executions
            if execution.status == "success"
        ]

        # 11. Collect tool executions.
        tool_executions = [
            tool_execution
            for agent_execution in agent_executions
            for tool_execution in (
                agent_execution.tool_executions
            )
        ]

        tools_used = list(
            dict.fromkeys(
                execution.tool_name
                for execution in tool_executions
                if execution.status == "success"
            )
        )

        # 12. Save conversation memory.
        await self._save_memory(
            context=context,
            answer=answer,
        )

        # 13. Return final response.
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
    def _ensure_required_agents(
        plan: Any,
    ) -> None:
        """
        Ensure every industrial equipment investigation
        includes knowledge retrieval before reporting.
        """

        requested_agents = list(
            dict.fromkeys(plan.agents)
        )

        # Always include knowledge retrieval.
        if "knowledge_agent" not in requested_agents:
            requested_agents.append(
                "knowledge_agent"
            )

        # Add dependencies for selected agents.
        required_agents: list[str] = []

        for agent_name in requested_agents:

            dependencies = AGENT_DEPENDENCIES.get(
                agent_name,
                [],
            )

            for dependency in dependencies:
                if dependency not in required_agents:
                    required_agents.append(
                        dependency
                    )

            if agent_name not in required_agents:
                required_agents.append(
                    agent_name
                )

        # Reporting must always execute last.
        if "reporting_agent" not in required_agents:
            required_agents.append(
                "reporting_agent"
            )

        plan.agents = required_agents

    @staticmethod
    def _order_agents(
        agents: list[str],
    ) -> list[str]:
        """
        Return agents in the required execution order.
        """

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

        return [
            *[
                name
                for name in known_agents
                if name != "reporting_agent"
            ],
            *unknown_agents,
            "reporting_agent",
        ]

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
        report_execution: (
            SpecializedAgentExecution | None
        ),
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
        """Extract citation metadata from retrieved RAG documents."""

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
        seen: set[tuple[Any, ...]] = set()

        for document in documents:

            if not isinstance(document, dict):
                continue

            metadata = document.get(
                "metadata",
                {},
            )

            if not isinstance(metadata, dict):
                metadata = {}

            document_name = (
                document.get("document_name")
                or document.get("title")
                or document.get("source")
            )

            if not document_name:
                continue

            citation = {
                "document_id": (
                    document.get("document_id")
                    or document.get("id")
                ),
                "document_name": document_name,
                "page_number": (
                    document.get("page_number")
                    or metadata.get("page_number")
                ),
                "source_url": (
                    document.get("source_url")
                    or document.get("source")
                ),
                "score": (
                    document.get("score")
                    or metadata.get("score")
                ),
                "reranker_score": (
                    document.get("reranker_score")
                    or metadata.get("reranker_score")
                ),
            }

            citation_key = (
                citation["document_id"],
                citation["document_name"],
                citation["page_number"],
                citation["source_url"],
            )

            if citation_key in seen:
                continue

            seen.add(citation_key)
            citations.append(citation)

        return citations


MultiAgentSupervisor = SupervisorAgent
