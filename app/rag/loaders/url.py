from collections.abc import Iterator

from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document

from app.rag.loaders.base import BaseLoader


class URLLoader(BaseLoader):
    def load(
        self,
        source: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        self._validate_source(source)

        loader = WebBaseLoader(
            web_paths=(source,),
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
        source: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        self._validate_source(source)

        loader = WebBaseLoader(
            web_paths=(source,),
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
        source: str,
    ) -> None:
        normalized_source = source.strip().lower()

        if not normalized_source.startswith(
            ("http://", "https://"),
        ):
            raise ValueError(
                f"Invalid URL: {source}",
            )

    @staticmethod
    def _add_document_metadata(
        document: Document,
        metadata: dict[str, object],
    ) -> None:
        existing_metadata = document.metadata.copy()

        merged_metadata = {
            **existing_metadata,
            **metadata,
            "source_type": "url",
        }

        if "url" not in merged_metadata:
            source = existing_metadata.get("source")

            if source:
                merged_metadata["url"] = source

        document.metadata = merged_metadata
