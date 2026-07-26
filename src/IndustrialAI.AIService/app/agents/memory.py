import asyncio

from app.agents.models import AgentContext


class ConversationMemory:
    """
    In-memory storage for agent conversation contexts.

    Each conversation is stored using its conversation_id.
    This implementation is suitable for local development.
    """

    def __init__(self) -> None:
        self._conversations: dict[str, AgentContext] = {}
        self._lock = asyncio.Lock()

    async def get(
        self,
        conversation_id: str,
    ) -> AgentContext | None:
        """
        Return the previously stored context for a conversation.
        """

        async with self._lock:
            return self._conversations.get(
                conversation_id
            )

    async def save(
        self,
        context: AgentContext,
    ) -> None:
        """
        Save or update a conversation context.
        """

        async with self._lock:
            self._conversations[
                context.conversation_id
            ] = context

    async def delete(
        self,
        conversation_id: str,
    ) -> bool:
        """
        Delete one conversation from memory.
        """

        async with self._lock:
            if conversation_id not in self._conversations:
                return False

            del self._conversations[
                conversation_id
            ]

            return True

    async def clear(self) -> None:
        """
        Remove all stored conversations.
        """

        async with self._lock:
            self._conversations.clear()

    async def count(self) -> int:
        """
        Return the number of conversations currently stored.
        """

        async with self._lock:
            return len(
                self._conversations
            )