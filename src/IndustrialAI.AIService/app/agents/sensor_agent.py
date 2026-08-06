import logging
from typing import Any

from app.agents.models import AgentContext, PlanStep
from app.models.agent_models import (
    SpecializedAgentExecution,
    ToolExecutionResponse,
)


logger = logging.getLogger(__name__)


class SensorAgent:
    name = "sensor_agent"
    tool_names = frozenset(
        {
            "read_sensor",
            "equipment_health",
        }
    )

    def __init__(
        self,
        read_sensor_tool: Any,
        equipment_health_tool: Any,
    ) -> None:
        self._read_sensor_tool = read_sensor_tool
        self._equipment_health_tool = equipment_health_tool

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
        executions: list[ToolExecutionResponse] = []
        combined_output: dict[str, Any] = {}

        self._ensure_evidence_store(context)

        try:
            sensor_output = await self._read_sensor_tool.execute(
                arguments={
                    "machine_id": machine_id,
                    "message": user_message,
                },
                context=context,
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="read_sensor",
                    status="success",
                    output=sensor_output,
                    error=None,
                )
            )

            combined_output["sensor_readings"] = sensor_output
            context.evidence["read_sensor"] = sensor_output

        except Exception as exception:
            logger.exception(
                "SensorAgent failed to read sensor data."
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="read_sensor",
                    status="failed",
                    output=None,
                    error=str(exception),
                )
            )

            return SpecializedAgentExecution(
                agent_name=self.name,
                status="failed",
                summary="Sensor readings could not be retrieved.",
                tools_used=[],
                tool_executions=executions,
                output=combined_output,
                error=str(exception),
            )

        try:
            health_output = await self._equipment_health_tool.execute(
                arguments={
                    "machine_id": machine_id,
                    "message": user_message,
                },
                context=context,
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="equipment_health",
                    status="success",
                    output=health_output,
                    error=None,
                )
            )

            combined_output["equipment_health"] = health_output
            context.evidence["equipment_health"] = health_output

        except Exception as exception:
            logger.exception(
                "SensorAgent failed to calculate equipment health."
            )

            executions.append(
                ToolExecutionResponse(
                    tool_name="equipment_health",
                    status="failed",
                    output=None,
                    error=str(exception),
                )
            )

        successful_tools = [
            execution.tool_name
            for execution in executions
            if execution.status == "success"
        ]

        agent_status = (
            "success"
            if successful_tools
            else "failed"
        )

        return SpecializedAgentExecution(
            agent_name=self.name,
            status=agent_status,
            summary=(
                "Collected current sensor data and assessed "
                "equipment condition."
            ),
            tools_used=successful_tools,
            tool_executions=executions,
            output=combined_output,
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
                    f"{self.name} cannot execute tool '{step.tool_name}'."
                )

        machine_id = (
            context.machine_id
            or self._find_machine_id(steps)
        )

        if not machine_id:
            raise ValueError(
                "machine_id is required for SensorAgent."
            )

        return await self.execute(
            machine_id=machine_id,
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
