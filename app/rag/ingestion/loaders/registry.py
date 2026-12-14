from collections.abc import Callable

from app.rag.exceptions import RAGUnsupportedSourceError
from app.rag.ingestion.loaders.base import BaseLoader
from app.rag.ingestion.loaders.docx import DOCXLoader
from app.rag.ingestion.loaders.image import ImageLoader
from app.rag.ingestion.loaders.pdf import PDFLoader
from app.rag.ingestion.loaders.text import TextFileLoader
from app.rag.ingestion.loaders.url import URLLoader
from app.rag.ingestion.loaders.xlsx import XLSXLoader
from app.rag.models.enums import SourceType


def get_loader(source_type: SourceType) -> BaseLoader:
    loaders: dict[SourceType, Callable[[], BaseLoader]] = {
        SourceType.PDF: PDFLoader,
        SourceType.DOCX: DOCXLoader,
        SourceType.XLSX: XLSXLoader,
        SourceType.TEXT: TextFileLoader,
        SourceType.URL: URLLoader,
        SourceType.IMAGE: ImageLoader,
    }
    loader_class = loaders.get(source_type)
    if loader_class is None:
        raise RAGUnsupportedSourceError()
    return loader_class()
