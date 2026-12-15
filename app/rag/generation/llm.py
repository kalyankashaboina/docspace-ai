from __future__ import annotations

from functools import lru_cache

from langchain_openai import AzureChatOpenAI

from app.config.settings import settings
from app.providers.llm import create_chat_model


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
