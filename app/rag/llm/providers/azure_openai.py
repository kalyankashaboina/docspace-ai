from __future__ import annotations

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from app.config.settings import Settings
from app.rag.llm.base import LLMProvider


class AzureOpenAILLMProvider(LLMProvider):
    def __init__(
        self,
        *,
        settings: Settings,
    ) -> None:
        api_key = SecretStr(
            settings.azure_openai_api_key,
        )

        client = AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=api_key,
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
            temperature=0.0,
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

        result = content

        return result
