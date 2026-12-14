
from pathlib import Path, PurePosixPath
from uuid import UUID

from app.config.constants import UPLOADS_DIR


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
    destination.write_bytes(file_data)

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

    root = UPLOADS_DIR.resolve()
    resolved_path = root.joinpath(*relative_path.parts).resolve()

    if not resolved_path.is_relative_to(root):
        raise ValueError(
            "Document storage path is outside the uploads directory."
        )

    return resolved_path


def delete_document_file(storage_path: str) -> None:
    """Delete one file using its stored database path."""
    resolve_document_file_path(storage_path).unlink(missing_ok=True)


def delete_document_files(
    *,
    user_id: UUID,
    document_id: UUID,
    storage_paths: list[str],
) -> None:
    """Delete all files associated with a document.

    Retrieve storage_paths from the database for this user and document
    before calling this function.
    """
    for storage_path in storage_paths:
        relative_path = PurePosixPath(storage_path)

        # Ensure the path belongs to this user's directory.
        if (
            not relative_path.parts
            or relative_path.parts[0] != str(user_id)
            or len(relative_path.parts) < 2
        ):
            raise ValueError("Storage path does not belong to this user.")

        delete_document_file(storage_path)

