import json
from typing import TYPE_CHECKING, Any

from app.maintenance.maintenance_advisor import (
    determine_action,
    identify_root_causes,
)
from app.agents.models import AgentContext, ToolDefinition
from app.tools.base_tool import BaseTool

if TYPE_CHECKING:
    from app.services.azure_openai_service import AzureOpenAIService


def determine_report_type(evidence: dict) -> str:
    def has_evidence(*keys: str) -> bool:
        return any(
            key in evidence and evidence.get(key) is not None
            for key in keys
        )

    if (
        has_evidence("read_sensor", "sensor_readings")
        and has_evidence("predict_failure", "failure_prediction")
        and has_evidence("maintenance_history")
    ):
        return "full_investigation"

    if has_evidence("search_knowledge", "knowledge_evidence"):
        return "knowledge_answer"

    if has_evidence("maintenance_history"):
        return "maintenance_summary"

    if has_evidence("forecast"):
        return "forecast_report"

    return "general_report"


class GenerateReportTool(BaseTool):
    def __init__(
        self,
        openai_service: "AzureOpenAIService",
    ) -> None:
        self._openai_service = openai_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="generate_report",
            description=(
                "Generates the final grounded industrial AI report "
                "from structured tool evidence and verified citations."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "user_question": {
                        "type": "string",
                    },
                    "machine_id": {
                        "type": [
                            "string",
                            "null",
                        ],
                    },
                    "evidence": {
                        "type": "object",
                    },
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                        },
                    },
                },
                "required": [
                    "user_question",
                    "evidence",
                ],
            },
        )

    async def execute(
        self,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> dict[str, Any]:
        user_question = str(
            arguments.get(
                "user_question",
                context.user_message,
            )
        )

        machine_id = (
            arguments.get("machine_id")
            or context.machine_id
        )

        evidence = arguments.get(
            "evidence",
            {},
        )

        if not isinstance(evidence, dict):
            raise ValueError(
                "The 'evidence' argument must be an object."
            )

        raw_citations = arguments.get(
            "citations",
            [],
        )

        citations = self._normalise_citations(
            raw_citations
        )

        system_prompt = self._build_system_prompt()

        user_prompt = self._build_prompt(
            user_question=user_question,
            machine_id=machine_id,
            evidence=evidence,
            citations=citations,
        )

        answer = await self._generate_answer(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        return {
            "success": True,
            "tool": self.definition.name,
            "machine_id": machine_id,
            "report": answer,
            "answer": answer,
            "citations": citations,
            "evidence_used": [
                key
                for key, value in evidence.items()
                if value is not None
            ],
        }

    async def _generate_answer(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """
        Calls the application's shared Azure OpenAI service.

        The AzureOpenAIService should expose an async generate()
        method that accepts system_prompt and user_prompt.
        """

        response = await self._openai_service.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        if isinstance(response, str):
            return response.strip()

        if isinstance(response, dict):
            content = (
                response.get("content")
                or response.get("answer")
                or response.get("response")
            )

            if content:
                return str(content).strip()

        raise ValueError(
            "AzureOpenAIService returned an unsupported response."
        )

    @staticmethod
    def _build_system_prompt() -> str:
        return """
You are an industrial maintenance and equipment reliability assistant.

Use only the evidence and verified citations supplied in the request.

Rules:

1. Do not invent sensor measurements.
2. Do not invent health scores or equipment status.
3. Do not invent failure probabilities.
4. Do not invent maintenance records.
5. Do not invent manual instructions.
6. Do not invent document names or page numbers.
7. Use only citations listed under VERIFIED CITATIONS.
8. Clearly state when required evidence is missing.
9. Distinguish measured facts, predictions and manual guidance.
10. Do not state that a machine is safe when evidence is insufficient.
11. Recommend human inspection when there is a meaningful safety risk.
12. Cite a document as [Document Name, page X] when a page is available.
13. Cite a document as [Document Name] when no page is available.
14. Do not include a citation that is not supplied in VERIFIED CITATIONS.
""".strip()

    @staticmethod
    def _build_prompt(
        user_question: str,
        machine_id: str | None,
        evidence: dict[str, Any],
        citations: list[dict[str, Any]],
    ) -> str:
        report_type = determine_report_type(evidence)

        sensor_evidence = GenerateReportTool._tool_output(
            evidence.get("read_sensor")
            or evidence.get("sensor_readings")
        )

        health_evidence = GenerateReportTool._tool_output(
            evidence.get("equipment_health")
        )

        prediction = GenerateReportTool._tool_output(
            evidence.get("predict_failure")
            or evidence.get("failure_prediction")
            or {}
        )

        prediction_evidence = (
            {
                "anomaly": prediction.get("anomaly"),
                "equipment_failure": prediction.get(
                    "equipment_failure"
                ),
                "failure_probability": prediction.get(
                    "failure_probability"
                ),
                "prediction_confidence": prediction.get(
                    "prediction_confidence"
                ),
                "failure_mode": prediction.get(
                    "failure_mode"
                ),
                "remaining_useful_life": prediction.get(
                    "remaining_useful_life"
                ),
                "maintenance_priority": prediction.get(
                    "maintenance_priority"
                ),
                "recommendations": prediction.get(
                    "recommendations",
                    [],
                ),
            }
            if isinstance(prediction, dict)
            else prediction
        )

        forecast_evidence = GenerateReportTool._tool_output(
            evidence.get("forecast")
        )

        maintenance_evidence = GenerateReportTool._tool_output(
            evidence.get("maintenance_history")
        )

        knowledge_evidence = GenerateReportTool._tool_output(
            evidence.get("search_knowledge")
            or evidence.get("knowledge_evidence")
        )

        readings = (
            sensor_evidence.get("readings", {})
            if isinstance(sensor_evidence, dict)
            else {}
        )
        maintenance_records = (
            maintenance_evidence.get("maintenance_records", [])
            if isinstance(maintenance_evidence, dict)
            else []
        )
        root_causes = identify_root_causes(
            readings=readings,
            maintenance_records=maintenance_records,
        )
        health_status = (
            health_evidence.get("status", "Unknown")
            if isinstance(health_evidence, dict)
            else "Unknown"
        )
        anomaly = (
            prediction.get("anomaly", {})
            if isinstance(prediction, dict)
            else {}
        )
        failure_probability = (
            GenerateReportTool._safe_float(
                prediction.get("failure_probability"),
            )
            if isinstance(prediction, dict)
            else 0.0
        )
        shutdown_condition = (
            GenerateReportTool._safe_float(
                readings.get("temperature"),
            ) > 90
            or GenerateReportTool._safe_float(
                readings.get("vibration"),
            ) > 10
        )
        maintenance_decision = determine_action(
            health_status=health_status,
            failure_probability=failure_probability,
            anomaly_detected=bool(anomaly.get("detected")),
            shutdown_condition=shutdown_condition,
        )

        return f"""
USER QUESTION

{user_question}


REPORT TYPE

{report_type}


MACHINE ID

{machine_id or "Not provided"}


SENSOR EVIDENCE

{json.dumps(
    sensor_evidence,
    indent=2,
    default=str,
)}


EQUIPMENT HEALTH EVIDENCE

{json.dumps(
    health_evidence,
    indent=2,
    default=str,
)}


FAILURE PREDICTION EVIDENCE

{json.dumps(
    prediction_evidence,
    indent=2,
    default=str,
)}


FORECAST EVIDENCE

{json.dumps(
    forecast_evidence,
    indent=2,
    default=str,
)}


ROOT-CAUSE CANDIDATES

{json.dumps(
    root_causes,
    indent=2,
    default=str,
)}


MAINTENANCE DECISION

{json.dumps(
    maintenance_decision,
    indent=2,
    default=str,
)}


MAINTENANCE HISTORY EVIDENCE

{json.dumps(
    maintenance_evidence,
    indent=2,
    default=str,
)}


KNOWLEDGE EVIDENCE

{json.dumps(
    knowledge_evidence,
    indent=2,
    default=str,
)}


VERIFIED CITATIONS

{json.dumps(
    citations,
    indent=2,
    default=str,
)}


Generate a clear final report using these sections:

1. Current machine status
2. Active alarms
3. Health classification
4. Historical trend
5. Failure probability
6. Remaining useful life
7. Root-cause candidates
8. Maintenance history
9. Manual guidance
10. Maintenance decision
11. Human approval requirement
12. Evidence limitations
13. Citations

For full investigations, clearly state the most likely root cause,
its confidence percentage and supporting evidence. Present root-cause
analysis as decision support, not a guaranteed diagnosis.

Never invent unavailable sensor values.
Only include claims supported by the supplied evidence.
Only include sources from VERIFIED CITATIONS.

Clearly distinguish:
- measured data,
- calculated values,
- ML predictions,
- rule-based estimates,
- maintenance records,
- manual guidance.

Do not present rule-based RUL as a validated ML prediction.
Do not issue direct machinery control commands.
Provide recommendations for qualified personnel to review.
""".strip()

    @staticmethod
    def _tool_output(value: Any) -> Any:
        if isinstance(value, dict) and "output" in value:
            return value.get("output")

        return value

    @staticmethod
    def _safe_float(value: Any) -> float:
        if value is None:
            return 0.0

        return float(value)

    @staticmethod
    def _normalise_citations(
        raw_citations: Any,
    ) -> list[dict[str, Any]]:
        if not isinstance(raw_citations, list):
            return []

        citations: list[dict[str, Any]] = []
        seen: set[
            tuple[Any, Any, Any]
        ] = set()

        for item in raw_citations:
            if not isinstance(item, dict):
                continue

            document_name = (
                item.get("document_name")
                or item.get("title")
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
                "source_url": (
                    item.get("source_url")
                    or item.get("source")
                ),
                "score": item.get("score"),
                "reranker_score": item.get(
                    "reranker_score"
                ),
            }

            citation_key = (
                citation["document_id"],
                citation["document_name"],
                citation["page_number"],
            )

            if citation_key in seen:
                continue

            seen.add(citation_key)
            citations.append(citation)

        return citations
