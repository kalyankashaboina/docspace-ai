from pathlib import Path, PurePosixPath, PureWindowsPath
from uuid import UUID

from app.storage.base import StorageName
from app.storage.factory import get_storage


def store_document_file(
    file_data: bytes,
    *,
    user_id: UUID,
    document_id: UUID,
    document_version: int,
    original_filename: str,
) -> str:
    safe_filename = PureWindowsPath(original_filename).name

    if not safe_filename or safe_filename in {".", ".."}:
        raise ValueError("Invalid document filename.")

    storage_path = PurePosixPath(
        str(user_id),
        str(document_id),
        f"v{document_version}",
        safe_filename,
    )

    get_storage(StorageName.UPLOADS).save(storage_path.as_posix(), file_data)

    return storage_path.as_posix()


def resolve_document_file_path(storage_path: str) -> Path:
    return get_storage(StorageName.UPLOADS).get_by_id(storage_path)


def delete_document_file(storage_path: str) -> None:
    """Delete one file using its stored database path."""
    get_storage(StorageName.UPLOADS).delete_by_id(storage_path)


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
        relative_path = PurePosixPath(storage_path.replace("\\", "/"))

        # Ensure the path belongs to this user's directory.
        if (
            not relative_path.parts
            or relative_path.parts[0] != str(user_id)
            or len(relative_path.parts) < 2
        ):
            raise ValueError("Storage path does not belong to this user.")

        delete_document_file(storage_path)
