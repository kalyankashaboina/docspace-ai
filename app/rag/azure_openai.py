from __future__ import annotations

from collections.abc import AsyncIterator

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import Settings


class AzureOpenAI:
    def __init__(
        self,
        *,
        settings: Settings,
    ) -> None:
        self._client = AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=SecretStr(
                settings.azure_openai_api_key,
            ),
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
        )

    async def generate(
        self,
        prompt: str,
    ) -> str:
        normalized_prompt = prompt.strip()

        if not normalized_prompt:
            raise ValueError(
                "prompt is required.",
            )

        response = await self._client.ainvoke(
            normalized_prompt,
        )

        content = response.content

        if not isinstance(content, str):
            raise TypeError(
                "Azure OpenAI response content must be a string.",
            )

        result = content

        return result

    async def stream(
        self,
        prompt: str,
    ) -> AsyncIterator[str]:
        normalized_prompt = prompt.strip()

        if not normalized_prompt:
            raise ValueError(
                "prompt is required.",
            )

        async for response_chunk in self._client.astream(
            normalized_prompt,
        ):
            content = response_chunk.content

            if not isinstance(content, str):
                raise TypeError(
                    "Azure OpenAI response content must be a string.",
                )

            if content:
                result = content

                yield result