from __future__ import annotations

import asyncio

from app.config.database import database
from app.rag.ingestion_pipeline import IngestionPipeline
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.workers.ingestion_worker import IngestionWorker


async def main() -> None:
    await database.connect()

    try:
        pipeline = IngestionPipeline()

        worker = IngestionWorker(
            session_factory=database.session_factory,
            ingestion_job_repository=IngestionJobRepository(),
            document_repository=DocumentRepository(),
            pipeline=pipeline,
        )

        await worker.run_forever()

    finally:
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())