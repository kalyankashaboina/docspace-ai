from __future__ import annotations

import asyncio
from functools import lru_cache

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_llm() -> AzureChatOpenAI:
    """Create and cache the Azure OpenAI client."""
    return _create_llm(settings.azure_openai_deployment)


@lru_cache(maxsize=1)
def get_vision_llm() -> AzureChatOpenAI:
    """Create and cache the Azure OpenAI vision client."""
    deployment = (
        settings.azure_openai_vision_deployment or settings.azure_openai_deployment
    )
    if deployment == settings.azure_openai_deployment:
        return get_llm()
    return _create_llm(deployment)


def _create_llm(deployment: str) -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=SecretStr(settings.azure_openai_api_key),
        azure_deployment=deployment,
        api_version=settings.azure_openai_api_version,
        timeout=30.0,
        max_retries=2,
    )


async def test_llm() -> None:
    """Test Azure OpenAI connectivity and response."""
    print("DEBUG: test_llm started")
    logger.info("Testing Azure OpenAI LLM...")

    try:
        llm = get_llm()

        response = await llm.ainvoke("Reply with exactly: LLM test successful")

        logger.info("LLM response: %s", response.content)
        logger.info("Azure OpenAI LLM test completed successfully.")

    except Exception:
        logger.exception("Azure OpenAI LLM test failed")
        raise


if __name__ == "__main__":
    asyncio.run(test_llm())
