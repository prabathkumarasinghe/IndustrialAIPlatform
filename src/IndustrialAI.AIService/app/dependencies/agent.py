
import os

from dotenv import load_dotenv

from app.agents.agent_registry import AgentRegistry
from app.agents.execution_tracker import AgentExecutionTracker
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


# Cached Supervisor instance
supervisor_agent: SupervisorAgent | None = None


# --------------------------------------------------
# 1. Environment configuration
# --------------------------------------------------

def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Required environment variable '{name}' is missing."
        )

    return value.strip()


# --------------------------------------------------
# 2. Investigation context factory
# --------------------------------------------------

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


# --------------------------------------------------
# 3. Create Supervisor and dependencies
# --------------------------------------------------

def _create_supervisor_agent() -> SupervisorAgent:

    # --------------------------------------------------
    # Step 1: Create shared execution tracker
    # --------------------------------------------------

    execution_tracker = AgentExecutionTracker()

    # --------------------------------------------------
    # Step 2: Create shared services
    # --------------------------------------------------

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

    # --------------------------------------------------
    # Step 3: Create tools
    # --------------------------------------------------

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

    # --------------------------------------------------
    # Step 4: Register tools
    # --------------------------------------------------

    tool_registry = ToolRegistry(
        tools=[
            read_sensor_tool,
            equipment_health_tool,
            predict_failure_tool,
            forecast_tool,
            search_knowledge_tool,
            maintenance_history_tool,
            generate_report_tool,
        ]
    )

    expected_tools = {
        "read_sensor",
        "equipment_health",
        "predict_failure",
        "forecast",
        "search_knowledge",
        "maintenance_history",
        "generate_report",
    }

    registered_tools = set(tool_registry.names())

    if registered_tools != expected_tools:
        raise RuntimeError(
            "Tool registration failed. "
            f"Expected: {sorted(expected_tools)}, "
            f"Registered: {sorted(registered_tools)}"
        )

    # --------------------------------------------------
    # Step 5: Create planner and memory
    # --------------------------------------------------

    planner = AgentPlanner(
        openai_service=openai_service,
        tool_registry=tool_registry,
    )

    memory = ConversationMemory()

    # --------------------------------------------------
    # Step 6: Create specialist agents
    # --------------------------------------------------

    sensor_agent = SensorAgent(
        read_sensor_tool=read_sensor_tool,
        equipment_health_tool=equipment_health_tool,
        execution_tracker=execution_tracker,
    )

    prediction_agent = PredictionAgent(
        predict_failure_tool=predict_failure_tool,
        forecast_tool=forecast_tool,
        execution_tracker=execution_tracker,
    )

    knowledge_agent = KnowledgeAgent(
        search_knowledge_tool=search_knowledge_tool,
        execution_tracker=execution_tracker,
    )

    maintenance_agent = MaintenanceAgent(
        maintenance_history_tool=maintenance_history_tool,
        execution_tracker=execution_tracker,
    )

    reporting_agent = ReportingAgent(
        generate_report_tool=generate_report_tool,
        execution_tracker=execution_tracker,
    )

    # --------------------------------------------------
    # Step 7: Register specialist agents
    # --------------------------------------------------

    agent_registry = AgentRegistry(
        agents=[
            sensor_agent,
            prediction_agent,
            knowledge_agent,
            maintenance_agent,
            reporting_agent,
        ]
    )

    # --------------------------------------------------
    # Step 8: Validate agent registration
    # --------------------------------------------------

    expected_agents = {
        "sensor_agent",
        "prediction_agent",
        "knowledge_agent",
        "maintenance_agent",
        "reporting_agent",
    }

    registered_agents = set(agent_registry.names())

    if registered_agents != expected_agents:
        raise RuntimeError(
            "Agent registration failed. "
            f"Expected: {sorted(expected_agents)}, "
            f"Registered: {sorted(registered_agents)}"
        )

    # --------------------------------------------------
    # Step 9: Create Supervisor
    # --------------------------------------------------

    supervisor = SupervisorAgent(
        planner=planner,
        memory=memory,
        agent_registry=agent_registry,
        context_factory=create_execution_context,
        execution_tracker=execution_tracker,
    )

    return supervisor


# --------------------------------------------------
# 4. FastAPI dependency
# --------------------------------------------------

def get_supervisor_agent() -> SupervisorAgent:

    global supervisor_agent

    if supervisor_agent is None:
        supervisor_agent = _create_supervisor_agent()

    return supervisor_agent
