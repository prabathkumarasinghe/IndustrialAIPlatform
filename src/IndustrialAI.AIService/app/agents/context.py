from typing import Any

from pydantic import BaseModel, Field

from app.agents.contracts import (
    AgentExecutionRecord,
    AgentResult,
)


class InvestigationContext(BaseModel):
    conversation_id: str
    machine_id: str
    machine_name: str | None = None
    user_query: str

    # Results returned by specialist agents
    agent_results: dict[str, AgentResult] = Field(
        default_factory=dict
    )

    # Shared investigation information
    shared_data: dict[str, Any] = Field(
        default_factory=dict
    )

    # Execution tracking
    execution_trace: list[AgentExecutionRecord] = Field(
        default_factory=list
    )

    # Safety and approval information
    safety_override_required: bool = False
    human_approval_required: bool = False
    approval_reason: str | None = None

    # Overall investigation status
    investigation_status: str = "started"
    errors: list[str] = Field(default_factory=list)

    def add_agent_result(self, result: AgentResult) -> None:
        self.agent_results[result.agent_name] = result

    def add_execution_record(
        self,
        record: AgentExecutionRecord
    ) -> None:
        self.execution_trace.append(record)

    def add_error(self, error: str) -> None:
        self.errors.append(error)