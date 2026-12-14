import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import UploadFile
from starlette.datastructures import Headers

from app.models.document import DocumentStatus
from app.services.document import DocumentService
from app.storage.document_files import (
    delete_document_files,
    resolve_document_file_path,
    store_document_file,
)
from app.workers.ingestion_worker import IngestionWorker


def make_upload(filename: str, file_data: bytes) -> UploadFile:
    return UploadFile(
        file=BytesIO(file_data),
        filename=filename,
        headers=Headers({"content-type": "text/plain"}),
    )


class DocumentStorageTests(unittest.IsolatedAsyncioTestCase):
    async def test_upload_stores_bytes_on_disk_not_in_repository(self) -> None:
        user_id = uuid4()
        document = SimpleNamespace(
            id=uuid4(),
            version=1,
            storage_path=None,
        )
        repo = SimpleNamespace(
            get_by_content_hash=AsyncMock(return_value=None),
            create=AsyncMock(return_value=document),
        )
        ingestion_job_repo = SimpleNamespace(create=AsyncMock())
        db = SimpleNamespace(
            commit=AsyncMock(),
            refresh=AsyncMock(),
            rollback=AsyncMock(),
        )
        service = DocumentService(repo, ingestion_job_repo)

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                uploaded_document = await service.create_document(
                    db,
                    current_user=SimpleNamespace(id=user_id),
                    file=make_upload("guide.txt", b"document bytes"),
                )

                stored_file = resolve_document_file_path(
                    uploaded_document.storage_path,
                )
                self.assertEqual(stored_file.read_bytes(), b"document bytes")

        create_kwargs = repo.create.await_args.kwargs
        self.assertNotIn("file_data", create_kwargs)
        self.assertEqual(document.storage_path, uploaded_document.storage_path)
        ingestion_job_repo.create.assert_awaited_once()
        db.commit.assert_awaited_once()

    async def test_file_update_stores_new_version_on_disk(self) -> None:
        user_id = uuid4()
        document = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            version=1,
            status=DocumentStatus.ACTIVE,
            original_filename="guide.txt",
            name="Guide",
            content_hash="old-hash",
            storage_path="old/path/v1.txt",
        )

        async def update_file(**kwargs: object) -> SimpleNamespace:
            document.version += 1
            document.storage_path = kwargs["storage_path"]
            return document

        repo = SimpleNamespace(
            get_by_id=AsyncMock(return_value=document),
            get_by_content_hash_except=AsyncMock(return_value=None),
            update_file=AsyncMock(side_effect=update_file),
        )
        ingestion_job_repo = SimpleNamespace(create=AsyncMock())
        db = SimpleNamespace(
            commit=AsyncMock(),
            rollback=AsyncMock(),
        )
        service = DocumentService(repo, ingestion_job_repo)

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                updated_document = await service.update_document_file(
                    db,
                    current_user=SimpleNamespace(id=user_id),
                    document_id=document.id,
                    file=make_upload("guide.txt", b"updated bytes"),
                )

                self.assertTrue(updated_document.storage_path.endswith(".txt"))
                self.assertIn("/v2-", updated_document.storage_path)
                self.assertEqual(
                    resolve_document_file_path(
                        updated_document.storage_path,
                    ).read_bytes(),
                    b"updated bytes",
                )

        update_kwargs = repo.update_file.await_args.kwargs
        self.assertNotIn("file_data", update_kwargs)
        self.assertEqual(updated_document.version, 2)
        ingestion_job_repo.create.assert_awaited_once()

    async def test_worker_reads_the_shared_storage_file_for_ingestion(self) -> None:
        user_id = uuid4()
        document_id = uuid4()
        job_id = uuid4()
        pipeline = SimpleNamespace(run=AsyncMock(return_value=3))
        worker = IngestionWorker.__new__(IngestionWorker)
        worker._pipeline = pipeline
        worker._job_repository = SimpleNamespace(
            update_stage=AsyncMock(),
            update_progress=AsyncMock(),
        )
        db = SimpleNamespace(commit=AsyncMock())
        job = SimpleNamespace(id=job_id)

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                storage_path = store_document_file(
                    b"ingest from this file",
                    user_id=user_id,
                    document_id=document_id,
                    document_version=1,
                    original_filename="guide.txt",
                )
                document = SimpleNamespace(
                    id=document_id,
                    version=1,
                    user_id=user_id,
                    storage_path=storage_path,
                    original_filename="guide.txt",
                    mime_type="text/plain",
                    source_type="file",
                )

                indexed_chunks = await worker._run_pipeline(
                    db,
                    job=job,
                    document=document,
                )

                self.assertEqual(indexed_chunks, 3)
                pipeline.run.assert_awaited_once()
                self.assertEqual(
                    pipeline.run.await_args.args[0],
                    resolve_document_file_path(storage_path),
                )
                self.assertEqual(
                    pipeline.run.await_args.args[0].read_bytes(),
                    b"ingest from this file",
                )

    async def test_worker_moves_legacy_database_file_to_storage(self) -> None:
        user_id = uuid4()
        document_id = uuid4()
        repository = SimpleNamespace(
            get_legacy_file_data=AsyncMock(return_value=b"legacy file"),
        )
        worker = IngestionWorker.__new__(IngestionWorker)
        worker._document_repository = repository
        db = SimpleNamespace(commit=AsyncMock())
        document = SimpleNamespace(
            id=document_id,
            user_id=user_id,
            version=2,
            original_filename="guide.txt",
            name="Guide",
            storage_path=None,
            file_data=b"legacy file",
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                await worker._ensure_document_file(db, document)

                self.assertEqual(
                    resolve_document_file_path(document.storage_path).read_bytes(),
                    b"legacy file",
                )

        self.assertIsNone(document.file_data)
        self.assertEqual(
            document.storage_path.split("/")[0:2],
            [str(user_id), str(document_id)],
        )
        self.assertIn("/v2-", document.storage_path)
        db.commit.assert_awaited_once()

    async def test_worker_startup_migrates_existing_database_files(self) -> None:
        user_id = uuid4()
        document_id = uuid4()
        db = SimpleNamespace(
            commit=AsyncMock(),
            rollback=AsyncMock(),
        )
        legacy_document = (
            document_id,
            user_id,
            3,
            "guide.txt",
            "Guide",
            b"existing document",
        )

        class SessionFactory:
            def __call__(self) -> "SessionFactory":
                return self

            async def __aenter__(self) -> SimpleNamespace:
                return db

            async def __aexit__(self, *_args: object) -> None:
                return None

        repository = SimpleNamespace(
            get_next_legacy_document_file=AsyncMock(
                side_effect=[legacy_document, None],
            ),
            set_legacy_document_storage_path=AsyncMock(),
        )
        worker = IngestionWorker.__new__(IngestionWorker)
        worker._session_factory = SessionFactory()
        worker._document_repository = repository

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                await worker._migrate_legacy_document_files()

                storage_path = (
                    repository.set_legacy_document_storage_path.await_args.kwargs[
                        "storage_path"
                    ]
                )
                self.assertEqual(
                    resolve_document_file_path(storage_path).read_bytes(),
                    b"existing document",
                )

        db.commit.assert_awaited_once()

    async def test_document_delete_removes_all_stored_versions(self) -> None:
        user_id = uuid4()
        document_id = uuid4()

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "app.storage.document_files.DOCUMENT_STORAGE_ROOT",
                Path(temp_dir),
            ):
                for version in (1, 2):
                    store_document_file(
                        f"version {version}".encode(),
                        user_id=user_id,
                        document_id=document_id,
                        document_version=version,
                        original_filename="guide.txt",
                    )

                delete_document_files(
                    user_id=user_id,
                    document_id=document_id,
                )

                self.assertFalse(
                    (Path(temp_dir) / str(user_id) / str(document_id)).exists(),
                )


if __name__ == "__main__":
    unittest.main()
