
from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Industrial AI Service"
    environment: str = "development"

    # -----------------------------------------------------
    # Azure OpenAI Configuration
    # -----------------------------------------------------

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = Field(
        default="",
        validation_alias=AliasChoices(
            "AZURE_OPENAI_API_KEY",
            "AZURE_OPENAI_KEY",
        ),
    )
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_deployment: str = Field(
        default="gpt-4o",
        validation_alias=AliasChoices(
            "AZURE_OPENAI_DEPLOYMENT",
            "AZURE_OPENAI_DEPLOYMENT_NAME",
        ),
    )
    azure_embedding_deployment: str = Field(
        default="text-embedding-3-small",
        validation_alias=AliasChoices(
            "AZURE_EMBEDDING_DEPLOYMENT",
            "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
        ),
    )

    # -----------------------------------------------------
    # Azure AI Search Configuration
    # -----------------------------------------------------

    azure_search_endpoint: str = ""
    azure_search_api_key: str = Field(
        default="",
        validation_alias=AliasChoices(
            "AZURE_SEARCH_API_KEY",
            "AZURE_SEARCH_KEY",
        ),
    )
    azure_search_index: str = "industrial-documents"

    # -----------------------------------------------------
    # Azure Blob Storage Configuration
    # -----------------------------------------------------

    azure_storage_connection_string: str = Field(
        default="",
        validation_alias=AliasChoices(
            "AZURE_STORAGE_CONNECTION_STRING",
            "AZURE_STORAGE_CONNECTION",
        ),
    )
    azure_storage_container: str = "documents"

    # -----------------------------------------------------
    # Stage 18.8: Tool Retry Configuration
    # -----------------------------------------------------

    tool_retry_max_attempts: int = Field(
        default=3,
        ge=1,
        validation_alias="TOOL_RETRY_MAX_ATTEMPTS",
    )

    tool_retry_initial_delay: float = Field(
        default=1.0,
        ge=0,
        validation_alias="TOOL_RETRY_INITIAL_DELAY",
    )

    tool_retry_max_delay: float = Field(
        default=5.0,
        ge=0,
        validation_alias="TOOL_RETRY_MAX_DELAY",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


# ---------------------------------------------------------
# Configuration verification
# ---------------------------------------------------------

print("Azure endpoint:", settings.azure_openai_endpoint)
print("Azure API version:", settings.azure_openai_api_version)
print("Azure deployment:", settings.azure_openai_deployment)
print("Azure key configured:", bool(settings.azure_openai_api_key))

print(
    "Tool retry max attempts:",
    settings.tool_retry_max_attempts,
)

print(
    "Tool retry initial delay:",
    settings.tool_retry_initial_delay,
)

print(
    "Tool retry maximum delay:",
    settings.tool_retry_max_delay,
)
