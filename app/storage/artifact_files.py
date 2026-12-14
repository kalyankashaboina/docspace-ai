from pathlib import Path, PurePosixPath
from uuid import UUID

from app.config.constants import ARTIFACTS_DIR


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
    destination = resolve_artifact_file_path(storage_key)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(file_data)

    return storage_key, safe_filename


def resolve_artifact_file_path(storage_key: str) -> Path:
    relative_path = PurePosixPath(storage_key)

    if (
        relative_path.is_absolute()
        or not relative_path.parts
        or ".." in relative_path.parts
        or "." in relative_path.parts
    ):
        raise ValueError("Invalid artifact storage key.")

    root = ARTIFACTS_DIR.resolve()
    resolved_path = root.joinpath(*relative_path.parts).resolve()

    if not resolved_path.is_relative_to(root):
        raise ValueError("Artifact storage key is outside the artifacts directory.")

    return resolved_path


def delete_artifact_file(storage_key: str) -> None:
    resolve_artifact_file_path(storage_key).unlink(missing_ok=True)
