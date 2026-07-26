import os

from dotenv import load_dotenv

from app.clients.rag_client import EnterpriseRagClient
from app.tools.base_tool import BaseTool
from app.tools.equipment_health_tool import EquipmentHealthTool
from app.tools.generate_report_tool import GenerateReportTool
from app.tools.maintenance_history_tool import MaintenanceHistoryTool
from app.tools.predict_failure_tool import PredictFailureTool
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

    def register(self, tool: BaseTool) -> None:
        """
        Register a tool using its unique name.
        """
        if tool.name in self._tools:
            raise ValueError(
                f"Tool '{tool.name}' is already registered."
            )

        self._tools[tool.name] = tool

    def get(self, tool_name: str) -> BaseTool:
        """
        Retrieve a registered tool by name.
        """
        tool = self._tools.get(tool_name)

        if tool is None:
            available_tools = ", ".join(self._tools.keys())

            raise ValueError(
                f"Tool '{tool_name}' is not registered. "
                f"Available tools: {available_tools}"
            )

        return tool

    def list_tools(self) -> list[dict[str, str]]:
        """
        Return the registered tools in a planner-friendly format.
        """
        return [
            {
                "name": tool.name,
                "description": tool.description,
            }
            for tool in self._tools.values()
        ]


def create_tool_registry() -> ToolRegistry:
    """
    Create the tool registry and register all Industrial AI tools.
    """

    registry = ToolRegistry()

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

    registry.register(
        EquipmentHealthTool()
    )

    registry.register(
        PredictFailureTool()
    )

    registry.register(
        MaintenanceHistoryTool()
    )

    registry.register(
        SearchKnowledgeTool(
            rag_client=rag_client,
        )
    )

    registry.register(
        GenerateReportTool()
    )

    return registry
