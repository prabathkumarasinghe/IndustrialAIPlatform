
import logging
from functools import lru_cache
from typing import Any

from app.config import settings

from app.agents.agent_registry import AgentRegistry
from app.agents.execution_tracker import AgentExecutionTracker
from app.agents.memory import ConversationMemory
from app.agents.planner import AgentPlanner
from app.agents.supervisor_agent import SupervisorAgent

from app.agents.sensor_agent import SensorAgent
from app.agents.prediction_agent import PredictionAgent
from app.agents.knowledge_agent import KnowledgeAgent
from app.agents.maintenance_agent import MaintenanceAgent
from app.agents.reporting_agent import ReportingAgent

from app.agents.context import AgentContext

from app.agents.tool_registry import ToolRegistry, create_tool_registry

from app.services.azure_openai_service import AzureOpenAIService
from app.clients.rag_client import EnterpriseRagClient

logger = logging.getLogger(__name__)


def create_execution_context(
    conversation_id: str | None = None,
    machine_id: str | None = None,
    user_id: str | None = None,
) -> AgentContext:
    """
    Creates the shared execution context for an agent request.
    """

    return AgentContext(
        conversation_id=conversation_id,
        machine_id=machine_id,
        user_id=user_id,
        evidence={},
        metadata={},
    )


def _create_supervisor_agent() -> SupervisorAgent:
    """
    Creates and configures the multi-agent supervisor.

    A single AgentExecutionTracker instance is shared across:
        - SupervisorAgent
        - SensorAgent
        - PredictionAgent
        - KnowledgeAgent
        - MaintenanceAgent
        - ReportingAgent

    Retry configuration is loaded from application settings.
    """

    logger.info(
        "Initializing Industrial AI multi-agent supervisor..."
    )

    # --------------------------------------------------
    # 1. Create shared execution tracker
    # --------------------------------------------------

    execution_tracker = AgentExecutionTracker(
        max_attempts=settings.tool_retry_max_attempts,
        initial_retry_delay=settings.tool_retry_initial_delay,
        max_retry_delay=settings.tool_retry_max_delay,
    )

    logger.info(
        "Tool retry configuration: max_attempts=%s, "
        "initial_delay=%s, max_delay=%s",
        settings.tool_retry_max_attempts,
        settings.tool_retry_initial_delay,
        settings.tool_retry_max_delay,
    )

    # --------------------------------------------------
    # 2. Create shared services
    # --------------------------------------------------

    # Keep your existing service initialization here.
    # These constructors should match your existing project.

    rag_client = EnterpriseRagClient()

    azure_openai_service = AzureOpenAIService()

    # --------------------------------------------------
    # 3. Create tools
    # --------------------------------------------------

    tool_registry = create_tool_registry(
        rag_client=rag_client,
        azure_openai_service=azure_openai_service,
    )

    # --------------------------------------------------
    # 4. Create planner and memory
    # --------------------------------------------------

    planner = AgentPlanner(
        azure_openai_service=azure_openai_service,
    )

    memory = ConversationMemory()

    # --------------------------------------------------
    # 5. Create specialist agents
    # --------------------------------------------------

    sensor_agent = SensorAgent(
        read_sensor_tool=tool_registry.get("read_sensor"),
        equipment_health_tool=tool_registry.get("equipment_health"),
        execution_tracker=execution_tracker,
    )

    prediction_agent = PredictionAgent(
        predict_failure_tool=tool_registry.get("predict_failure"),
        forecast_tool=tool_registry.get("forecast"),
        execution_tracker=execution_tracker,
    )

    knowledge_agent = KnowledgeAgent(
        search_knowledge_tool=tool_registry.get("search_knowledge"),
        execution_tracker=execution_tracker,
    )

    maintenance_agent = MaintenanceAgent(
        maintenance_history_tool=tool_registry.get("maintenance_history"),
        execution_tracker=execution_tracker,
    )

    reporting_agent = ReportingAgent(
        generate_report_tool=tool_registry.get("generate_report"),
        execution_tracker=execution_tracker,
    )

    # --------------------------------------------------
    # 6. Register specialist agents
    # --------------------------------------------------

    agent_registry = AgentRegistry()

    agent_registry.register(sensor_agent)
    agent_registry.register(prediction_agent)
    agent_registry.register(knowledge_agent)
    agent_registry.register(maintenance_agent)
    agent_registry.register(reporting_agent)

    # --------------------------------------------------
    # 7. Validate agent registration
    # --------------------------------------------------

    expected_agents = {
        "sensor",
        "prediction",
        "knowledge",
        "maintenance",
        "reporting",
    }

    registered_agents = set(agent_registry.names())

    missing_agents = expected_agents - registered_agents

    if missing_agents:
        raise RuntimeError(
            f"Missing specialist agents: {sorted(missing_agents)}"
        )

    logger.info(
        "Registered specialist agents: %s",
        sorted(registered_agents),
    )

    # --------------------------------------------------
    # 8. Create supervisor
    # --------------------------------------------------

    supervisor = SupervisorAgent(
        planner=planner,
        memory=memory,
        agent_registry=agent_registry,
        context_factory=create_execution_context,
        execution_tracker=execution_tracker,
    )

    logger.info(
        "Industrial AI multi-agent supervisor initialized successfully."
    )

    return supervisor


# --------------------------------------------------
# Cached supervisor instance
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_supervisor_agent() -> SupervisorAgent:
    """
    Returns the cached supervisor instance.
    """

    return _create_supervisor_agent()
