from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentRequest(BaseModel):
    conversation_id: str
    machine_id: str
    machine_name: str | None = None
    user_query: str

    context: dict[str, Any] = Field(default_factory=dict)


class AgentEvidence(BaseModel):
    source: str
    description: str
    value: Any = None
    confidence: float | None = None
    validated: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    agent_name: str
    status: AgentStatus

    summary: str = ""
    data: dict[str, Any] = Field(default_factory=dict)

    evidence: list[AgentEvidence] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    tools_used: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

    started_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    completed_at: datetime | None = None
    execution_time_ms: float | None = None


class AgentExecutionRecord(BaseModel):
    agent_name: str
    status: AgentStatus
    started_at: datetime
    completed_at: datetime | None = None
    execution_time_ms: float | None = None
    error: str | None = None