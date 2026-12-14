from abc import ABC, abstractmethod
from collections.abc import Iterator
from pathlib import Path

from langchain_core.documents import Document


class BaseLoader(ABC):
    @abstractmethod
    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        raise NotImplementedError

    @abstractmethod
    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        raise NotImplementedError
