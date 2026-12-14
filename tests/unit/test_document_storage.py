from pathlib import Path

import pytest

from app.config.constants import UPLOADS_DIR
from app.storage.document_files import resolve_document_file_path


def test_document_file_paths_ignore_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    resolved_path = resolve_document_file_path("user-id/document.pdf")

    assert resolved_path == UPLOADS_DIR / "user-id" / "document.pdf"
    assert resolved_path.is_absolute()
