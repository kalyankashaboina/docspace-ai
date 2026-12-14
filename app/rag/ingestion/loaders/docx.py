from collections.abc import Iterator
from pathlib import Path

from docx import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph
from langchain_core.documents import Document

from app.rag.exceptions import (
    RAGError,
    RAGFileLoadError,
    RAGUnsupportedSourceError,
)
from app.rag.ingestion.loaders.base import BaseLoader


class DOCXLoader(BaseLoader):
    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        documents = list(
            self.lazy_load(
                source,
                metadata=metadata,
            ),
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

        source_metadata = metadata or {}
        try:
            docx_document = DocxDocument(str(path))
            paragraph_index = 0
            table_index = 0

            for block in docx_document.iter_inner_content():
                if isinstance(block, Paragraph):
                    content = block.text.strip()
                    current_paragraph_index = paragraph_index
                    paragraph_index += 1

                    if not content:
                        continue

                    document_metadata = {
                        **source_metadata,
                        "source_type": "docx",
                        "file_name": source_metadata.get(
                            "file_name",
                            path.name,
                        ),
                        "content_type": "paragraph",
                        "paragraph_index": current_paragraph_index,
                    }
                    yield Document(
                        page_content=content,
                        metadata=document_metadata,
                    )

                elif isinstance(block, Table):
                    current_table_index = table_index
                    table_index += 1

                    for row_index, row in enumerate(block.rows):
                        values = [cell.text.strip() for cell in row.cells]

                        if not any(values):
                            continue

                        content = " | ".join(values)
                        document_metadata = {
                            **source_metadata,
                            "source_type": "docx",
                            "file_name": source_metadata.get(
                                "file_name",
                                path.name,
                            ),
                            "content_type": "table_row",
                            "table_index": current_table_index,
                            "row_index": row_index,
                        }
                        yield Document(
                            page_content=content,
                            metadata=document_metadata,
                        )
        except RAGError:
            raise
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

        if path.suffix.lower() != ".docx":
            raise RAGUnsupportedSourceError()

        result = path

        return result
