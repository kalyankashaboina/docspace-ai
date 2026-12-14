from collections.abc import Iterator
from pathlib import Path

from langchain_core.documents import Document
from openpyxl import load_workbook

from app.rag.exceptions import (
    RAGError,
    RAGFileLoadError,
    RAGUnsupportedSourceError,
)
from app.rag.ingestion.loaders.base import BaseLoader


class XLSXLoader(BaseLoader):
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

        workbook = None
        try:
            workbook = load_workbook(
                filename=path,
                read_only=True,
                data_only=True,
            )
            for worksheet in workbook.worksheets:
                for row_number, row in enumerate(
                    worksheet.iter_rows(values_only=True),
                    start=1,
                ):
                    values = [self._normalize_cell_value(value) for value in row]

                    if not any(values):
                        continue

                    content = " | ".join(values)

                    document_metadata = {
                        **source_metadata,
                        "source_type": "xlsx",
                        "file_name": source_metadata.get(
                            "file_name",
                            path.name,
                        ),
                        "sheet_name": worksheet.title,
                        "row_number": row_number,
                    }

                    result = Document(
                        page_content=content,
                        metadata=document_metadata,
                    )

                    yield result
        except RAGError:
            raise
        except Exception as error:
            raise RAGFileLoadError() from error
        finally:
            if workbook is not None:
                workbook.close()

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise RAGFileLoadError()

        if not path.is_file():
            raise RAGFileLoadError()

        if path.suffix.lower() != ".xlsx":
            raise RAGUnsupportedSourceError()

        result = path

        return result

    @staticmethod
    def _normalize_cell_value(
        value: object,
    ) -> str:
        if value is None:
            result = ""

            return result

        if isinstance(value, bool):
            result = str(value)

            return result

        if isinstance(value, (int, float)):
            result = str(value)

            return result

        result = str(value).strip()

        return result
