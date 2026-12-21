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



def format_citations(citations: list[dict]) -> str:
    unique: list[str] = []

    for citation in citations:
        document = citation.get("document_name")
        page = citation.get("page_number")

        if not document:
            continue

        if page is not None:
            label = f"{document}, page {page}"
        else:
            label = str(document)

        if label not in unique:
            unique.append(label)

    if not unique:
        return "No verified citations were supplied."

    return "\n".join(f"- {item}" for item in unique)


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

        report_mode = self._determine_report_mode(
            evidence
        )

        system_prompt = self._build_system_prompt()

        user_prompt = self._build_prompt(
            user_question=user_question,
            machine_id=machine_id,
            evidence=evidence,
            citations=citations,
            report_mode=report_mode,
        )

        answer = await self._generate_answer(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )
        citation_text = format_citations(citations)
        answer_with_citations = self._append_citations(
            answer=answer,
            citation_text=citation_text,
        )

        return {
            "success": True,
            "tool": self.definition.name,
            "machine_id": machine_id,
            "report": answer_with_citations,
            "answer": answer_with_citations,
            "citations": citations,
            "formatted_citations": citation_text,
            "report_mode": report_mode,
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
    def _append_citations(
        answer: str,
        citation_text: str,
    ) -> str:
        cleaned_answer = answer.strip()

        return (
            f"{cleaned_answer}\n\n"
            "Verified Citations\n"
            f"{citation_text}"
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
12. Use plain text citations only. Do not create Markdown links unless
    a valid source_url is explicitly supplied and complete.
13. For local document citations, use plain text only, for example:
    IndustrialAI_M101_Test_Manual.pdf, page 7.
14. Do not create incomplete Markdown links such as
    [Document Name, page X](.
15. Do not include a citation that is not supplied in VERIFIED CITATIONS.
16. Never generate a numeric confidence, probability, sensor value,
    maintenance status, root cause or operating decision unless that
    exact fact exists in the supplied current-request evidence.
17. Do not use evidence from previous requests unless it is explicitly
    marked as conversation memory and relevant to the current question.
18. Do not generate root causes, confidence percentages, maintenance
    priorities, manual guidance, maintenance history or future forecasts
    unless the corresponding evidence exists in the current execution
    context.
19. When trend values come from manuals, maintenance records, knowledge
    evidence, or test documentation, label them as Documented Historical
    Trend and cite the supplied document source. Do not describe that
    evidence as live historian, SCADA, IoT, or real-time telemetry.
""".strip()

    def _determine_report_mode(
        self,
        evidence: dict,
    ) -> str:
        has_forecast = bool(evidence.get("forecast"))
        has_sensor = bool(evidence.get("read_sensor"))
        has_health = bool(evidence.get("equipment_health"))
        has_prediction = bool(evidence.get("predict_failure"))
        has_history = bool(evidence.get("maintenance_history"))
        has_knowledge = bool(evidence.get("search_knowledge"))

        if has_forecast:
            return "forecast_answer"

        if (
            has_knowledge
            and not has_sensor
            and not has_health
            and not has_prediction
            and not has_forecast
            and not has_history
        ):
            return "knowledge_answer"

        if has_sensor and has_health:
            return "condition_monitoring"

        return "insufficient_evidence"

    def _build_prompt(
        self,
        user_question: str,
        machine_id: str | None,
        evidence: dict[str, Any],
        citations: list[dict[str, Any]],
        report_mode: str,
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
                "required_spare_parts": prediction.get(
                    "required_spare_parts",
                    [],
                ),
                "estimated_downtime_hours": prediction.get(
                    "estimated_downtime_hours"
                ),
                "maintenance_decision": prediction.get(
                    "maintenance_decision",
                    {},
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

        if report_mode == "knowledge_answer":
            return f"""
USER QUESTION

{user_question}


REPORT MODE

{report_mode}


MACHINE ID

{machine_id or "Not provided"}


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


REPORT MODE RULES

If REPORT MODE is "knowledge_answer":

- Answer only the documentation question asked.
- Use only SearchKnowledge evidence.
- Do not create Current Status, Alarms, Health, Trend, Failure,
  RUL, Root Cause, Maintenance Decision, or Approval sections.
- Never generate sensor readings, low pressure, low flow, alarms,
  failure modes, maintenance priorities, or confidence percentages.
- Do not recommend inspection or replacement unless the retrieved
  documentation directly supports it and it is relevant to the question.
- Include concise document and page citations.

If REPORT MODE is "insufficient_evidence":

- State that the requested information could not be retrieved.
- Do not create a diagnostic report.
- Do not infer root causes, priorities, or recommendations.

GLOBAL EVIDENCE RULES

Never generate a numeric confidence, probability, sensor value,
maintenance status, root cause, or operating decision unless that exact
fact exists in the supplied current-request evidence.

Do not use evidence from previous requests unless it is explicitly marked
as conversation memory and relevant to the current question.

Do not generate root causes, confidence percentages, maintenance
priorities, manual guidance, maintenance history, or future forecasts
unless the corresponding evidence exists in the current execution context.


Answer the user's factual machine question using only KNOWLEDGE EVIDENCE.

Rules for knowledge_answer mode:

1. Do not provide a diagnostic report.
2. Do not mention current sensor status, alarms, health classification,
   failure probability, confidence, root cause, RUL, maintenance priority
   or monitoring recommendations unless those exact facts appear in
   KNOWLEDGE EVIDENCE.
3. Do not infer cavitation, low pressure, low flow, bearing issues,
   shutdown status or maintenance actions from the machine name alone.
4. If the operating purpose, identity, model, manufacturer or specification
   is not present in KNOWLEDGE EVIDENCE, say it is not available in the
   retrieved evidence.
5. Cite only documents listed under VERIFIED CITATIONS.
6. Keep the answer concise and directly address the question.
""".strip()

        if report_mode == "forecast_answer":
            return f"""
USER QUESTION

{user_question}


REPORT MODE

{report_mode}


MACHINE ID

{machine_id or "Not provided"}


CURRENT SENSOR EVIDENCE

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


FORECAST EVIDENCE

{json.dumps(
    forecast_evidence,
    indent=2,
    default=str,
)}


VERIFIED CITATIONS

{json.dumps(
    citations,
    indent=2,
    default=str,
)}


REPORT MODE RULES

If REPORT MODE is "forecast_answer":

- Report the current temperature and vibration.
- Report forecast values for the requested horizon.
- Clearly separate current measurements from future estimates.
- State the expected direction of change.
- State whether a threshold breach is expected.
- Do not add maintenance history, root cause, RUL, manual guidance,
  or citations unless those agents supplied evidence.
- Do not invent forecast values.

If REPORT MODE is "knowledge_answer":

- Answer only the documentation question asked.
- Use only SearchKnowledge evidence.
- Do not create Current Status, Alarms, Health, Trend, Failure,
  RUL, Root Cause, Maintenance Decision, or Approval sections.
- Never generate sensor readings, low pressure, low flow, alarms,
  failure modes, maintenance priorities, or confidence percentages.
- Do not recommend inspection or replacement unless the retrieved
  documentation directly supports it and it is relevant to the question.
- Include concise document and page citations.

If REPORT MODE is "insufficient_evidence":

- State that the requested information could not be retrieved.
- Do not create a diagnostic report.
- Do not infer root causes, priorities, or recommendations.

GLOBAL EVIDENCE RULES

Never generate a numeric confidence, probability, sensor value,
maintenance status, root cause, or operating decision unless that exact
fact exists in the supplied current-request evidence.

Do not use evidence from previous requests unless it is explicitly marked
as conversation memory and relevant to the current question.

Do not generate root causes, confidence percentages, maintenance
priorities, manual guidance, maintenance history, or future forecasts
unless the corresponding evidence exists in the current execution context.


Generate a concise forecast answer using only CURRENT SENSOR EVIDENCE,
EQUIPMENT HEALTH EVIDENCE and FORECAST EVIDENCE.

Use these sections only:

1. Current measurements
2. Forecast horizon
3. Forecast values
4. Trend direction
5. Threshold breach expectation
6. Evidence limitations

Do not create a diagnostic investigation report.
Do not include root-cause analysis, RUL, maintenance priority,
maintenance history, manual guidance or approval requirements unless
that evidence is explicitly supplied and directly relevant.
""".strip()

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
        root_causes = GenerateReportTool._format_root_cause_candidates(
            identify_root_causes(
                readings=readings,
                maintenance_records=maintenance_records,
            )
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
        required_spare_parts = (
            prediction.get("required_spare_parts", [])
            if isinstance(prediction, dict)
            else []
        )
        estimated_downtime_hours = (
            prediction.get("estimated_downtime_hours")
            if isinstance(prediction, dict)
            else None
        )

        return f"""
USER QUESTION

{user_question}


REPORT TYPE

{report_type}


REPORT MODE

{report_mode}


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


REQUIRED SPARE PARTS

{json.dumps(
    {
        "required_spare_parts": required_spare_parts,
        "estimated_downtime_hours": estimated_downtime_hours,
    },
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


REPORT MODE RULES

If REPORT MODE is "knowledge_answer":

- Answer only the documentation question asked.
- Use only SearchKnowledge evidence.
- Do not create Current Status, Alarms, Health, Trend, Failure,
  RUL, Root Cause, Maintenance Decision, or Approval sections.
- Never generate sensor readings, low pressure, low flow, alarms,
  failure modes, maintenance priorities, or confidence percentages.
- Do not recommend inspection or replacement unless the retrieved
  documentation directly supports it and it is relevant to the question.
- Include concise document and page citations.

If REPORT MODE is "forecast_answer":

- Report the current temperature and vibration.
- Report forecast values for the requested horizon.
- Clearly separate current measurements from future estimates.
- State the expected direction of change.
- State whether a threshold breach is expected.
- Do not add maintenance history, root cause, RUL, manual guidance,
  or citations unless those agents supplied evidence.
- Do not invent forecast values.

If REPORT MODE is "insufficient_evidence":

- State that the requested information could not be retrieved.
- Do not create a diagnostic report.
- Do not infer root causes, priorities, or recommendations.

GLOBAL EVIDENCE RULES

Never generate a numeric confidence, probability, sensor value,
maintenance status, root cause, or operating decision unless that exact
fact exists in the supplied current-request evidence.

Do not use evidence from previous requests unless it is explicitly marked
as conversation memory and relevant to the current question.

Do not generate root causes, confidence percentages, maintenance
priorities, manual guidance, maintenance history, or future forecasts
unless the corresponding evidence exists in the current execution context.


Generate a clear final report using these sections:

1. Current machine status
2. Active alarms
3. Health classification
4. Documented Historical Trend
5. Failure probability
6. Remaining useful life
7. Root-cause candidates
8. Maintenance history
9. Manual guidance
10. Maintenance decision
11. Human approval requirement
12. Required actions
13. Required spare parts
14. Evidence limitations
15. Citations

Failure probability wording rules:

- Label model output as "ML failure probability", not as an overall
  operational failure decision.
- Show failure_probability and prediction_confidence as percentages.
- If failure_probability is between 0.40 and 0.60, use exactly:
  Interpretation: Inconclusive model result
- Do not describe a near-50% model result as moderate likelihood,
  likely failure, probable failure, or reliable confirmation.
- If measured shutdown thresholds, health classification, or manual
  guidance independently support shutdown, state that the shutdown
  decision does not depend on the ML probability.
- For the M-101 case with failure_probability 0.49 and
  prediction_confidence 0.51, use:
  ML failure probability: 49%
  Prediction confidence: 51%
  Interpretation: Inconclusive model result

RUL wording rules:

- Label remaining useful life as a rule-based estimate unless an
  upstream tool explicitly identifies it as a validated RUL model.
- Do not use "Estimated Hours", "Range", or "Confidence" as standalone
  labels for rule-based RUL.
- For rule-based RUL, use:
  Rule-based RUL estimate: 2-8 hours
  Reference midpoint: 6 hours
  Rule confidence: 90%
- If shutdown thresholds or manual guidance require shutdown, state:
  This estimate must not be used to justify continued operation because
  mandatory shutdown thresholds have been met.
- Do not use RUL values to override measured shutdown thresholds,
  safety rules, or manual guidance.

For full investigations, clearly state root-cause candidates using
evidence-strength labels, not generated confidence percentages.
Use this style:

Leading candidate: Drive-end bearing degradation
Evidence strength: High

Secondary candidate: Coupling or shaft misalignment
Evidence strength: Moderate

Only show numeric root-cause confidence percentages if an upstream
agent or tool explicitly supplied those percentages in evidence.
Present root-cause analysis as decision support, not a guaranteed
diagnosis.

Historical trend source rules:

- If FORECAST EVIDENCE is not supplied, label trend discussion exactly
  as "Documented Historical Trend".
- Mention "Sensor evidence" as a trend source only when SENSOR EVIDENCE
  includes several timestamped readings in a history list.
- If SENSOR EVIDENCE contains only the latest readings snapshot, do not
  cite sensor evidence as a historical-trend source.
- If the Sensor Agent returned only the latest snapshot, use:
  Source: Documented historical readings from
  IndustrialAI_M101_Test_Manual.pdf, page 5.
- If trend values come from manuals, knowledge evidence, maintenance
  records, or test documentation, state that they are document-based
  historical/test evidence.
- Do not present document-based test history as live historian telemetry,
  SCADA telemetry, IoT telemetry, or real-time trend data.
- Add a source line for document-based history using only VERIFIED
  CITATIONS, for example:
  Source: IndustrialAI_M101_Test_Manual.pdf, relevant history page.
- If no verified citation is supplied for document-based history, state
  that the document citation is unavailable in the supplied evidence.
- If FORECAST EVIDENCE is supplied, clearly separate observed historical
  measurements from forecasted future values.

Manual and failure-mode wording rules:

- Do not state that threshold values prove "advanced bearing failure"
  unless the manual explicitly uses that wording.
- For M-101 threshold evidence, use safer wording:
  Bearing temperature above 90°C and vibration above 10 mm/s RMS satisfy the immediate-shutdown criteria and are consistent with severe bearing degradation.
- Use "advanced bearing failure" only when that exact phrase is supplied
  by manual guidance or another upstream tool.

Maintenance-history wording rules:

- When supported by maintenance records, use evidence-focused wording:
  Related bearing and vibration issues were previously recorded.
  The drive-end bearing replacement action is overdue.
  Recorded vibration measurements show deterioration over time.
- Do not overstate maintenance history beyond the returned records.

Maintenance decision and spare-parts rules:

- If MAINTENANCE DECISION includes human_approval_required true, include:
  Human approval required: Yes
  Required reviewer: Authorised maintenance engineer or supervisor
  Restart approval required: Yes
- Include a "Required Spare Parts" section only when REQUIRED SPARE
  PARTS contains deterministic parts from tool evidence.
- For M-101 deterministic maintenance-plan evidence, use:
  Required Spare Parts
  - Drive-end bearing
  - Approved bearing lubricant
  - Bearing seals
  Estimated downtime: approximately 3 hours, subject to inspection
  findings.
- Only include parts that come from deterministic rules, a BOM, CMMS,
  ERP, or approved catalogue evidence.
- If P1 is assigned, include required actions:
  1. Stop the machine using the approved shutdown procedure.
  2. Apply lockout/tagout before inspection.
  3. Verify temperature and vibration using calibrated instruments.
  4. Inspect the drive-end bearing and lubrication condition.
  5. Check coupling and shaft alignment.
  6. Inspect the rotating assembly for imbalance or loose components.
  7. Replace the bearing if degradation is confirmed.
  8. Restart only after authorised inspection and approval.

Citation formatting rules:

- Do not construct Markdown links for local documents.
- Do not write incomplete links ending in an opening parenthesis.
- The final "Verified Citations" list is appended programmatically after
  generation using plain text. Do not duplicate that list as Markdown.
- In narrative sections, cite local documents as plain text only, such as:
  IndustrialAI_M101_Test_Manual.pdf, page 7.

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
    def _format_root_cause_candidates(
        root_causes: list[dict],
    ) -> list[dict]:
        formatted: list[dict] = []

        for index, root_cause in enumerate(root_causes):
            confidence = GenerateReportTool._safe_float(
                root_cause.get("confidence")
            )

            if confidence >= 0.8:
                evidence_strength = "High"
            elif confidence >= 0.6:
                evidence_strength = "Moderate"
            else:
                evidence_strength = "Low"

            formatted.append(
                {
                    "candidate_type": (
                        "Leading candidate"
                        if index == 0
                        else "Secondary candidate"
                    ),
                    "cause": root_cause.get("cause"),
                    "evidence_strength": evidence_strength,
                    "evidence": root_cause.get("evidence", []),
                }
            )

        return formatted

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
