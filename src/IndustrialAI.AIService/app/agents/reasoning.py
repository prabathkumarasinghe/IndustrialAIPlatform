# app/agents/reasoning.py

import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class IntentType(str, Enum):
    MACHINE_SAFETY = "machine_safety"
    EQUIPMENT_HEALTH = "equipment_health"
    FAILURE_PREDICTION = "failure_prediction"
    MAINTENANCE_HISTORY = "maintenance_history"
    KNOWLEDGE_SEARCH = "knowledge_search"
    FORECAST = "forecast"
    REPORT_GENERATION = "report_generation"
    GENERAL_CHAT = "general_chat"
    UNKNOWN = "unknown"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class ReasoningResult(BaseModel):
    original_request: str
    intent: IntentType = IntentType.UNKNOWN
    machine_id: str | None = None
    goal: str = ""
    required_information: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.UNKNOWN
    requires_clarification: bool = False
    clarification_questions: list[str] = Field(default_factory=list)
    extracted_entities: dict[str, Any] = Field(default_factory=dict)
    reasoning_summary: str = ""


class ReasoningEngine:
    MACHINE_ID_PATTERN = re.compile(
        r"\bM[-\s]?\d{2,6}\b",
        re.IGNORECASE,
    )

    INTENT_KEYWORDS: dict[IntentType, list[str]] = {
        IntentType.MACHINE_SAFETY: [
            "safe",
            "safety",
            "dangerous",
            "can i operate",
            "can we operate",
            "should i stop",
            "should we stop",
            "risk",
        ],
        IntentType.EQUIPMENT_HEALTH: [
            "health",
            "condition",
            "status",
            "overheating",
            "temperature",
            "vibration",
            "pressure",
            "abnormal",
        ],
        IntentType.FAILURE_PREDICTION: [
            "failure",
            "fail",
            "breakdown",
            "prediction",
            "probability",
            "likely to fail",
        ],
        IntentType.MAINTENANCE_HISTORY: [
            "maintenance history",
            "last maintenance",
            "service history",
            "repair history",
            "previous repair",
        ],
        IntentType.KNOWLEDGE_SEARCH: [
            "manual",
            "documentation",
            "procedure",
            "instructions",
            "manufacturer recommendation",
            "knowledge base",
        ],
        IntentType.FORECAST: [
            "forecast",
            "future",
            "next week",
            "next month",
            "trend",
            "remaining useful life",
            "rul",
        ],
        IntentType.REPORT_GENERATION: [
            "report",
            "summary",
            "generate report",
            "inspection report",
            "maintenance report",
        ],
    }

    TOOL_MAPPING: dict[IntentType, list[str]] = {
        IntentType.MACHINE_SAFETY: [
            "EquipmentHealthTool",
            "PredictFailureTool",
            "MaintenanceHistoryTool",
            "SearchKnowledgeTool",
        ],
        IntentType.EQUIPMENT_HEALTH: [
            "EquipmentHealthTool",
        ],
        IntentType.FAILURE_PREDICTION: [
            "PredictFailureTool",
            "EquipmentHealthTool",
        ],
        IntentType.MAINTENANCE_HISTORY: [
            "MaintenanceHistoryTool",
        ],
        IntentType.KNOWLEDGE_SEARCH: [
            "SearchKnowledgeTool",
        ],
        IntentType.FORECAST: [
            "ForecastTool",
        ],
        IntentType.REPORT_GENERATION: [
            "GenerateReportTool",
        ],
    }

    INFORMATION_MAPPING: dict[IntentType, list[str]] = {
        IntentType.MACHINE_SAFETY: [
            "Current machine health",
            "Failure probability",
            "Recent maintenance history",
            "Safety limits and operating documentation",
        ],
        IntentType.EQUIPMENT_HEALTH: [
            "Latest sensor readings",
            "Current equipment health score",
            "Active alerts",
        ],
        IntentType.FAILURE_PREDICTION: [
            "Latest sensor readings",
            "Machine operating conditions",
            "Failure prediction score",
        ],
        IntentType.MAINTENANCE_HISTORY: [
            "Previous maintenance records",
            "Last service date",
            "Outstanding maintenance actions",
        ],
        IntentType.KNOWLEDGE_SEARCH: [
            "Relevant machine manual",
            "Manufacturer safety procedures",
            "Recommended operating limits",
        ],
        IntentType.FORECAST: [
            "Historical sensor data",
            "Current operating trend",
            "Forecast period",
        ],
        IntentType.REPORT_GENERATION: [
            "Analysis results",
            "Machine details",
            "Tool outputs",
            "Recommendations",
        ],
    }

    def analyse(
        self,
        user_request: str,
        memory_context: dict[str, Any] | None = None,
    ) -> ReasoningResult:
        if not user_request or not user_request.strip():
            return ReasoningResult(
                original_request=user_request,
                intent=IntentType.UNKNOWN,
                requires_clarification=True,
                clarification_questions=[
                    "What machine or equipment would you like me to analyse?"
                ],
                reasoning_summary="The request was empty.",
            )

        request = user_request.strip()
        normalised_request = request.lower()
        memory_context = memory_context or {}

        machine_id = self._extract_machine_id(
            request=request,
            memory_context=memory_context,
        )

        intent = self._detect_intent(normalised_request)

        goal = self._build_goal(
            intent=intent,
            machine_id=machine_id,
            request=request,
        )

        required_information = self._get_required_information(intent)

        missing_information = self._determine_missing_information(
            intent=intent,
            machine_id=machine_id,
            memory_context=memory_context,
        )

        recommended_tools = self._select_tools(intent)

        risk_level = self._determine_risk_level(
            normalised_request=normalised_request,
            intent=intent,
        )

        clarification_questions = self._build_clarification_questions(
            intent=intent,
            machine_id=machine_id,
            missing_information=missing_information,
        )

        return ReasoningResult(
            original_request=request,
            intent=intent,
            machine_id=machine_id,
            goal=goal,
            required_information=required_information,
            missing_information=missing_information,
            recommended_tools=recommended_tools,
            risk_level=risk_level,
            requires_clarification=len(clarification_questions) > 0,
            clarification_questions=clarification_questions,
            extracted_entities={
                "machine_id": machine_id,
                "intent": intent.value,
            },
            reasoning_summary=self._create_reasoning_summary(
                intent=intent,
                machine_id=machine_id,
                required_information=required_information,
                recommended_tools=recommended_tools,
                risk_level=risk_level,
            ),
        )

    def _extract_machine_id(
        self,
        request: str,
        memory_context: dict[str, Any],
    ) -> str | None:
        match = self.MACHINE_ID_PATTERN.search(request)

        if match:
            machine_id = match.group(0).upper()
            machine_id = machine_id.replace(" ", "-")

            if "-" not in machine_id:
                machine_id = machine_id.replace("M", "M-", 1)

            return machine_id

        current_machine = memory_context.get("current_machine")

        if current_machine:
            return str(current_machine).upper()

        return None

    def _detect_intent(self, request: str) -> IntentType:
        scores: dict[IntentType, int] = {}

        for intent, keywords in self.INTENT_KEYWORDS.items():
            score = sum(
                1
                for keyword in keywords
                if keyword in request
            )

            if score > 0:
                scores[intent] = score

        if not scores:
            return IntentType.GENERAL_CHAT

        return max(scores, key=scores.get)

    def _build_goal(
        self,
        intent: IntentType,
        machine_id: str | None,
        request: str,
    ) -> str:
        machine_reference = machine_id or "the selected machine"

        goals = {
            IntentType.MACHINE_SAFETY:
                f"Determine whether {machine_reference} is safe to operate",

            IntentType.EQUIPMENT_HEALTH:
                f"Evaluate the current health of {machine_reference}",

            IntentType.FAILURE_PREDICTION:
                f"Estimate the failure risk for {machine_reference}",

            IntentType.MAINTENANCE_HISTORY:
                f"Retrieve and analyse maintenance history for "
                f"{machine_reference}",

            IntentType.KNOWLEDGE_SEARCH:
                f"Find relevant technical documentation for "
                f"{machine_reference}",

            IntentType.FORECAST:
                f"Forecast future operating behaviour for "
                f"{machine_reference}",

            IntentType.REPORT_GENERATION:
                f"Generate an analysis report for {machine_reference}",

            IntentType.GENERAL_CHAT:
                "Respond to the user's general request",

            IntentType.UNKNOWN:
                "Determine what assistance the user requires",
        }

        return goals.get(intent, request)

    def _get_required_information(
        self,
        intent: IntentType,
    ) -> list[str]:
        return self.INFORMATION_MAPPING.get(intent, [])

    def _determine_missing_information(
        self,
        intent: IntentType,
        machine_id: str | None,
        memory_context: dict[str, Any],
    ) -> list[str]:
        missing_information: list[str] = []

        machine_required_intents = {
            IntentType.MACHINE_SAFETY,
            IntentType.EQUIPMENT_HEALTH,
            IntentType.FAILURE_PREDICTION,
            IntentType.MAINTENANCE_HISTORY,
            IntentType.KNOWLEDGE_SEARCH,
            IntentType.FORECAST,
            IntentType.REPORT_GENERATION,
        }

        if intent in machine_required_intents and not machine_id:
            missing_information.append("Machine identifier")

        if (
            intent == IntentType.FORECAST
            and not memory_context.get("forecast_period")
        ):
            missing_information.append("Forecast period")

        return missing_information

    def _select_tools(
        self,
        intent: IntentType,
    ) -> list[str]:
        return self.TOOL_MAPPING.get(intent, [])

    def _determine_risk_level(
        self,
        normalised_request: str,
        intent: IntentType,
    ) -> RiskLevel:
        critical_keywords = [
            "fire",
            "smoke",
            "explosion",
            "emergency",
            "severe overheating",
            "critical vibration",
            "oil leak",
            "gas leak",
            "electrical burning",
        ]

        high_risk_keywords = [
            "overheating",
            "dangerous",
            "unsafe",
            "abnormal vibration",
            "high pressure",
            "failure warning",
            "temperature too high",
        ]

        medium_risk_keywords = [
            "warning",
            "unusual noise",
            "temperature increasing",
            "performance reduced",
            "minor vibration",
        ]

        if any(
            keyword in normalised_request
            for keyword in critical_keywords
        ):
            return RiskLevel.CRITICAL

        if any(
            keyword in normalised_request
            for keyword in high_risk_keywords
        ):
            return RiskLevel.HIGH

        if any(
            keyword in normalised_request
            for keyword in medium_risk_keywords
        ):
            return RiskLevel.MEDIUM

        if intent == IntentType.MACHINE_SAFETY:
            return RiskLevel.MEDIUM

        return RiskLevel.LOW

    def _build_clarification_questions(
        self,
        intent: IntentType,
        machine_id: str | None,
        missing_information: list[str],
    ) -> list[str]:
        questions: list[str] = []

        if "Machine identifier" in missing_information:
            questions.append(
                "Which machine would you like me to analyse?"
            )

        if "Forecast period" in missing_information:
            questions.append(
                "What forecast period should I use, such as "
                "24 hours, 7 days, or 30 days?"
            )

        if intent == IntentType.UNKNOWN:
            questions.append(
                "Would you like a health check, failure prediction, "
                "maintenance review, or report?"
            )

        return questions

    def _create_reasoning_summary(
        self,
        intent: IntentType,
        machine_id: str | None,
        required_information: list[str],
        recommended_tools: list[str],
        risk_level: RiskLevel,
    ) -> str:
        machine_text = machine_id or "No machine identified"

        information_text = (
            ", ".join(required_information)
            if required_information
            else "No additional operational information required"
        )

        tools_text = (
            ", ".join(recommended_tools)
            if recommended_tools
            else "No tools selected"
        )

        return (
            f"Detected intent: {intent.value}. "
            f"Machine: {machine_text}. "
            f"Required information: {information_text}. "
            f"Recommended tools: {tools_text}. "
            f"Initial risk level: {risk_level.value}."
        )


class ReasoningService:
    """
    Compatibility facade used by SupervisorAgent.

    The richer ReasoningEngine keeps the full analysis result, while this
    service exposes the smaller API expected by the current agent workflow.
    """

    def __init__(
        self,
        engine: ReasoningEngine | None = None,
    ) -> None:
        self._engine = engine or ReasoningEngine()

    def analyse(
        self,
        user_request: str,
        memory_context: dict[str, Any] | None = None,
    ) -> ReasoningResult:
        return self._engine.analyse(
            user_request=user_request,
            memory_context=memory_context,
        )

    def extract_machine_id(
        self,
        user_request: str,
        memory_context: dict[str, Any] | None = None,
    ) -> str | None:
        return self._engine._extract_machine_id(
            request=user_request,
            memory_context=memory_context or {},
        )

    def build_objective(
        self,
        user_request: str,
        memory_context: dict[str, Any] | None = None,
    ) -> str:
        result = self.analyse(
            user_request=user_request,
            memory_context=memory_context,
        )

        return result.goal
