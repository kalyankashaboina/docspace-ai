from __future__ import annotations

import asyncio
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.config.database import database
from app.config.settings import settings
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.store import vector_database
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.utils.logger import get_logger
from app.workers.ingestion_worker import IngestionWorker

logger = get_logger(__name__)
worker_ready = threading.Event()


class WorkerHealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in {"/", "/health"}:
            self.send_error(404)
            return

        ready = worker_ready.is_set()
        if self.path == "/":
            payload = json.dumps(
                {
                    "message": "Worker service is running.",
                    "status": "ready" if ready else "starting",
                    "service": "worker",
                    "version": settings.app_version,
                }
            ).encode()
            status_code = 200
        else:
            payload = json.dumps(
                {
                    "status": "ready" if ready else "starting",
                    "service": "worker",
                    "version": settings.app_version,
                }
            ).encode()
            status_code = 200 if ready else 503

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: object) -> None:
        return


def start_worker_health_server() -> ThreadingHTTPServer | None:
    port_value = os.getenv("PORT")
    if not port_value:
        return None

    server = ThreadingHTTPServer(
        ("0.0.0.0", int(port_value)),
        WorkerHealthHandler,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Worker health server started on port=%s", port_value)
    return server


async def main() -> None:
    logger.info("Starting ingestion worker...")
    worker_ready.clear()
    health_server = start_worker_health_server()

    try:
        await database.connect()
        await vector_database.connect()
        pipeline = IngestionPipeline()
        logger.info("Ingestion pipeline initialized.")
        worker = IngestionWorker(
            session_factory=database.session_factory,
            ingestion_job_repository=IngestionJobRepository(),
            document_repository=DocumentRepository(),
            pipeline=pipeline,
        )

        worker_ready.set()
        await worker.run_forever()

    finally:
        worker_ready.clear()
        if health_server is not None:
            health_server.shutdown()
            health_server.server_close()
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
