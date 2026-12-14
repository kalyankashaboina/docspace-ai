from collections.abc import Iterator
from pathlib import Path

from docx import Document as DocxDocument
from langchain_community.document_loaders import Docx2txtLoader
from langchain_core.documents import Document

from app.rag.loaders.base import BaseLoader


class DOCXLoader(BaseLoader):
    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        path = self._validate_source(source)

        loader = Docx2txtLoader(
            str(path),
        )

        documents = loader.load()

        source_metadata = metadata or {}

        for document in documents:
            document.metadata = {
                **document.metadata,
                **source_metadata,
                "source_type": "docx",
                "file_name": source_metadata.get(
                    "file_name",
                    path.name,
                ),
            }

        result = documents

        return result

    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        path = self._validate_source(source)

        source_metadata = metadata or {}

        document = DocxDocument(
            str(path),
        )

        for paragraph_index, paragraph in enumerate(
            document.paragraphs,
        ):
            content = paragraph.text.strip()

            if not content:
                continue

            document_metadata = {
                **source_metadata,
                "source_type": "docx",
                "file_name": source_metadata.get(
                    "file_name",
                    path.name,
                ),
                "paragraph_index": paragraph_index,
            }

            result = Document(
                page_content=content,
                metadata=document_metadata,
            )

            yield result

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise FileNotFoundError(
                f"DOCX file not found: {path}",
            )

        if not path.is_file():
            raise ValueError(
                f"DOCX source is not a file: {path}",
            )

        if path.suffix.lower() != ".docx":
            raise ValueError(
                f"Expected DOCX file, got: {path.suffix}",
            )

        result = path

        return result
