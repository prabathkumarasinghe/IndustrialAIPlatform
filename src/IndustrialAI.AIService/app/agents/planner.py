import json
import logging
from typing import Any

from app.agents.models import AgentPlan, PlanStep
from app.agents.tool_registry import ToolRegistry
from app.services.azure_openai_service import AzureOpenAIService

logger = logging.getLogger(__name__)


class AgentPlanner:
    def __init__(
        self,
        openai_service: AzureOpenAIService,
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
        Create an execution plan for the SupervisorAgent.

        The planner first tries to use Azure OpenAI.
        If planning fails, it returns a safe fallback plan.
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

            return self._parse_plan(
                response=response,
                objective=objective,
            )

        except Exception:
            logger.exception(
                "AI planning failed. Using fallback plan."
            )

            return self._create_fallback_plan(
                user_message=user_message,
                machine_id=machine_id,
                objective=objective,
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
10. Return valid JSON only.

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
        if isinstance(response, dict):
            payload = response
        else:
            response_text = str(response).strip()

            if response_text.startswith("```"):
                response_text = response_text.replace(
                    "```json",
                    "",
                ).replace(
                    "```",
                    "",
                ).strip()

            payload = json.loads(response_text)

        raw_steps = payload.get(
            "steps",
            [],
        )

        steps: list[PlanStep] = []

        for raw_step in raw_steps:
            if not isinstance(raw_step, dict):
                continue

            tool_name = raw_step.get(
                "tool_name"
            )

            if not tool_name:
                continue

            # Ensure the planner cannot call an unknown tool.
            self._tool_registry.get(
                tool_name
            )

            steps.append(
                PlanStep(
                    tool_name=tool_name,
                    arguments=raw_step.get(
                        "arguments",
                        {},
                    ),
                    reason=raw_step.get(
                        "reason"
                    ),
                )
            )

        if not any(
            step.tool_name == "generate_report"
            for step in steps
        ):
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

        return AgentPlan(
            objective=payload.get(
                "objective",
                objective,
            ),
            steps=steps,
        )

    def _create_fallback_plan(
        self,
        user_message: str,
        machine_id: str | None,
        objective: str,
    ) -> AgentPlan:
        message = user_message.lower()

        steps: list[PlanStep] = []

        if machine_id:
            steps.append(
                PlanStep(
                    tool_name="read_sensor",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Read current sensor data for the machine."
                    ),
                )
            )

        if any(
            keyword in message
            for keyword in [
                "safe",
                "health",
                "condition",
                "overheat",
                "temperature",
                "vibration",
            ]
        ):
            steps.append(
                PlanStep(
                    tool_name="equipment_health",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Assess the current equipment health."
                    ),
                )
            )

        if any(
            keyword in message
            for keyword in [
                "fail",
                "failure",
                "risk",
                "breakdown",
                "predict",
            ]
        ):
            steps.append(
                PlanStep(
                    tool_name="predict_failure",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Estimate equipment failure risk."
                    ),
                )
            )

        if any(
            keyword in message
            for keyword in [
                "forecast",
                "future",
                "trend",
                "next",
            ]
        ):
            steps.append(
                PlanStep(
                    tool_name="forecast",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Forecast future machine behaviour."
                    ),
                )
            )

        if any(
            keyword in message
            for keyword in [
                "maintenance",
                "history",
                "last service",
                "repair",
            ]
        ):
            steps.append(
                PlanStep(
                    tool_name="maintenance_history",
                    arguments={
                        "machine_id": machine_id,
                    },
                    reason=(
                        "Retrieve previous maintenance records."
                    ),
                )
            )

        if any(
            keyword in message
            for keyword in [
                "manual",
                "safety",
                "procedure",
                "instruction",
                "sop",
                "troubleshoot",
                "maintenance",
                "operating",
            ]
        ):
            steps.append(
                PlanStep(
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
            )

        if not steps:
            steps.append(
                PlanStep(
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
            )

        steps.append(
            PlanStep(
                tool_name="generate_report",
                arguments={},
                reason=(
                    "Generate the final grounded response."
                ),
            )
        )

        return AgentPlan(
            objective=objective,
            steps=steps,
        )