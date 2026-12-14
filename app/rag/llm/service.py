from __future__ import annotations

from app.rag.llm.base import LLMProvider


class LLMService:
    def __init__(
        self,
        *,
        provider: LLMProvider,
    ) -> None:
        self._provider = provider

    async def generate(
        self,
        prompt: str,
    ) -> str:
        if not prompt.strip():
            raise ValueError(
                "prompt is required.",
            )

        response = await self._provider.generate(
            prompt,
        )

        result = response

        return result
