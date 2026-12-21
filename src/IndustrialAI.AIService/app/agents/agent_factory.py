from typing import Any

from app.agents.agent_registry import AgentRegistry

from app.agents.sensor_agent import SensorAgent
from app.agents.prediction_agent import PredictionAgent
from app.agents.knowledge_agent import KnowledgeAgent
from app.agents.maintenance_agent import MaintenanceAgent
from app.agents.reporting_agent import ReportingAgent


def create_agent_registry(
    tool_registry: Any,
) -> AgentRegistry:
    """
    Create and register all specialist agents.

    Each specialist receives its required tools
    from the central tool registry.
    """

    # 1. Sensor Agent
    sensor_agent = SensorAgent(
        read_sensor_tool=tool_registry.get("read_sensor"),
        equipment_health_tool=tool_registry.get("equipment_health"),
    )

    # 2. Prediction Agent
    prediction_agent = PredictionAgent(
        predict_failure_tool=tool_registry.get("predict_failure"),
        forecast_tool=tool_registry.get("forecast"),
    )

    # 3. Knowledge Agent
    knowledge_agent = KnowledgeAgent(
        search_knowledge_tool=tool_registry.get("search_knowledge"),
    )

    # 4. Maintenance Agent
    maintenance_agent = MaintenanceAgent(
        maintenance_history_tool=tool_registry.get("maintenance_history"),
    )

    # 5. Reporting Agent
    reporting_agent = ReportingAgent(
        generate_report_tool=tool_registry.get("generate_report"),
    )

    return AgentRegistry(
        agents=[
            sensor_agent,
            prediction_agent,
            knowledge_agent,
            maintenance_agent,
            reporting_agent,
        ]
    )