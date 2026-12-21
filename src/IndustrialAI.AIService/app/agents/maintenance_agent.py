
import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.agents.execution_tracker import AgentExecutionTracker

from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class MaintenanceAgent:
    name = "maintenance_agent"

    tool_names = frozenset(
        {
            "maintenance_history",
        }
    )

    def __init__(
        self,
        maintenance_history_tool: Any,
        execution_tracker: AgentExecutionTracker,
    ) -> None:
        self._maintenance_history_tool = (
            maintenance_history_tool
        )
        self._execution_tracker = execution_tracker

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

        # 1. Retrieve maintenance history with execution tracking.
        (
            execution,
            history_output,
            error,
        ) = await self._execution_tracker.execute_tool(
            tool_name="maintenance_history",
            tool=self._maintenance_history_tool,
            arguments={
                "machine_id": machine_id,
                "message": user_message,
            },
            context=context,
        )

        if error:
            logger.error(
                "MaintenanceAgent execution failed: %s",
                error,
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="failed",
                summary="Maintenance analysis failed.",
                tools_used=[],
                tool_executions=[execution],
                output=None,
                error=error,
            )

        # 2. Store maintenance history in shared evidence.
        context.evidence["maintenance_history"] = (
            history_output
        )

        # 3. Build maintenance recommendations.
        maintenance_plan = self._build_maintenance_plan(
            context=context,
            history_output=history_output,
        )

        output = {
            "maintenance_history": history_output,
            "maintenance_plan": maintenance_plan,
        }

        return SpecializedAgentExecution(
            agent_name=self.name,
            status="success",
            summary=(
                "Reviewed maintenance records and prepared "
                "a proposed maintenance plan."
            ),
            tools_used=["maintenance_history"],
            tool_executions=[execution],
            output=output,
            error=None,
        )

    async def run(
        self,
        steps: list[PlanStep],
        context: AgentContext,
    ) -> SpecializedAgentExecution:

        for step in steps:
            if not self.can_handle(step.tool_name):
                raise ValueError(
                    f"{self.name} cannot execute tool "
                    f"'{step.tool_name}'."
                )

        machine_id = (
            context.machine_id
            or self._find_machine_id(steps)
        )

        if not machine_id:
            raise ValueError(
                "machine_id is required for MaintenanceAgent."
            )

        return await self.execute(
            machine_id=machine_id,
            user_message=context.user_message,
            context=context,
        )

    @staticmethod
    def _build_maintenance_plan(
        context: Any,
        history_output: dict[str, Any],
    ) -> dict[str, Any]:

        health = context.evidence.get(
            "equipment_health",
            {},
        )

        prediction = context.evidence.get(
            "predict_failure",
            {},
        )

        status = str(
            health.get("status", "")
        ).lower()

        priority = prediction.get(
            "maintenance_priority"
        )

        failure_mode = prediction.get(
            "failure_mode"
        )

        actions: list[str] = []
        spare_parts: list[str] = []

        if status == "critical":
            actions.extend([
                "Stop the machine using the approved procedure.",
                "Apply lockout/tagout.",
                "Perform an immediate mechanical inspection.",
            ])

        if failure_mode in {
            "Advanced bearing failure",
            "Bearing degradation",
        }:
            actions.extend([
                "Inspect the drive-end bearing.",
                "Inspect lubrication condition.",
                "Check coupling and shaft alignment.",
                "Replace the bearing if degradation is confirmed.",
            ])

            spare_parts.extend([
                "Drive-end bearing",
                "Approved bearing lubricant",
                "Bearing seals",
            ])

        if not actions:
            actions.append(
                "Continue routine monitoring and follow "
                "the preventive-maintenance schedule."
            )

        estimated_downtime_hours = (
            3
            if priority == "P1 - Immediate"
            else 6
            if priority == "P2 - Urgent"
            else None
        )

        return {
            "priority": priority or "P4 - Routine",
            "actions": list(dict.fromkeys(actions)),
            "required_spare_parts": list(
                dict.fromkeys(spare_parts)
            ),
            "estimated_downtime_hours": (
                estimated_downtime_hours
            ),
            "human_approval_required": (
                status == "critical"
                or priority == "P1 - Immediate"
            ),
            "required_reviewer": (
                "Authorised maintenance engineer or supervisor"
                if (
                    status == "critical"
                    or priority == "P1 - Immediate"
                )
                else None
            ),
            "restart_approval_required": (
                status == "critical"
                or priority == "P1 - Immediate"
            ),
        }

    @staticmethod
    def _find_machine_id(
        steps: list[PlanStep],
    ) -> str | None:

        for step in steps:
            machine_id = step.arguments.get("machine_id")

            if machine_id:
                return str(machine_id)

        return None

    @staticmethod
    def _ensure_evidence_store(
        context: Any,
    ) -> None:

        if not hasattr(context, "evidence"):
            context.evidence = {}
