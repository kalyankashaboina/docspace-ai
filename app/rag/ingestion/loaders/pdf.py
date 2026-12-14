from collections.abc import Iterator
from pathlib import Path

import pymupdf
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document

from app.rag.exceptions import (
    RAGError,
    RAGFileLoadError,
    RAGUnsupportedSourceError,
)
from app.rag.ingestion.loaders.base import BaseLoader
from app.storage.base import StorageName
from app.storage.factory import get_storage
from app.utils.logger import get_logger

logger = get_logger(__name__)


class PDFLoader(BaseLoader):
    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        path = self._validate_source(source)

        try:
            loader = PyMuPDFLoader(str(path))
            documents = loader.load()
        except RAGError:
            raise
        except Exception as error:
            raise RAGFileLoadError() from error

        source_metadata = metadata or {}

        for document in documents:
            self._add_document_metadata(
                document,
                source_metadata,
            )

        return documents

    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        path = self._validate_source(source)

        source_metadata = metadata or {}
        try:
            loader = PyMuPDFLoader(str(path))
            for document in loader.lazy_load():
                self._add_document_metadata(
                    document,
                    source_metadata,
                )
                yield document
        except RAGError:
            raise
        except Exception as error:
            raise RAGFileLoadError() from error

    def get_total_pages(
        self,
        source: str | Path,
    ) -> int:
        """Return the total number of pages without extracting page text."""
        path = self._validate_source(source)

        try:
            with pymupdf.open(path) as pdf:
                return pdf.page_count
        except Exception as error:
            raise RAGFileLoadError() from error

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise RAGFileLoadError()

        if not path.is_file():
            raise RAGFileLoadError()

        if path.suffix.lower() != ".pdf":
            raise RAGUnsupportedSourceError()

        return path

    @staticmethod
    def _add_document_metadata(
        document: Document,
        metadata: dict[str, object],
    ) -> None:
        existing_metadata = document.metadata.copy()

        merged_metadata = {
            **existing_metadata,
            **metadata,
            "source_type": "pdf",
        }

        source = existing_metadata.get("source")

        if source and "file_name" not in merged_metadata:
            merged_metadata["file_name"] = Path(
                str(source),
            ).name

        page_number = existing_metadata.get("page")

        if (
            isinstance(page_number, int)
            and not isinstance(page_number, bool)
            and "page_number" not in merged_metadata
        ):
            merged_metadata["page_number"] = page_number + 1

        document.metadata = merged_metadata


def test_load() -> None:
    """Test PDFLoader.load() independently."""
    pdf_path = get_storage(StorageName.UPLOADS).get_by_id("sample.pdf")

    logger.info(
        "Testing PDFLoader.load(): %s",
        pdf_path.resolve(),
    )

    loader = PDFLoader()

    documents = loader.load(
        pdf_path,
        metadata={"test_run": True},
    )

    logger.info(
        "load() loaded %d document(s).",
        len(documents),
    )

    if documents:
        logger.info(
            "First document metadata: %s",
            documents[0].metadata,
        )
        logger.info(
            "Content preview: %s",
            documents[0].page_content[:200],
        )


def test_lazy_load() -> None:
    """Test PDFLoader.lazy_load() independently."""
    pdf_path = get_storage(StorageName.UPLOADS).get_by_id("sample.pdf")

    logger.info(
        "Testing PDFLoader.lazy_load(): %s",
        pdf_path.resolve(),
    )

    loader = PDFLoader()

    documents = loader.lazy_load(
        pdf_path,
        metadata={"test_run": True},
    )

    first_document = next(documents, None)

    if first_document is None:
        logger.info("lazy_load() yielded no documents.")
        return

    logger.info("lazy_load() successfully yielded a document.")
    logger.info(
        "First document metadata: %s",
        first_document.metadata,
    )
    logger.info(
        "Content preview: %s",
        first_document.page_content[:200],
    )


def test_get_total_pages() -> None:
    """Test PDFLoader.get_total_pages() independently."""
    pdf_path = get_storage(StorageName.UPLOADS).get_by_id("sample.pdf")

    logger.info(
        "Testing PDFLoader.get_total_pages(): %s",
        pdf_path.resolve(),
    )

    loader = PDFLoader()
    total_pages = loader.get_total_pages(pdf_path)

    logger.info("Total PDF pages: %d", total_pages)


if __name__ == "__main__":
    test_get_total_pages()
    test_load()
    test_lazy_load()
