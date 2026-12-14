from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from uuid import UUID

DOCUMENT_STORAGE_ROOT = Path("uploads")


def store_document_file(
    file_data: bytes,
    *,
    user_id: UUID,
    document_id: UUID,
    document_version: int,
    original_filename: str,
) -> str:
    safe_filename = Path(original_filename).name

    if not safe_filename or safe_filename in {".", ".."}:
        raise ValueError("Invalid document filename.")

    storage_path = PurePosixPath(
        str(user_id),
        safe_filename,
    )

    destination = resolve_document_file_path(storage_path.as_posix())
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path: Path | None = None

    try:
        with NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(file_data)

        temporary_path.replace(destination)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return storage_path.as_posix()


def resolve_document_file_path(storage_path: str) -> Path:
    relative_path = PurePosixPath(storage_path)

    if (
        relative_path.is_absolute()
        or not relative_path.parts
        or ".." in relative_path.parts
        or "." in relative_path.parts
    ):
        raise ValueError("Invalid document storage path.")

    root = DOCUMENT_STORAGE_ROOT.resolve()
    resolved_path = root.joinpath(*relative_path.parts).resolve()

    if not resolved_path.is_relative_to(root):
        raise ValueError(
            "Document storage path is outside the uploads directory."
        )

    return resolved_path


def delete_document_file(storage_path: str) -> None:
    resolve_document_file_path(storage_path).unlink(missing_ok=True)


def delete_document_files(
    *,
    user_id: UUID,
    document_id: UUID,
) -> None:
    # Documents are stored directly inside the user's folder.
    # Delete only through the document's stored database path.
    raise NotImplementedError(
        "Pass the document's storage_path to delete_document_file()."
    )
