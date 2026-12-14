from pathlib import Path, PurePosixPath
from uuid import UUID

from app.storage.base import StorageName
from app.storage.factory import get_storage


def store_artifact_file(
    file_data: bytes,
    *,
    user_id: UUID,
    artifact_id: UUID,
    filename: str,
) -> tuple[str, str]:
    safe_filename = PurePosixPath(filename.replace("\\", "/")).name

    if not safe_filename or safe_filename in {".", ".."}:
        raise ValueError("Invalid artifact filename.")

    storage_key = PurePosixPath(
        str(user_id),
        str(artifact_id),
        safe_filename,
    ).as_posix()
    get_storage(StorageName.ARTIFACTS).save(storage_key, file_data)

    return storage_key, safe_filename


def resolve_artifact_file_path(storage_key: str) -> Path:
    return get_storage(StorageName.ARTIFACTS).get_by_id(storage_key)


def delete_artifact_file(storage_key: str) -> None:
    get_storage(StorageName.ARTIFACTS).delete_by_id(storage_key)
