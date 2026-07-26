from abc import ABC, abstractmethod
from typing import Any

from app.agents.models import ToolDefinition


class BaseTool(ABC):
    @property
    @abstractmethod
    def definition(self) -> ToolDefinition:
        raise NotImplementedError

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def description(self) -> str:
        return self.definition.description

    @abstractmethod
    async def execute(
        self,
        arguments: dict[str, Any],
        context: Any,
    ) -> dict[str, Any]:
        raise NotImplementedError
