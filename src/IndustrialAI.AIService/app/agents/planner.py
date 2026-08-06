import json
import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from app.agents.models import AgentPlan, PlanStep
from app.agents.tool_registry import ToolRegistry

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from app.services.azure_openai_service import AzureOpenAIService

FULL_PREDICTIVE_MAINTENANCE_PLAN = [
    "read_sensor",
    "equipment_health",
    "predict_failure",
    "search_knowledge",
    "maintenance_history",
    "generate_report",
]

ALARM_INVESTIGATION_PLAN = [
    "read_sensor",
    "equipment_health",
    "predict_failure",
    "forecast",
    "maintenance_history",
    "search_knowledge",
    "generate_report",
]

PREDICTIVE_MAINTENANCE_TERMS = (
    "predictive maintenance",
    "likely to fail",
    "failure risk",
    "bearing degradation",
    "remaining useful life",
    "rul",
    "overheating",
    "safe to continue",
)

ALARM_INVESTIGATION_TERMS = (
    "alarm",
    "high vibration",
    "overheating",
    "pressure alarm",
    "critical alert",
    "investigate",
    "abnormal",
    "unsafe",
)


@dataclass
class MultiAgentPlan:
    agents: list[str] = field(default_factory=list)
    include_forecast: bool = False
    reason: str = ""


def requires_alarm_investigation(message: str) -> bool:
    text = message.lower()

    return any(
        term in text
        for term in ALARM_INVESTIGATION_TERMS
    )


class AgentPlanner:
    def __init__(
        self,
        openai_service: "AzureOpenAIService",
        tool_registry: ToolRegistry,
    ) -> None:
        self._openai_service = openai_service
        self._tool_registry = tool_registry

    async def create_plan(
        self,
        user_message: str,
        machine_id: str | None,
        objective: str,
    ) -> AgentPlan:
        """
        Create and validate an execution plan.

        Azure OpenAI is attempted first. If AI planning or parsing
        fails, a deterministic fallback plan is generated.

        Both AI and fallback plans pass through deterministic
        validation before being returned.
        """

        available_tools = self._tool_registry.list_tools()

        prompt = self._build_prompt(
            user_message=user_message,
            machine_id=machine_id,
            objective=objective,
            available_tools=available_tools,
        )

        try:
            response = await self._openai_service.generate(
                prompt=prompt,
            )

            plan = self._parse_plan(
                response=response,
                objective=objective,
            )

            plan = self._ensure_required_tools(
                user_message=user_message,
                machine_id=machine_id,
                plan=plan,
            )

            logger.info(
                "Validated AI plan: %s",
                [
                    step.tool_name
                    for step in plan.steps
                ],
            )

            return plan

        except Exception:
            logger.exception(
                "AI planning failed. Using fallback plan."
            )

            plan = self._create_fallback_plan(
                user_message=user_message,
                machine_id=machine_id,
                objective=objective,
            )

            plan = self._ensure_required_tools(
                user_message=user_message,
                machine_id=machine_id,
                plan=plan,
            )

            logger.info(
                "Validated fallback plan: %s",
                [
                    step.tool_name
                    for step in plan.steps
                ],
            )

            return plan

    @staticmethod
    async def create_multi_agent_plan(
        message: str,
        machine_id: str | None,
    ) -> MultiAgentPlan:
        text = message.lower().strip()

        agents: list[str] = []

        sensor_terms = (
            "current condition",
            "current status",
            "sensor",
            "temperature",
            "vibration",
            "pressure",
            "flow",
            "rpm",
            "motor current",
            "energy consumption",
            "health",
            "alarm",
            "safe to operate",
        )

        prediction_terms = (
            "predict",
            "failure probability",
            "remaining useful life",
            "rul",
            "failure mode",
            "root cause",
            "likely to fail",
        )

        knowledge_terms = (
            "manual",
            "sop",
            "procedure",
            "threshold",
            "operating limit",
            "shutdown procedure",
            "restart condition",
            "equipment identity",
            "machine identity",
            "manufacturer",
            "model",
            "specification",
            "operating purpose",
            "purpose",
            "purpose of",
            "what is",
            "what are",
            "what is the purpose",
            "what are the specifications",
            "describe",
        )

        maintenance_terms = (
            "maintenance history",
            "previous maintenance",
            "previous repair",
            "inspection history",
            "spare parts",
            "replacement",
            "maintenance plan",
            "work order",
            "downtime",
        )

        forecast_terms = (
            "forecast",
            "predict trend",
            "future trend",
            "next hour",
            "next 6 hours",
            "next six hours",
            "next day",
            "temperature forecast",
            "vibration forecast",
            "pressure forecast",
        )

        include_forecast = any(
            term in text
            for term in forecast_terms
        )

        if any(term in text for term in sensor_terms):
            agents.append("sensor_agent")

        if any(term in text for term in prediction_terms):
            if "sensor_agent" not in agents:
                agents.append("sensor_agent")

            agents.append("prediction_agent")

        if any(term in text for term in knowledge_terms):
            agents.append("knowledge_agent")

        if any(term in text for term in maintenance_terms):
            agents.append("maintenance_agent")

        if include_forecast:
            if "sensor_agent" not in agents:
                agents.append("sensor_agent")

            if "prediction_agent" not in agents:
                agents.append("prediction_agent")

        # Safety decisions need operational, prediction,
        # knowledge and maintenance evidence.
        safety_terms = (
            "should we stop",
            "safe to continue",
            "immediate shutdown",
            "can it continue operating",
        )

        if any(term in text for term in safety_terms):
            for agent_name in (
                "sensor_agent",
                "prediction_agent",
                "knowledge_agent",
                "maintenance_agent",
            ):
                if agent_name not in agents:
                    agents.append(agent_name)

        # Never allow a report-only plan for a factual machine question.
        if not agents:
            agents.append("knowledge_agent")

        # Reporting always runs last.
        if "reporting_agent" not in agents:
            agents.append("reporting_agent")

        return MultiAgentPlan(
            agents=list(dict.fromkeys(agents)),
            include_forecast=include_forecast,
            reason="Agents selected from the user request.",
        )

    @staticmethod
    def _build_prompt(
        user_message: str,
        machine_id: str | None,
        objective: str,
        available_tools: list[dict[str, str]],
    ) -> str:
        return f"""
You are the planning agent for an Industrial AI platform.

Create a tool execution plan for the user's request.

USER MESSAGE:
{user_message}

MACHINE ID:
{machine_id}

OBJECTIVE:
{objective}

AVAILABLE TOOLS:
{json.dumps(available_tools, indent=2)}

Rules:
1. Use only tool names listed in AVAILABLE TOOLS.
2. Do not include generate_report as an evidence-producing step.
3. Add generate_report only as the final step.
4. Use search_knowledge for questions involving manuals,
   safety instructions, SOPs, maintenance guidance or troubleshooting.
5. Use read_sensor when live or recent sensor information is required.
6. Use predict_failure when failure risk or probability is requested.
7. Use equipment_health when machine condition or safety is requested.
8. Use forecast when future sensor behaviour is requested.
9. Use maintenance_history when previous maintenance information is needed.
10. For overheating, abnormal behaviour, critical conditions,
    shutdown decisions or safety-to-operate questions, include:
    read_sensor, equipment_health, predict_failure,
    search_knowledge and maintenance_history.
11. Return valid JSON only.

Required JSON format:

{{
  "objective": "string",
  "steps": [
    {{
      "tool_name": "string",
      "arguments": {{}},
      "reason": "string"
    }}
  ]
}}
""".strip()

    def _parse_plan(
        self,
        response: Any,
        objective: str,
    ) -> AgentPlan:
        """
        Parse and normalize the raw Azure OpenAI planner response.
        """

        if isinstance(response, dict):
            payload = response
        else:
            response_text = str(response).strip()

            if response_text.startswith("```"):
                response_text = (
                    response_text
                    .replace("```json", "")
                    .replace("```JSON", "")
                    .replace("```", "")
                    .strip()
                )

            payload = json.loads(response_text)

        if not isinstance(payload, dict):
            raise ValueError(
                "Planner response must be a JSON object."
            )

        raw_steps = payload.get(
            "steps",
            [],
        )

        if not isinstance(raw_steps, list):
            raise ValueError(
                "Planner response 'steps' must be a list."
            )

        steps: list[PlanStep] = []
        added_tools: set[str] = set()

        for raw_step in raw_steps:
            if not isinstance(raw_step, dict):
                continue

            tool_name = raw_step.get(
                "tool_name"
            )

            if not isinstance(tool_name, str):
                continue

            tool_name = tool_name.strip()

            if not tool_name:
                continue

            # GenerateReportTool is added once at the end.
            if tool_name == "generate_report":
                continue

            # Prevent duplicate tool executions.
            if tool_name in added_tools:
                continue

            # Raise if the LLM selected an unknown tool.
            self._tool_registry.get(
                tool_name
            )

            arguments = raw_step.get(
                "arguments",
                {},
            )

            if not isinstance(arguments, dict):
                arguments = {}

            reason = raw_step.get(
                "reason"
            )

            if reason is not None:
                reason = str(reason)

            steps.append(
                PlanStep(
                    tool_name=tool_name,
                    arguments=arguments,
                    reason=reason,
                )
            )

            added_tools.add(
                tool_name
            )

        # Always add generate_report exactly once.
        self._tool_registry.get(
            "generate_report"
        )

        steps.append(
            PlanStep(
                tool_name="generate_report",
                arguments={},
                reason=(
                    "Generate the final grounded report "
                    "from collected evidence."
                ),
            )
        )

        parsed_objective = payload.get(
            "objective",
            objective,
        )

        if not isinstance(parsed_objective, str):
            parsed_objective = objective

        return AgentPlan(
            objective=parsed_objective,
            steps=steps,
        )

    def _ensure_required_tools(
        self,
        user_message: str,
        machine_id: str | None,
        plan: AgentPlan,
    ) -> AgentPlan:
        """
        Apply deterministic validation to an execution plan.

        Critical diagnostic tools are added when required,
        duplicates are removed, arguments are completed and
        generate_report is always placed last.
        """

        message = user_message.lower()

        alarm_investigation = (
            machine_id is not None
            and requires_alarm_investigation(message)
        )
        full_diagnostic = (
            alarm_investigation
            or self._is_full_predictive_maintenance(
                message=message,
                machine_id=machine_id,
            )
        )
        required_plan = (
            ALARM_INVESTIGATION_PLAN
            if alarm_investigation
            else FULL_PREDICTIVE_MAINTENANCE_PLAN
        )

        step_by_name: dict[str, PlanStep] = {}

        # Remove duplicates and generate_report.
        for step in plan.steps:
            tool_name = step.tool_name

            if tool_name == "generate_report":
                continue

            if tool_name in step_by_name:
                continue

            self._tool_registry.get(
                tool_name
            )

            step_by_name[tool_name] = step

        if full_diagnostic:
            required_steps = {
                "read_sensor": PlanStep(
                    tool_name="read_sensor",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Read current sensor measurements "
                        "for the diagnostic investigation."
                    ),
                ),
                "equipment_health": PlanStep(
                    tool_name="equipment_health",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Assess the machine's current health "
                        "and operational safety."
                    ),
                ),
                "predict_failure": PlanStep(
                    tool_name="predict_failure",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Estimate the probability and severity "
                        "of equipment failure."
                    ),
                ),
                "forecast": PlanStep(
                    tool_name="forecast",
                    arguments={
                        "machine_id": machine_id,
                        "metric": "temperature",
                        "hours": 6,
                    },
                    reason=(
                        "Read historical trend and forecast "
                        "near-term alarm behaviour."
                    ),
                ),
                "search_knowledge": PlanStep(
                    tool_name="search_knowledge",
                    arguments={
                        "query": user_message,
                        "machine_id": machine_id,
                        "top_k": 5,
                    },
                    reason=(
                        "Search safety manuals, operating procedures "
                        "and troubleshooting guidance."
                    ),
                ),
                "maintenance_history": PlanStep(
                    tool_name="maintenance_history",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Review previous maintenance and "
                        "repair records."
                    ),
                ),
            }

            for tool_name, required_step in required_steps.items():
                if tool_name not in required_plan:
                    continue

                self._tool_registry.get(
                    tool_name
                )

                if tool_name not in step_by_name:
                    step_by_name[tool_name] = required_step
                    continue

                # Complete missing required arguments on LLM steps.
                existing_step = step_by_name[tool_name]

                merged_arguments = {
                    **required_step.arguments,
                    **existing_step.arguments,
                }

                step_by_name[tool_name] = PlanStep(
                    tool_name=existing_step.tool_name,
                    arguments=merged_arguments,
                    reason=(
                        existing_step.reason
                        or required_step.reason
                    ),
                )

            diagnostic_order = [
                tool_name
                for tool_name in required_plan
                if tool_name != "generate_report"
            ]

            validated_steps = [
                step_by_name[tool_name]
                for tool_name in diagnostic_order
                if tool_name in step_by_name
            ]

            diagnostic_tool_names = set(
                diagnostic_order
            )

            # Keep any additional valid tools chosen by the LLM.
            validated_steps.extend(
                step
                for tool_name, step in step_by_name.items()
                if tool_name not in diagnostic_tool_names
            )

        else:
            validated_steps = list(
                step_by_name.values()
            )

        self._tool_registry.get(
            "generate_report"
        )

        validated_steps.append(
            PlanStep(
                tool_name="generate_report",
                arguments={},
                reason=(
                    "Generate the final grounded report "
                    "from collected evidence."
                ),
            )
        )

        return AgentPlan(
            objective=plan.objective,
            steps=validated_steps,
        )

    def _create_fallback_plan(
        self,
        user_message: str,
        machine_id: str | None,
        objective: str,
    ) -> AgentPlan:
        """
        Create a deterministic plan when AI planning fails.
        """

        message = user_message.lower()

        steps: list[PlanStep] = []
        added_tools: set[str] = set()

        def add_step(
            tool_name: str,
            arguments: dict[str, Any],
            reason: str,
        ) -> None:
            if tool_name in added_tools:
                return

            self._tool_registry.get(
                tool_name
            )

            steps.append(
                PlanStep(
                    tool_name=tool_name,
                    arguments=arguments,
                    reason=reason,
                )
            )

            added_tools.add(
                tool_name
            )

        is_alarm_investigation = (
            machine_id is not None
            and requires_alarm_investigation(message)
        )
        is_diagnostic = (
            is_alarm_investigation
            or self._is_full_predictive_maintenance(
                message=message,
                machine_id=machine_id,
            )
        )

        if is_diagnostic:
            add_step(
                tool_name="read_sensor",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Read the latest sensor measurements "
                    "for the machine."
                ),
            )

            add_step(
                tool_name="equipment_health",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Assess the machine's current health "
                    "and operational condition."
                ),
            )

            add_step(
                tool_name="predict_failure",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Estimate the machine's failure risk."
                ),
            )

            if is_alarm_investigation:
                add_step(
                    tool_name="forecast",
                    arguments={
                        "machine_id": machine_id,
                        "metric": "temperature",
                        "hours": 6,
                    },
                    reason=(
                        "Read historical trend and forecast "
                        "near-term alarm behaviour."
                    ),
                )

            add_step(
                tool_name="search_knowledge",
                arguments={
                    "query": user_message,
                    "machine_id": machine_id,
                    "top_k": 5,
                },
                reason=(
                    "Search manuals, safety instructions "
                    "and troubleshooting guidance."
                ),
            )

            add_step(
                tool_name="maintenance_history",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Review previous maintenance "
                    "and repair records."
                ),
            )

        elif any(
            term in message
            for term in (
                "maintenance history",
                "last service",
                "service history",
                "maintenance record",
                "repair history",
            )
        ):
            add_step(
                tool_name="maintenance_history",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Retrieve previous maintenance records."
                ),
            )

        elif any(
            term in message
            for term in (
                "manual",
                "document",
                "procedure",
                "sop",
                "instruction",
                "troubleshoot",
            )
        ):
            add_step(
                tool_name="search_knowledge",
                arguments={
                    "query": user_message,
                    "machine_id": machine_id,
                    "top_k": 5,
                },
                reason=(
                    "Search manuals and enterprise knowledge."
                ),
            )

        elif any(
            term in message
            for term in (
                "health",
                "condition",
            )
        ):
            if machine_id:
                add_step(
                    tool_name="read_sensor",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Read current sensor data "
                        "for the machine."
                    ),
                )

            add_step(
                tool_name="equipment_health",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Assess the current equipment health."
                ),
            )

        elif any(
            term in message
            for term in (
                "fail",
                "failure",
                "risk",
                "breakdown",
                "predict",
            )
        ):
            if machine_id:
                add_step(
                    tool_name="read_sensor",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Read current sensor data before "
                        "predicting failure."
                    ),
                )

            add_step(
                tool_name="predict_failure",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Estimate equipment failure risk."
                ),
            )

            add_step(
                tool_name="maintenance_history",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Review previous maintenance "
                    "and failure records."
                ),
            )

        elif any(
            term in message
            for term in (
                "forecast",
                "future",
                "trend",
                "next",
            )
        ):
            add_step(
                tool_name="forecast",
                arguments={
                    "machine_id": machine_id,
                },
                reason=(
                    "Forecast future machine behaviour."
                ),
            )

        else:
            add_step(
                tool_name="search_knowledge",
                arguments={
                    "query": user_message,
                    "machine_id": machine_id,
                    "top_k": 5,
                },
                reason=(
                    "Search available industrial knowledge "
                    "for relevant evidence."
                ),
            )

        add_step(
            tool_name="generate_report",
            arguments={},
            reason=(
                "Generate the final grounded response "
                "from collected evidence."
            ),
        )

        return AgentPlan(
            objective=objective,
            steps=steps,
        )

    @staticmethod
    def _is_full_predictive_maintenance(
        message: str,
        machine_id: str | None,
    ) -> bool:
        return (
            machine_id is not None
            and any(
                term in message
                for term in PREDICTIVE_MAINTENANCE_TERMS
            )
        )


Planner = AgentPlanner
