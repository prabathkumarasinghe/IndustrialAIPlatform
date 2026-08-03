import os
from functools import lru_cache

from dotenv import load_dotenv

from app.agents.memory import ConversationMemory
from app.agents.planner import AgentPlanner
from app.agents.reasoning import ReasoningService
from app.agents.supervisor_agent import SupervisorAgent
from app.agents.tool_registry import ToolRegistry
from app.clients.rag_client import EnterpriseRagClient
from app.services.azure_openai_service import AzureOpenAIService
from app.services.equipment_health_service import EquipmentHealthService
from app.services.forecast_service import ForecastService
from app.services.maintenance_service import MaintenanceService
from app.services.prediction_service import PredictionService
from app.services.sensor_service import SensorService
from app.tools.equipment_health_tool import EquipmentHealthTool
from app.tools.forecast_tool import ForecastTool
from app.tools.generate_report_tool import GenerateReportTool
from app.tools.maintenance_history_tool import MaintenanceHistoryTool
from app.tools.predict_failure_tool import PredictFailureTool
from app.tools.read_sensor_tool import ReadSensorTool
from app.tools.search_knowledge_tool import SearchKnowledgeTool


load_dotenv()


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Required environment variable '{name}' is missing."
        )

    return value.strip()


@lru_cache
def get_supervisor_agent() -> SupervisorAgent:
    sensor_service = SensorService()
    prediction_service = PredictionService()
    health_service = EquipmentHealthService()
    forecast_service = ForecastService()
    maintenance_service = MaintenanceService()

    rag_client = EnterpriseRagClient(
        base_url=get_required_env(
            "ENTERPRISE_RAG_BASE_URL"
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

    openai_service = AzureOpenAIService(
        endpoint=get_required_env(
            "AZURE_OPENAI_ENDPOINT"
        ),
        api_key=get_required_env(
            "AZURE_OPENAI_API_KEY"
        ),
        api_version=os.getenv(
            "AZURE_OPENAI_API_VERSION",
            "2024-10-21",
        ),
        deployment_name=get_required_env(
            "AZURE_OPENAI_DEPLOYMENT_NAME"
        ),
    )

    tools = [
        ReadSensorTool(
            sensor_service=sensor_service
        ),
        EquipmentHealthTool(
            health_service=health_service
        ),
        PredictFailureTool(
            prediction_service=prediction_service
        ),
        ForecastTool(
            forecast_service
        ),
        SearchKnowledgeTool(
            rag_client
        ),
        MaintenanceHistoryTool(
            maintenance_service
        ),
        GenerateReportTool(
            openai_service
        ),
    ]

    registry = ToolRegistry(
        tools
    )

    planner = AgentPlanner(
        openai_service=openai_service,
        tool_registry=registry,
    )

    return SupervisorAgent(
        planner=planner,
        tool_registry=registry,
        memory=ConversationMemory(),
        reasoning_service=ReasoningService(),
    )
