import logging
from typing import Any
from uuid import uuid4

from app.agents.memory import ConversationMemory
from app.agents.models import AgentContext, ToolResult
from app.agents.planner import AgentPlanner
from app.agents.reasoning import ReasoningService
from app.agents.tool_registry import ToolRegistry
from app.schemas.agent_schema import (
    AgentChatRequest,
    AgentChatResponse,
    ToolExecutionDto,
)

logger = logging.getLogger(__name__)


class SupervisorAgent:
    def __init__(
        self,
        planner: AgentPlanner,
        tool_registry: ToolRegistry,
        memory: ConversationMemory,
        reasoning_service: ReasoningService,
    ) -> None:
        self._planner = planner
        self._tool_registry = tool_registry
        self._memory = memory
        self._reasoning_service = reasoning_service

    async def run(
        self,
        request: AgentChatRequest,
    ) -> AgentChatResponse:
        conversation_id = (
            request.conversation_id
            or str(uuid4())
        )

        previous_context = await self._memory.get(
            conversation_id
        )

        machine_id = (
            request.machine_id
            or self._reasoning_service.extract_machine_id(
                request.message
            )
            or (
                previous_context.machine_id
                if previous_context
                else None
            )
        )

        context = AgentContext(
            conversation_id=conversation_id,
            user_message=request.message,
            machine_id=machine_id,
            metadata={
                "previous_tool_results": (
                    len(previous_context.tool_results)
                    if previous_context
                    else 0
                )
            },
        )

        objective = self._reasoning_service.build_objective(
            request.message
        )

        context.plan = await self._planner.create_plan(
            user_message=request.message,
            machine_id=machine_id,
            objective=objective,
        )

        # -------------------------------------------------
        # 1. Execute all evidence-producing tools first
        # -------------------------------------------------

        for step in context.plan.steps:
            if step.tool_name == "generate_report":
                continue

            await self._execute_step(
                tool_name=step.tool_name,
                arguments=step.arguments,
                context=context,
            )

        # -------------------------------------------------
        # 2. Collect evidence from the executed tools
        # -------------------------------------------------

        evidence = self._collect_evidence(
            context
        )

        # -------------------------------------------------
        # 3. Extract verified citations returned by RAG
        # -------------------------------------------------

        citations = self._extract_citations(
            context
        )

        context.metadata["evidence"] = evidence
        context.metadata["citations"] = citations

        # -------------------------------------------------
        # 4. Execute GenerateReportTool last
        # -------------------------------------------------

        await self._execute_report_tool(
            user_question=request.message,
            machine_id=machine_id,
            evidence=evidence,
            citations=citations,
            context=context,
        )

        # Save the complete context, including evidence,
        # citations and final report.
        await self._memory.save(
            context
        )

        final_answer = self._extract_final_answer(
            context
        )

        return AgentChatResponse(
            conversation_id=conversation_id,
            answer=final_answer,
            machine_id=context.machine_id,
            tools_used=[
                result.tool_name
                for result in context.tool_results
            ],
            executions=[
                ToolExecutionDto(
                    tool_name=result.tool_name,
                    status=result.status,
                    output=result.output,
                    error=result.error,
                )
                for result in context.tool_results
            ],
        )

    async def _execute_step(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> None:
        try:
            tool = self._tool_registry.get(
                tool_name
            )

            output = await tool.execute(
                arguments=arguments,
                context=context,
            )

            context.tool_results.append(
                ToolResult(
                    tool_name=tool_name,
                    status="success",
                    output=output,
                )
            )

        except Exception as exception:
            logger.exception(
                "Tool execution failed: %s",
                tool_name,
            )

            context.tool_results.append(
                ToolResult(
                    tool_name=tool_name,
                    status="failed",
                    output=None,
                    error=str(exception),
                )
            )

    async def _execute_report_tool(
        self,
        user_question: str,
        machine_id: str | None,
        evidence: dict[str, Any],
        citations: list[dict[str, Any]],
        context: AgentContext,
    ) -> None:
        try:
            report_tool = self._tool_registry.get(
                "generate_report"
            )

            report_arguments = {
                "user_question": user_question,
                "machine_id": machine_id,
                "evidence": evidence,
                "citations": citations,
            }

            final_result = await report_tool.execute(
                arguments=report_arguments,
                context=context,
            )

            context.tool_results.append(
                ToolResult(
                    tool_name="generate_report",
                    status="success",
                    output=final_result,
                )
            )

        except Exception as exception:
            logger.exception(
                "GenerateReportTool execution failed."
            )

            context.tool_results.append(
                ToolResult(
                    tool_name="generate_report",
                    status="failed",
                    output=None,
                    error=str(exception),
                )
            )

            # A final report is required to complete the request.
            raise

    @staticmethod
    def _collect_evidence(
        context: AgentContext,
    ) -> dict[str, Any]:
        """
        Convert raw tool results into the evidence structure expected
        by GenerateReportTool.
        """

        evidence: dict[str, Any] = {
            "read_sensor": None,
            "sensor_readings": None,
            "equipment_health": None,
            "predict_failure": None,
            "failure_prediction": None,
            "forecast": None,
            "maintenance_history": None,
            "search_knowledge": None,
            "knowledge_evidence": None,
        }

        tool_to_evidence_key = {
            "read_sensor": "sensor_readings",
            "read_sensor_tool": "sensor_readings",

            "equipment_health": "equipment_health",
            "equipment_health_tool": "equipment_health",

            "predict_failure": "failure_prediction",
            "failure_prediction": "failure_prediction",
            "predict_failure_tool": "failure_prediction",

            "forecast": "forecast",
            "forecast_tool": "forecast",

            "maintenance_history": "maintenance_history",
            "maintenance_history_tool": "maintenance_history",

            "search_knowledge": "knowledge_evidence",
            "search_knowledge_tool": "knowledge_evidence",
        }

        for result in context.tool_results:
            evidence_key = tool_to_evidence_key.get(
                result.tool_name
            )

            if evidence_key is None:
                continue

            evidence_item = {
                "status": result.status,
                "tool_name": result.tool_name,
                "output": result.output,
                "error": result.error,
            }
            evidence[evidence_key] = evidence_item

            if result.tool_name in evidence:
                evidence[result.tool_name] = evidence_item

        return evidence

    @staticmethod
    def _extract_citations(
        context: AgentContext,
    ) -> list[dict[str, Any]]:
        """
        Extract citation metadata only from successful
        SearchKnowledgeTool results.

        Citation names and page numbers are never generated here.
        They are copied directly from the Enterprise RAG response.
        """

        citations: list[dict[str, Any]] = []
        seen_citations: set[tuple[Any, Any, Any]] = set()

        knowledge_tool_names = {
            "search_knowledge",
            "search_knowledge_tool",
        }

        for result in context.tool_results:
            if result.tool_name not in knowledge_tool_names:
                continue

            if result.status != "success":
                continue

            if not isinstance(result.output, dict):
                continue

            raw_citations = result.output.get(
                "citations"
            )

            # Prefer the explicit citations collection returned
            # by SearchKnowledgeTool.
            if isinstance(raw_citations, list):
                citation_items = raw_citations
            else:
                # Backward-compatible fallback when documents contain
                # citation metadata but no separate citations property.
                documents = result.output.get(
                    "documents",
                    [],
                )

                citation_items = (
                    documents
                    if isinstance(documents, list)
                    else []
                )

            for item in citation_items:
                if not isinstance(item, dict):
                    continue

                document_name = item.get(
                    "document_name"
                )

                if not document_name:
                    continue

                citation = {
                    "document_id": (
                        item.get("document_id")
                        or item.get("id")
                    ),
                    "document_name": document_name,
                    "page_number": item.get(
                        "page_number"
                    ),
                    "source_url": item.get(
                        "source_url"
                    ),
                    "score": item.get(
                        "score"
                    ),
                }

                citation_key = (
                    citation["document_id"],
                    citation["document_name"],
                    citation["page_number"],
                )

                if citation_key in seen_citations:
                    continue

                seen_citations.add(
                    citation_key
                )

                citations.append(
                    citation
                )

        return citations

    @staticmethod
    def _extract_final_answer(
        context: AgentContext,
    ) -> str:
        for result in reversed(
            context.tool_results
        ):
            if (
                result.tool_name == "generate_report"
                and result.status == "success"
                and isinstance(result.output, dict)
            ):
                return str(
                    result.output.get(
                        "report",
                        result.output.get(
                            "answer",
                            "Report generation completed.",
                        ),
                    )
                )

        return (
            "The investigation completed, but no final "
            "report was generated."
        )
