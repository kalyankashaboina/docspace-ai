from collections.abc import Iterator
from urllib.parse import urlsplit

from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document

from app.rag.loaders.base import BaseLoader

from app.utils.logger import get_logger
logger=get_logger(__name__)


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

        if parsed_url.scheme not in ("http", "https") or not parsed_url.hostname:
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
                existing_metadata.get("source") or normalized_source
            )

        document.metadata = merged_metadata



def test_lazy_load() -> None:
    """Test URLLoader.lazy_load() independently."""
    source = "https://example.com"

    logger.info("Testing URLLoader.lazy_load() with URL: %s", source)

    loader = URLLoader()
    documents = loader.lazy_load(
        source,
        metadata={"test_run": True},
    )

    first_document = next(documents, None)

    if first_document is None:
        logger.info("lazy_load() completed without yielding documents.")
        return

    logger.info("lazy_load() successfully yielded a document.")
    logger.info("First document metadata: %s", first_document.metadata)
    logger.info(
        "Content preview: %s",
        first_document.page_content[:200],
    )


if __name__ == "__main__":
    # test_load()
    test_lazy_load()
