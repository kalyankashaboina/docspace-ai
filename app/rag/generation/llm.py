from __future__ import annotations

from functools import lru_cache

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings
from app.rag.exceptions import RAGConfigurationError


def create_chat_model(
    deployment_name: str | None,
    *,
    api_key: str | None = None,
    azure_endpoint: str | None = None,
    api_version: str | None = None,
) -> AzureChatOpenAI:
    """Create an Azure OpenAI chat model."""
    resolved_endpoint = azure_endpoint or settings.azure_openai_endpoint
    resolved_api_key = api_key or settings.azure_openai_api_key
    resolved_api_version = api_version or settings.azure_openai_api_version
    if (
        not deployment_name
        or not deployment_name.strip()
        or not resolved_endpoint
        or not resolved_api_key
        or not resolved_api_version
    ):
        raise RAGConfigurationError()

    try:
        return AzureChatOpenAI(
            azure_endpoint=resolved_endpoint,
            api_key=SecretStr(resolved_api_key),
            azure_deployment=deployment_name,
            api_version=resolved_api_version,
            timeout=30.0,
            max_retries=2,
        )
    except Exception as error:
        raise RAGConfigurationError() from error


@lru_cache(maxsize=1)
def get_chat_model() -> AzureChatOpenAI:
    """Get the default chat model."""
    return create_chat_model(settings.azure_openai_deployment)


@lru_cache(maxsize=1)
def get_vision_model() -> AzureChatOpenAI:
    """Get the vision model."""
    deployment_name = settings.azure_openai_vision_deployment

    if not deployment_name:
        return get_chat_model()

    if deployment_name == settings.azure_openai_deployment:
        return get_chat_model()

    return create_chat_model(deployment_name)
