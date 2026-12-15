from datetime import datetime, timezone
from uuid import uuid4

from app.models.document import Document, DocumentSourceType, DocumentStatus
from app.models.ingestion_job import IngestionJob
from app.schemas.document import DocumentListResponse


def test_document_response_exposes_latest_ingestion_status_and_stage() -> None:
    now = datetime.now(timezone.utc)
    document_id = uuid4()
    user_id = uuid4()
    document = Document(
        id=document_id,
        user_id=user_id,
        name="report.pdf",
        source_type=DocumentSourceType.FILE,
        status=DocumentStatus.ACTIVE,
        version=1,
        original_filename="report.pdf",
        mime_type="application/pdf",
        file_size=1024,
        created_at=now,
        updated_at=now,
        ingestion_jobs=[
            IngestionJob(
                id=uuid4(),
                document_id=document_id,
                document_version=1,
                status="processing",
                stage="embedding",
                created_at=now,
            )
        ],
    )

    response = DocumentListResponse.model_validate(document)

    assert response.ingestion_status == "processing"
    assert response.ingestion_stage == "embedding"
