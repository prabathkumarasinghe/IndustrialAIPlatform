from typing import Any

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
    tool_name: str
    status: str
    output: Any | None = None
    error: str | None = None


class SpecializedAgentExecution(CamelCaseModel):
    agent_name: str
    status: str
    summary: str | None = None
    tools_used: list[str] = Field(default_factory=list)
    tool_executions: list[ToolExecutionResponse] = Field(
        default_factory=list
    )
    output: Any | None = None
    error: str | None = None


class AgentChatResponse(CamelCaseModel):
    conversation_id: str
    answer: str
    machine_id: str | None = None
    agents_used: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    agent_executions: list[SpecializedAgentExecution] = Field(
        default_factory=list
    )
    executions: list[ToolExecutionResponse] = Field(
        default_factory=list
    )
