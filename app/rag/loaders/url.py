
from collections.abc import Iterator
from urllib.parse import urlsplit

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
        normalized_source = self._validate_source(source)

        loader = WebBaseLoader(
            web_paths=(normalized_source,),
        )

        documents = loader.load()
        source_metadata = metadata or {}

        for document in documents:
            self._add_document_metadata(
                document,
                source_metadata,
                normalized_source,
            )

        result = documents

        return result

    def lazy_load(
        self,
        source: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        normalized_source = self._validate_source(source)

        loader = WebBaseLoader(
            web_paths=(normalized_source,),
        )

        source_metadata = metadata or {}

        for document in loader.lazy_load():
            self._add_document_metadata(
                document,
                source_metadata,
                normalized_source,
            )

            result = document

            yield result

    @staticmethod
    def _validate_source(source: str) -> str:
        normalized_source = source.strip()
        parsed_url = urlsplit(normalized_source)

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.hostname
        ):
            raise ValueError(
                f"Invalid URL: {source}",
            )

        return normalized_source

    @staticmethod
    def _add_document_metadata(
        document: Document,
        metadata: dict[str, object],
        normalized_source: str,
    ) -> None:
        existing_metadata = document.metadata.copy()

        merged_metadata = {
            **existing_metadata,
            **metadata,
            "source_type": "url",
        }

        if not merged_metadata.get("url"):
            merged_metadata["url"] = (
                existing_metadata.get("source")
                or normalized_source
            )

        document.metadata = merged_metadata
