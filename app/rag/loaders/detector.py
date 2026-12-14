from pathlib import Path

from app.rag.models.enums import SourceType

TEXT_EXTENSIONS = frozenset(
    {
        ".txt",
        ".md",
        ".csv",
        ".log",
    },
)

IMAGE_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".webp",
        ".tiff",
        ".tif",
    },
)


def detect_source_type(
    *,
    filename: str | None = None,
    mime_type: str | None = None,
    source: str | None = None,
) -> SourceType:
    normalized_mime = (mime_type or "").strip().lower()
    normalized_source = (source or "").strip().lower()

    if normalized_source.startswith(
        ("http://", "https://"),
    ):
        result = SourceType.URL

        return result

    if normalized_mime == "application/pdf":
        result = SourceType.PDF

        return result

    if normalized_mime == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        result = SourceType.DOCX

        return result

    if normalized_mime == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ):
        result = SourceType.XLSX

        return result

    if normalized_mime.startswith("image/"):
        result = SourceType.IMAGE

        return result

    if normalized_mime.startswith("text/"):
        result = SourceType.TEXT

        return result

    normalized_filename = (filename or "").strip().lower()

    suffix = Path(normalized_filename).suffix

    if suffix == ".pdf":
        result = SourceType.PDF

        return result

    if suffix == ".docx":
        result = SourceType.DOCX

        return result

    if suffix == ".xlsx":
        result = SourceType.XLSX

        return result

    if suffix in IMAGE_EXTENSIONS:
        result = SourceType.IMAGE

        return result

    if suffix in TEXT_EXTENSIONS:
        result = SourceType.TEXT

        return result

    raise ValueError(
        f"Unsupported source type: {filename or mime_type or source}",
    )
