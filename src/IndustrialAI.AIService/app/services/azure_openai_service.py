import asyncio
from typing import Any

from openai import AzureOpenAI

from app.config import settings


class AzureOpenAIService:

    def __init__(
        self,
        endpoint: str | None = None,
        api_key: str | None = None,
        api_version: str | None = None,
        deployment_name: str | None = None,
        embedding_deployment_name: str | None = None,
    ) -> None:
        self.endpoint = endpoint or settings.azure_openai_endpoint
        self.api_key = api_key or settings.azure_openai_api_key
        self.api_version = api_version or settings.azure_openai_api_version
        self.deployment_name = (
            deployment_name
            or settings.azure_openai_deployment
        )
        self.embedding_deployment_name = (
            embedding_deployment_name
            or settings.azure_embedding_deployment
        )
        self._client: AzureOpenAI | None = None

    @property
    def client(self) -> AzureOpenAI:
        if self._client is None:
            if not self.api_key or not self.endpoint:
                raise RuntimeError(
                    "Azure OpenAI endpoint and API key are required."
                )

            self._client = AzureOpenAI(
                api_key=self.api_key,
                api_version=self.api_version,
                azure_endpoint=self.endpoint,
            )

        return self._client

    def get_chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 500,
    ) -> str:
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response.choices[0].message.content

    async def generate(
        self,
        prompt: str | None = None,
        system_prompt: str | None = None,
        user_prompt: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 1000,
    ) -> str:
        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": user_prompt or prompt or "",
            }
        )

        return await asyncio.to_thread(
            self.get_chat_completion,
            messages,
            temperature,
            max_tokens,
        )

    def generate_embedding(self, text: str) -> list[float]:
        response = self.client.embeddings.create(
            model=self.embedding_deployment_name,
            input=text,
        )

        return response.data[0].embedding
