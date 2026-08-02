import os

from dotenv import load_dotenv

from app.clients.rag_client import EnterpriseRagClient
from app.tools.base_tool import BaseTool
from app.tools.equipment_health_tool import EquipmentHealthTool
from app.tools.forecast_tool import ForecastTool
from app.tools.generate_report_tool import GenerateReportTool
from app.tools.maintenance_history_tool import MaintenanceHistoryTool
from app.tools.predict_failure_tool import PredictFailureTool
from app.tools.read_sensor_tool import ReadSensorTool
from app.tools.search_knowledge_tool import SearchKnowledgeTool


# Load environment variables from the Industrial AI .env file.
load_dotenv()


class ToolRegistry:
    def __init__(
        self,
        tools: list[BaseTool] | None = None,
    ) -> None:
        self._tools: dict[str, BaseTool] = {}

        for tool in tools or []:
            self.register(tool)

    def register(
        self,
        tool: BaseTool,
    ) -> None:
        """
        Register a tool using its unique name.
        """

        tool_name = tool.name.strip()

        if not tool_name:
            raise ValueError(
                "A tool must have a non-empty name."
            )

        if tool_name in self._tools:
            raise ValueError(
                f"Tool '{tool_name}' is already registered."
            )

        self._tools[tool_name] = tool

    def get(
        self,
        tool_name: str,
    ) -> BaseTool:
        """
        Retrieve a registered tool by its exact name.
        """

        normalised_name = tool_name.strip()

        tool = self._tools.get(
            normalised_name
        )

        if tool is None:
            available_tools = ", ".join(
                sorted(self._tools.keys())
            )

            raise KeyError(
                f"Tool '{normalised_name}' is not registered. "
                f"Available tools: {available_tools}"
            )

        return tool

    def contains(
        self,
        tool_name: str,
    ) -> bool:
        """
        Check whether a tool is registered.
        """

        return tool_name.strip() in self._tools

    def list_tools(
        self,
    ) -> list[dict[str, str]]:
        """
        Return registered tools in a planner-friendly format.
        """

        return [
            {
                "name": tool_name,
                "description": tool.description,
            }
            for tool_name, tool in self._tools.items()
        ]

    def names(
        self,
    ) -> list[str]:
        """
        Return all registered tool names.
        """

        return list(
            self._tools.keys()
        )


def create_tool_registry() -> ToolRegistry:
    """
    Create and configure the Industrial AI tool registry.
    """

    rag_client = EnterpriseRagClient(
        base_url=os.getenv(
            "ENTERPRISE_RAG_BASE_URL",
            "http://127.0.0.1:8000",
        ),
        api_key=os.getenv(
            "ENTERPRISE_RAG_API_KEY"
        ),
        timeout_seconds=float(
            os.getenv(
                "ENTERPRISE_RAG_TIMEOUT_SECONDS",
                "30",
            )
        ),
    )

    registry = ToolRegistry(
        tools=[
            ReadSensorTool(),
            EquipmentHealthTool(),
            PredictFailureTool(),
            ForecastTool(),
            SearchKnowledgeTool(
                rag_client=rag_client,
            ),
            MaintenanceHistoryTool(),
            GenerateReportTool(),
        ]
    )

    return registry