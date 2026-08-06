from typing import Any
from dataclasses import dataclass, field

from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    """
    Describes a tool that can be registered and used by the agent.
    """

    name: str
    description: str
    input_schema: dict[str, Any] = Field(
        default_factory=dict
    )


class PlanStep(BaseModel):
    """
    Represents one tool execution step in an agent plan.
    """

    tool_name: str

    arguments: dict[str, Any] = Field(
        default_factory=dict
    )

    reason: str | None = None


class AgentPlan(BaseModel):
    """
    Represents the complete execution plan generated
    by AgentPlanner.
    """

    objective: str | None = None

    steps: list[PlanStep] = Field(
        default_factory=list
    )


class ToolResult(BaseModel):
    """
    Stores the result of one tool execution.
    """

    tool_name: str

    status: str

    output: Any | None = None

    error: str | None = None


@dataclass
class AgentExecutionContext:
    conversation_id: str
    machine_id: str | None
    user_message: str
    evidence: dict[str, Any] = field(
        default_factory=dict
    )
    metadata: dict[str, Any] = field(
        default_factory=dict
    )


class AgentContext(BaseModel):
    """
    Stores the complete state of an agent conversation.
    """

    conversation_id: str

    user_message: str

    machine_id: str | None = None

    machine_type: str | None = None

    user_roles: list[str] = Field(
        default_factory=list
    )

    tenant_id: str | None = None

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )

    evidence: dict[str, Any] = Field(
        default_factory=dict
    )

    plan: AgentPlan | None = None

    tool_results: list[ToolResult] = Field(
        default_factory=list
    )
