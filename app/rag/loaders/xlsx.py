from collections.abc import Iterator
from pathlib import Path

from langchain_core.documents import Document
from openpyxl import load_workbook

from app.rag.loaders.base import BaseLoader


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

        workbook = load_workbook(
            filename=path,
            read_only=True,
            data_only=True,
        )

        try:
            for worksheet in workbook.worksheets:
                for row_number, row in enumerate(
                    worksheet.iter_rows(
                        values_only=True,
                    ),
                    start=1,
                ):
                    values = [self._normalize_cell_value(value) for value in row]

                    values = [value for value in values if value != ""]

                    if not values:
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
        finally:
            workbook.close()

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise FileNotFoundError(
                f"XLSX file not found: {path}",
            )

        if not path.is_file():
            raise ValueError(
                f"XLSX source is not a file: {path}",
            )

        if path.suffix.lower() != ".xlsx":
            raise ValueError(
                f"Expected XLSX file, got: {path.suffix}",
            )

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
