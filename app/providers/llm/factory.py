from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings
from app.rag.exceptions import RAGConfigurationError

ProviderId = Literal[
    "openai",
    "azure-openai",
    "grok",
    "groq",
    "gemini",
    "anthropic",
]

OPENAI_COMPATIBLE_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "grok": "https://api.x.ai/v1",
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
}


def create_chat_model(
    deployment_name: str | None,
    *,
    api_key: str | None = None,
    azure_endpoint: str | None = None,
    api_version: str | None = None,
) -> AzureChatOpenAI:
    """Create the application's default Azure OpenAI model."""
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

    return AzureChatOpenAI(
        azure_endpoint=resolved_endpoint,
        api_key=SecretStr(resolved_api_key),
        azure_deployment=deployment_name,
        api_version=resolved_api_version,
        timeout=30.0,
        max_retries=2,
    )


def create_provider_chat_model(
    provider: str,
    model_name: str,
    *,
    api_key: str,
    endpoint: str,
    api_version: str,
) -> BaseChatModel:
    if not model_name.strip() or not api_key.strip():
        raise RAGConfigurationError()

    if provider == "azure-openai":
        return create_chat_model(
            model_name,
            api_key=api_key,
            azure_endpoint=endpoint,
            api_version=api_version,
        )

    if provider == "anthropic":
        return ChatAnthropic(
            model_name=model_name,
            api_key=SecretStr(api_key),
            timeout=30.0,
            max_retries=2,
            stop=None,
        )

    base_url = OPENAI_COMPATIBLE_BASE_URLS.get(provider)
    if base_url is None:
        raise RAGConfigurationError()

    return ChatOpenAI(
        model=model_name,
        api_key=SecretStr(api_key),
        base_url=base_url,
        timeout=30.0,
        max_retries=2,
    )
