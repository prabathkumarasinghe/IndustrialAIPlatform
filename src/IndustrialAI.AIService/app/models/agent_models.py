
from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    parts = value.split("_")
    return parts[0] + "".join(
        part.capitalize()
        for part in parts[1:]
    )


class CamelCaseModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class AgentChatRequest(CamelCaseModel):
    message: str
    conversation_id: str | None = None
    machine_id: str | None = None


class ToolExecutionResponse(CamelCaseModel):
    execution_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    tool_name: str
    status: str

    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: float | None = None

    # Retry tracking
    attempt_count: int = 1
    max_attempts: int = 1
    retryable: bool = False

    output: Any | None = None
    error: str | None = None


class SpecializedAgentExecution(CamelCaseModel):
    execution_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    agent_name: str
    status: str

    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: float | None = None

    summary: str | None = None

    tools_used: list[str] = Field(
        default_factory=list
    )

    tool_executions: list[ToolExecutionResponse] = Field(
        default_factory=list
    )

    output: Any | None = None
    error: str | None = None


class AgentChatResponse(CamelCaseModel):
    execution_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    conversation_id: str
    answer: str

    machine_id: str | None = None

    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: float | None = None

    agents_used: list[str] = Field(
        default_factory=list
    )

    tools_used: list[str] = Field(
        default_factory=list
    )

    agent_executions: list[SpecializedAgentExecution] = Field(
        default_factory=list
    )

    executions: list[ToolExecutionResponse] = Field(
        default_factory=list
    )
