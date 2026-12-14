from __future__ import annotations

from collections.abc import AsyncIterator

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import settings
from app.rag.llm.base import LLMProvider


class AzureOpenAILLMProvider(LLMProvider):
    def __init__(
        self,
        *,
        settings,
    ) -> None:
        api_key = SecretStr(
            settings.azure_openai_api_key,
        )

        client = AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=api_key,
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
        )

        self._client = client

    async def generate(
        self,
        prompt: str,
    ) -> str:
        if not prompt.strip():
            raise ValueError(
                "prompt is required.",
            )

        response = await self._client.ainvoke(
            prompt,
        )

        content = response.content

        if not isinstance(content, str):
            raise TypeError(
                "Azure OpenAI response content must be a string.",
            )

        return content

    async def stream(
        self,
        prompt: str,
    ) -> AsyncIterator[str]:
        if not prompt.strip():
            raise ValueError(
                "prompt is required.",
            )

        async for response_chunk in self._client.astream(
            prompt,
        ):
            content = response_chunk.content

            if not isinstance(content, str):
                raise TypeError(
                    "Azure OpenAI response content must be a string.",
                )

            if content:
                yield content


if __name__ == "__main__":
    import asyncio

    async def main() -> None:
        llm_provider = AzureOpenAILLMProvider(
            settings=settings,
        )

        response = await llm_provider.generate(
            "Say hello in one sentence.",
        )

        print("Azure OpenAI response:")
        print(response)

    asyncio.run(main())