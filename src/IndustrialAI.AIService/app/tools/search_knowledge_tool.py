
from typing import Any

from app.agents.models import AgentContext, ToolDefinition
from app.clients.rag_client import EnterpriseRagClient
from app.tools.base_tool import BaseTool


class SearchKnowledgeTool(BaseTool):

    def __init__(
        self,
        rag_client: EnterpriseRagClient,
    ) -> None:

        self._rag_client = rag_client

    @property
    def definition(self) -> ToolDefinition:

        return ToolDefinition(
            name="search_knowledge",
            description=(
                "Searches the shared Enterprise Copilot knowledge base "
                "for equipment manuals, troubleshooting instructions, "
                "safety procedures, SOPs and maintenance documentation. "
                "Returns original document evidence, source information "
                "and retrieval relevance scores."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                    },
                    "machine_id": {
                        "type": "string",
                    },
                    "machine_type": {
                        "type": "string",
                    },
                    "top_k": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 20,
                    },
                    "document_types": {
                        "type": "array",
                        "items": {
                            "type": "string",
                        },
                    },
                },
                "required": ["query"],
            },
        )

    async def execute(
        self,
        arguments: dict[str, Any],
        context: AgentContext,
    ) -> dict[str, Any]:

        query = (
            arguments.get("query")
            or context.user_message
        )

        machine_id = (
            arguments.get("machine_id")
            or context.machine_id
        )

        machine_type = (
            arguments.get("machine_type")
            or getattr(context, "machine_type", None)
        )

        top_k = int(
            arguments.get("top_k", 5)
        )

        document_types = arguments.get(
            "document_types"
        )

        user_roles = getattr(
            context,
            "user_roles",
            None,
        )

        tenant_id = getattr(
            context,
            "tenant_id",
            None,
        )

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                "Knowledge search requires a valid query."
            )

        if not 1 <= top_k <= 20:
            raise ValueError(
                "top_k must be between 1 and 20."
            )

        documents = await self._rag_client.search(
            query=query,
            machine_id=machine_id,
            machine_type=machine_type,
            top_k=top_k,
            document_types=document_types,
            user_roles=user_roles,
            tenant_id=tenant_id,
        )

        return {
            "success": True,
            "query": query,
            "machine_id": machine_id,
            "machine_type": machine_type,
            "document_count": len(documents),
            "documents": documents,
            "source": "enterprise-ai-copilot-rag",
            "retrieval_method": "azure-ai-search-hybrid",
        }
