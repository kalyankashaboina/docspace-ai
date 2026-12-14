from pathlib import Path

import pytest

from app.config.constants import UPLOADS_DIR
from app.storage.base import StorageName
from app.storage.document_files import resolve_document_file_path
from app.storage.factory import get_storage
from app.storage.filesystem import FileSystemStorage


def test_document_file_paths_ignore_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    resolved_path = resolve_document_file_path("user-id/document.pdf")

    assert resolved_path == UPLOADS_DIR / "user-id" / "document.pdf"
    assert resolved_path.is_absolute()


def test_filesystem_storage_supports_crud_operations(tmp_path: Path) -> None:
    storage = FileSystemStorage(tmp_path)

    saved_path = storage.save("user-id/document.pdf", b"first version")

    assert saved_path == tmp_path / "user-id" / "document.pdf"
    assert storage.get_by_id("user-id/document.pdf").read_bytes() == b"first version"
    assert storage.get_all() == ["user-id/document.pdf"]

    storage.update_by_id("user-id/document.pdf", b"updated version")
    assert saved_path.read_bytes() == b"updated version"

    storage.delete_by_id("user-id/document.pdf")
    assert storage.get_all() == []


@pytest.mark.parametrize(
    "storage_id",
    ["../outside.txt", "..\\outside.txt", "C:\\outside.txt", "/outside.txt"],
)
def test_filesystem_storage_rejects_paths_outside_root(
    tmp_path: Path,
    storage_id: str,
) -> None:
    storage = FileSystemStorage(tmp_path)

    with pytest.raises(ValueError):
        storage.get_by_id(storage_id)


def test_storage_factory_uses_configured_area(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.config.settings import settings

    uploads = tmp_path / "uploads"
    monkeypatch.setattr(settings, "uploads_dir", uploads)

    storage = get_storage(StorageName.UPLOADS)
    saved_path = storage.save("user-id/document.pdf", b"document")

    assert saved_path == uploads / "user-id" / "document.pdf"
