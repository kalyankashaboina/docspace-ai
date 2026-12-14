from app.rag.loaders.base import BaseLoader
from app.rag.loaders.docx import DOCXLoader
from app.rag.loaders.image import ImageLoader
from app.rag.loaders.pdf import PDFLoader
from app.rag.loaders.text import TextFileLoader
from app.rag.loaders.url import URLLoader
from app.rag.loaders.xlsx import XLSXLoader
from app.rag.models.enums import SourceType


class LoaderRegistry:
    def __init__(self) -> None:
        loaders = {
            SourceType.PDF: PDFLoader(),
            SourceType.DOCX: DOCXLoader(),
            SourceType.XLSX: XLSXLoader(),
            SourceType.TEXT: TextFileLoader(),
            SourceType.URL: URLLoader(),
            SourceType.IMAGE: ImageLoader(),
        }

        self._loaders = loaders

    def get(
        self,
        source_type: SourceType,
    ) -> BaseLoader:
        loader = self._loaders.get(source_type)

        if loader is None:
            raise ValueError(
                f"No loader registered for source type: {source_type}",
            )

        result = loader

        return result
