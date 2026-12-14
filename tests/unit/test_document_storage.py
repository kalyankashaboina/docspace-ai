from pathlib import Path
from uuid import uuid4

import pytest

from app.config.constants import UPLOADS_DIR
from app.storage.base import StorageName
from app.storage.cloudinary import CloudinaryStorage
from app.storage.document_files import (
    resolve_document_file_path,
    store_document_file,
)
from app.storage.factory import get_storage
from app.storage.filesystem import FileSystemStorage


def configure_filesystem_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config.settings import settings

    monkeypatch.setattr(settings, "cloudinary_cloud_name", "")
    monkeypatch.setattr(settings, "cloudinary_api_key", "")
    monkeypatch.setattr(settings, "cloudinary_api_secret", None)


def test_document_file_paths_ignore_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configure_filesystem_storage(monkeypatch)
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

    configure_filesystem_storage(monkeypatch)
    uploads = tmp_path / "uploads"
    monkeypatch.setattr(settings, "uploads_dir", uploads)

    storage = get_storage(StorageName.UPLOADS)
    saved_path = storage.save("user-id/document.pdf", b"document")

    assert saved_path == uploads / "user-id" / "document.pdf"


def test_document_upload_storage_is_versioned_and_sanitizes_windows_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.config.settings import settings

    configure_filesystem_storage(monkeypatch)
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)
    user_id = uuid4()
    document_id = uuid4()

    storage_path = store_document_file(
        b"document",
        user_id=user_id,
        document_id=document_id,
        document_version=2,
        original_filename=r"..\private\report.pdf",
    )

    assert storage_path == f"{user_id}/{document_id}/v2/report.pdf"
    assert resolve_document_file_path(storage_path).read_bytes() == b"document"


@pytest.mark.parametrize("storage_id", ["../outside.pdf", r"..\outside.pdf"])
def test_cloudinary_storage_rejects_traversal_keys(
    tmp_path: Path,
    storage_id: str,
) -> None:
    storage = CloudinaryStorage(
        cloud_name="test",
        api_key="test",
        api_secret="test",
        public_id_prefix="uploads",
        cache_root=tmp_path,
    )

    with pytest.raises(ValueError):
        storage.get_by_id(storage_id)


def test_cloudinary_storage_enforces_upload_size_before_network(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.storage.cloudinary as cloudinary_storage

    monkeypatch.setattr(cloudinary_storage, "MAX_STORED_FILE_BYTES", 1)
    storage = CloudinaryStorage(
        cloud_name="test",
        api_key="test",
        api_secret="test",
        public_id_prefix="uploads",
        cache_root=tmp_path,
    )

    with pytest.raises(ValueError, match="too large"):
        storage.save("user/document/v1/file.pdf", b"xx")
