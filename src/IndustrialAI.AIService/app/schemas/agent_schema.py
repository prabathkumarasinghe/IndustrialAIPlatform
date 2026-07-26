from typing import Any

from pydantic import BaseModel, Field


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    machine_id: str | None = None


class ToolExecutionDto(BaseModel):
    tool_name: str
    status: str
    output: dict[str, Any] | None = None
    error: str | None = None


class AgentChatResponse(BaseModel):
    conversation_id: str
    answer: str
    machine_id: str | None = None
    tools_used: list[str]
    executions: list[ToolExecutionDto]