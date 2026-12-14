from collections.abc import Iterator
from pathlib import Path

from langchain_community.document_loaders import (
    TextLoader as LangChainTextLoader,
)
from langchain_core.documents import Document

from app.rag.loaders.base import BaseLoader


class TextFileLoader(BaseLoader):
    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        path = self._validate_source(source)

        loader = LangChainTextLoader(
            str(path),
            encoding="utf-8",
            autodetect_encoding=True,
        )

        documents = loader.load()

        source_metadata = metadata or {}

        for document in documents:
            self._add_document_metadata(
                document,
                source_metadata,
            )

        result = documents

        return result

    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        path = self._validate_source(source)

        loader = LangChainTextLoader(
            str(path),
            encoding="utf-8",
            autodetect_encoding=True,
        )

        source_metadata = metadata or {}

        for document in loader.lazy_load():
            self._add_document_metadata(
                document,
                source_metadata,
            )

            result = document

            yield result

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise FileNotFoundError(
                f"Text file not found: {path}",
            )

        if not path.is_file():
            raise ValueError(
                f"Text source is not a file: {path}",
            )

        result = path

        return result

    @staticmethod
    def _add_document_metadata(
        document: Document,
        metadata: dict[str, object],
    ) -> None:
        existing_metadata = document.metadata.copy()

        merged_metadata = {
            **existing_metadata,
            **metadata,
            "source_type": "text",
        }

        source = existing_metadata.get("source")

        if source and "file_name" not in merged_metadata:
            merged_metadata["file_name"] = Path(
                str(source),
            ).name

        document.metadata = merged_metadata
