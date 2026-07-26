from typing import Any

import httpx


class EnterpriseRagClient:
    """
    HTTP client for the Enterprise Copilot RAG search API.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout_seconds: float = 30.0,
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

        if top_k < 1 or top_k > 20:
            raise ValueError("top_k must be between 1 and 20.")

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if self._api_key:
            headers["X-API-Key"] = self._api_key

        payload: dict[str, Any] = {
            "query": cleaned_query,
            "top_k": top_k,
            "project": "industrial-ai",
            "machine_id": machine_id,
            "machine_type": machine_type,
            "document_types": document_types or [
                "maintenance_manual",
                "safety_procedure",
                "sop",
                "troubleshooting_guide",
            ],
            "user_roles": user_roles or [],
            "tenant_id": tenant_id,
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
                f"Could not connect to the Enterprise RAG service at "
                f"{self._base_url}."
            ) from exc

        except httpx.HTTPStatusError as exc:
            response_body = exc.response.text

            raise RuntimeError(
                "Enterprise RAG search failed with status "
                f"{exc.response.status_code}: {response_body}"
            ) from exc

        except ValueError as exc:
            raise RuntimeError(
                "Enterprise RAG returned an invalid JSON response."
            ) from exc

        documents = result.get("documents", [])

        if not isinstance(documents, list):
            raise RuntimeError(
                "Enterprise RAG response field 'documents' must be a list."
            )

        return documents