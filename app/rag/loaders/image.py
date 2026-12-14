
from collections.abc import Iterator
from pathlib import Path

from langchain_core.documents import Document

from app.rag.loaders.base import BaseLoader


class ImageLoader(BaseLoader):
    SUPPORTED_EXTENSIONS = {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".tif",
        ".tiff",
        ".webp",
    }

    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        path = self._validate_source(source)

        raise NotImplementedError(
            f"Image OCR is not implemented yet: {path}",
        )

        result: list[Document] = []
        return result

    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        path = self._validate_source(source)

        raise NotImplementedError(
            f"Image OCR is not implemented yet: {path}",
        )

        result = iter(())
        yield from result

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise FileNotFoundError(
                f"Image file not found: {path}",
            )

        if not path.is_file():
            raise ValueError(
                f"Image source is not a file: {path}",
            )

        if path.suffix.lower() not in ImageLoader.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported image format: {path.suffix}",
            )

        result = path

        return result
