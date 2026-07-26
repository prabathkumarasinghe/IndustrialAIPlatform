import os
from functools import lru_cache

from dotenv import load_dotenv

from app.clients.rag_client import EnterpriseRagClient


load_dotenv()


@lru_cache
def get_rag_client() -> EnterpriseRagClient:
    base_url = os.getenv(
        "ENTERPRISE_RAG_BASE_URL",
        "http://127.0.0.1:8000",
    )

    api_key = os.getenv("ENTERPRISE_RAG_API_KEY")

    timeout_seconds = float(
        os.getenv(
            "ENTERPRISE_RAG_TIMEOUT_SECONDS",
            "30",
        )
    )

    return EnterpriseRagClient(
        base_url=base_url,
        api_key=api_key,
        timeout_seconds=timeout_seconds,
    )