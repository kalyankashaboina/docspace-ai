from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        prompt: str,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    def stream(
        self,
        prompt: str,
    ) -> AsyncIterator[str]:
        raise NotImplementedError
