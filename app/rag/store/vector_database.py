import logging

from app.config.settings import settings
from app.rag.exceptions import RAGError
from app.rag.store.factory import (
    check_vector_store_connection,
    initialize_vector_store,
)

logger = logging.getLogger(__name__)


async def connect() -> None:
    """Verify connectivity and initialize the configured vector store."""

    backend = settings.vector_store_backend.value
    logger.info("Vector database connection check starting: backend=%s", backend)
    try:
        await check_vector_store_connection()
        await initialize_vector_store()
    except RAGError as error:
        logger.error(
            "Vector database connection check failed: backend=%s error_type=%s",
            backend,
            type(error).__name__,
        )
        raise ConnectionError(
            "Unable to establish vector database connection."
        ) from error

    logger.info("Vector database connection check passed: backend=%s", backend)


async def health_check() -> None:
    """Check the selected vector store without reinitializing its schema."""

    try:
        await check_vector_store_connection()
    except RAGError as error:
        raise ConnectionError("Vector database health check failed.") from error
