
from typing import Any

import httpx


class EnterpriseRagClient:
    """
    HTTP adapter for the Enterprise Copilot retrieval API.

    Calls:
        POST /api/rag/search

    Expected response:
        {
            "query": "...",
            "document_count": 2,
            "documents": [
                {
                    "id": "...",
                    "content": "Original document content...",
                    "source": "manual.pdf",
                    "title": "Machine Maintenance Manual",
                    "score": 0.01,
                    "reranker_score": 2.8
                }
            ]
        }

    Returns original retrieved document chunks to IndustrialAI.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:

        if not base_url.strip():
            raise ValueError("RAG base_url cannot be empty.")

        self._base_url = base_url.rstrip("/")
        self._api_key = api_key

        self._timeout = httpx.Timeout(
            timeout_seconds,
            connect=10.0,
        )

    async def search(
        self,
        query: str,
        machine_id: str | None = None,
        machine_type: str | None = None,
        top_k: int = 5,
        document_types: list[str] | None = None,
        user_roles: list[str] | None = None,
        tenant_id: str | None = None,
    ) -> list[dict[str, Any]]:

        cleaned_query = query.strip()

        if not cleaned_query:
            raise ValueError("RAG search query cannot be empty.")

        if not 1 <= top_k <= 20:
            raise ValueError("top_k must be between 1 and 20.")

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if self._api_key:
            headers["X-API-Key"] = self._api_key

        # The current Enterprise Copilot retrieval endpoint
        # supports query and top_k only.
        payload = {
            "query": cleaned_query,
            "top_k": top_k,
        }

        try:

            async with httpx.AsyncClient(
                timeout=self._timeout,
            ) as client:

                response = await client.post(
                    f"{self._base_url}/api/rag/search",
                    json=payload,
                    headers=headers,
                )

                response.raise_for_status()

                result = response.json()

        except httpx.TimeoutException as exc:

            raise RuntimeError(
                "The Enterprise RAG service timed out."
            ) from exc

        except httpx.ConnectError as exc:

            raise RuntimeError(
                f"Could not connect to the Enterprise RAG "
                f"service at {self._base_url}."
            ) from exc

        except httpx.HTTPStatusError as exc:

            raise RuntimeError(
                "Enterprise RAG search failed with status "
                f"{exc.response.status_code}: "
                f"{exc.response.text}"
            ) from exc

        except ValueError as exc:

            raise RuntimeError(
                "Enterprise RAG returned invalid JSON."
            ) from exc

        if not isinstance(result, dict):
            raise RuntimeError(
                "Enterprise RAG returned an invalid response structure."
            )

        raw_documents = result.get("documents")

        if not isinstance(raw_documents, list):
            raise RuntimeError(
                "Enterprise RAG response is missing a valid 'documents' list."
            )

        documents: list[dict[str, Any]] = []

        for document in raw_documents:

            if not isinstance(document, dict):
                continue

            content = document.get("content")
            source = document.get("source")
            title = document.get("title")

            if not isinstance(content, str) or not content.strip():
                continue

            if not isinstance(source, str) or not source.strip():
                source = "Unknown source"

            if not isinstance(title, str) or not title.strip():
                title = source

            # Preserve original document content and retrieval metadata.
            documents.append({
                "id": document.get("id"),
                "content": content,
                "source": source,
                "title": title,
                "score": document.get("score"),
                "reranker_score": document.get("reranker_score"),
                "metadata": {
                    "machine_id": machine_id,
                    "machine_type": machine_type,
                    "document_type": (
                        document_types
                        if document_types
                        else None
                    ),
                    "tenant_id": tenant_id,
                    "user_roles": user_roles,
                    "retrieval_method": "azure-ai-search-hybrid",
                },
            })

        return documents
