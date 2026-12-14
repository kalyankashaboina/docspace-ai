from __future__ import annotations

from functools import lru_cache
import asyncio
from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=SecretStr(settings.azure_openai_api_key),
        azure_deployment=settings.azure_openai_deployment,
        api_version=settings.azure_openai_api_version,
    )





async def test_llm() -> None:
    """Test Azure OpenAI LLM connectivity and response."""
    logger.info("Testing Azure OpenAI LLM...")

    llm = get_llm()

    response = await llm.ainvoke(
        "Reply with exactly: LLM test successful"
    )

    logger.info("LLM response: %s", response.content)
    logger.info("Azure OpenAI LLM test completed successfully.")


if __name__ == "__main__":
    asyncio.run(test_llm())