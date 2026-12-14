from __future__ import annotations

from functools import lru_cache

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings


@lru_cache(maxsize=1)
def get_llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=SecretStr(settings.azure_openai_api_key),
        azure_deployment=settings.azure_openai_deployment,
        api_version=settings.azure_openai_api_version,
    )