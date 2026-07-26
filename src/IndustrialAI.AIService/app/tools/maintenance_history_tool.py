import inspect
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.services.maintenance_service import MaintenanceService
from app.tools.base_tool import BaseTool


class MaintenanceHistoryTool(BaseTool):
    def __init__(
        self,
        maintenance_service: MaintenanceService,
    ) -> None:
        self._maintenance_service = maintenance_service

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="maintenance_history",
            description=(
                "Retrieves previous repairs, faults, replaced parts, downtime "
                "and maintenance dates for a machine."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "machine_id": {"type": "string"},
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 50,
                    },
                },
                "required": ["machine_id"],
            },
        )

    async def execute(
        self,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> dict[str, Any]:
        machine_id = arguments.get("machine_id") or context.machine_id
        limit = int(arguments.get("limit", 10))

        if not machine_id:
            raise ValueError("machine_id is required")

        try:
            history = self._maintenance_service.get_history(
                machine_id=machine_id,
                limit=limit,
            )
        except TypeError:
            history = self._maintenance_service.get_history(
                machine_id
            )[:limit]

        if inspect.isawaitable(history):
            history = await history

        return {
            "machine_id": machine_id,
            "maintenance_records": history,
        }
