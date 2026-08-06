import os

from dotenv import load_dotenv

from app.agents.memory import ConversationMemory
from app.agents.models import AgentContext
from app.agents.planner import AgentPlanner
from app.agents.knowledge_agent import KnowledgeAgent
from app.agents.maintenance_agent import MaintenanceAgent
from app.agents.prediction_agent import PredictionAgent
from app.agents.reporting_agent import ReportingAgent
from app.agents.sensor_agent import SensorAgent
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

supervisor_agent: SupervisorAgent | None = None


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Required environment variable '{name}' is missing."
        )

    return value.strip()


def create_execution_context(
    conversation_id: str,
    machine_id: str | None,
    user_message: str,
) -> AgentContext:
    return AgentContext(
        conversation_id=conversation_id,
        machine_id=machine_id,
        user_message=user_message,
        evidence={},
        metadata={},
    )


def _create_supervisor_agent() -> SupervisorAgent:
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

    read_sensor_tool = ReadSensorTool(
        sensor_service=sensor_service
    )
    equipment_health_tool = EquipmentHealthTool(
        health_service=health_service
    )
    predict_failure_tool = PredictFailureTool(
        prediction_service=prediction_service
    )
    forecast_tool = ForecastTool(
        forecast_service
    )
    search_knowledge_tool = SearchKnowledgeTool(
        rag_client
    )
    maintenance_history_tool = MaintenanceHistoryTool(
        maintenance_service
    )
    generate_report_tool = GenerateReportTool(
        openai_service
    )

    registry = ToolRegistry(
        [
            read_sensor_tool,
            equipment_health_tool,
            predict_failure_tool,
            forecast_tool,
            search_knowledge_tool,
            maintenance_history_tool,
            generate_report_tool,
        ]
    )

    if forecast_tool is None:
        raise RuntimeError(
            "ForecastTool was not created."
        )

    if registry.get("forecast") is not forecast_tool:
        raise RuntimeError(
            "ForecastTool is not registered as 'forecast'."
        )

    planner = AgentPlanner(
        openai_service=openai_service,
        tool_registry=registry,
    )

    memory = ConversationMemory()

    sensor_agent = SensorAgent(
        read_sensor_tool=read_sensor_tool,
        equipment_health_tool=equipment_health_tool,
    )

    prediction_agent = PredictionAgent(
        predict_failure_tool=predict_failure_tool,
        forecast_tool=forecast_tool,
    )

    knowledge_agent = KnowledgeAgent(
        search_knowledge_tool=search_knowledge_tool,
    )

    maintenance_agent = MaintenanceAgent(
        maintenance_history_tool=maintenance_history_tool,
    )

    reporting_agent = ReportingAgent(
        generate_report_tool=generate_report_tool,
    )

    return SupervisorAgent(
        planner=planner,
        memory=memory,
        sensor_agent=sensor_agent,
        prediction_agent=prediction_agent,
        knowledge_agent=knowledge_agent,
        maintenance_agent=maintenance_agent,
        reporting_agent=reporting_agent,
        context_factory=create_execution_context,
    )


def get_supervisor_agent() -> SupervisorAgent:
    global supervisor_agent

    if supervisor_agent is None:
        supervisor_agent = _create_supervisor_agent()

    return supervisor_agent
