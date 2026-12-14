from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

DOCUMENT_STORAGE_ROOT = Path("uploads")


def store_document_file(
    file_data: bytes,
    *,
    user_id: UUID,
    document_id: UUID,
    document_version: int,
    original_filename: str,
) -> str:
    storage_path = PurePosixPath(
        str(user_id),
        str(document_id),
        f"v{document_version}-{uuid4().hex}{Path(original_filename).suffix}",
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
    document_directory = resolve_document_file_path(
        f"{user_id}/{document_id}/placeholder",
    ).parent

    if not document_directory.exists():
        return

    for path in document_directory.iterdir():
        if path.is_file():
            path.unlink()
        else:
            raise OSError(
                f"Unexpected directory in document storage: {path}"
            )

    document_directory.rmdir()