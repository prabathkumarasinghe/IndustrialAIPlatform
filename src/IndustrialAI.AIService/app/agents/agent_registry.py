from typing import Any


class AgentRegistry:
    """Registers specialist agents and maps tools to their agents."""

    def __init__(
        self,
        agents: list[Any] | None = None,
    ) -> None:
        self._agents: dict[str, Any] = {}
        self._tool_to_agent: dict[str, str] = {}

        for agent in agents or []:
            self.register(agent)

    def register(self, agent: Any) -> None:
        agent_name = getattr(agent, "name", None)

        if not isinstance(agent_name, str) or not agent_name.strip():
            raise ValueError("Agent must have a non-empty name.")

        agent_name = agent_name.strip()

        if agent_name in self._agents:
            raise ValueError(
                f"Agent '{agent_name}' is already registered."
            )

        if not callable(getattr(agent, "run", None)):
            raise ValueError(
                f"Agent '{agent_name}' must implement run()."
            )

        tool_names = getattr(agent, "tool_names", frozenset())

        for tool_name in tool_names:
            existing_agent = self._tool_to_agent.get(tool_name)

            if existing_agent is not None:
                raise ValueError(
                    f"Tool '{tool_name}' is already assigned "
                    f"to agent '{existing_agent}'."
                )

        self._agents[agent_name] = agent

        for tool_name in tool_names:
            self._tool_to_agent[tool_name] = agent_name

    def get(self, agent_name: str) -> Any:
        agent = self._agents.get(agent_name.strip())

        if agent is None:
            available = ", ".join(self.names())
            raise KeyError(
                f"Agent '{agent_name}' is not registered. "
                f"Available agents: {available}"
            )

        return agent

    def get_for_tool(self, tool_name: str) -> Any:
        agent_name = self._tool_to_agent.get(tool_name.strip())

        if agent_name is None:
            raise KeyError(
                f"No registered agent handles tool '{tool_name}'."
            )

        return self.get(agent_name)

    def contains(self, agent_name: str) -> bool:
        return agent_name.strip() in self._agents

    def contains_tool(self, tool_name: str) -> bool:
        return tool_name.strip() in self._tool_to_agent

    def names(self) -> list[str]:
        return list(self._agents.keys())

    def list_agents(self) -> list[dict[str, Any]]:
        return [
            {
                "name": agent.name,
                "description": getattr(agent, "description", ""),
                "tools": sorted(agent.tool_names),
            }
            for agent in self._agents.values()
        ]