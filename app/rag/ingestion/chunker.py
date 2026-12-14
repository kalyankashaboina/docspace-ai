from collections.abc import Iterable, Iterator

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.exceptions import RAGChunkingError, RAGValidationError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def chunk_documents(
    documents: Iterable[Document],
    *,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    batch_size: int = 32,
) -> Iterator[list[Document]]:
    """Split documents into chunks and yield them in batches."""

    if chunk_size <= 0:
        raise RAGValidationError()

    if chunk_overlap < 0:
        raise RAGValidationError()

    if chunk_overlap >= chunk_size:
        raise RAGValidationError()

    if batch_size <= 0:
        raise RAGValidationError()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    batch: list[Document] = []
    chunk_index = 0

    for document in documents:
        logger.debug(
            "Processing document with metadata fields: %s",
            sorted(document.metadata),
        )

        # Skip pages that contain no readable text.
        if not document.page_content.strip():
            continue

        # Split this page independently.
        try:
            chunks = splitter.split_documents([document])
        except Exception as error:
            raise RAGChunkingError() from error
        source_metadata = document.metadata.copy()

        for index, chunk in enumerate(chunks):
            is_last_chunk = index == len(chunks) - 1

            chunk.metadata = {
                **source_metadata,
                **chunk.metadata,
                "chunk_index": chunk_index,
                "is_last_chunk_on_page": is_last_chunk,
            }

            batch.append(chunk)
            chunk_index += 1

            # Yield a batch when it reaches the configured size.
            if len(batch) >= batch_size:
                yield batch
                batch = []

    # Yield any remaining chunks.
    if batch:
        yield batch


def test_chunk_documents() -> None:
    """Test chunk_documents() with sample documents."""
    documents = [
        Document(
            page_content=("This is a sample document for testing chunking. " * 50),
            metadata={"page": 1, "document_id": "test-doc"},
        ),
        Document(
            page_content=("This is a second sample document. " * 40),
            metadata={"page": 2, "document_id": "test-doc"},
        ),
    ]

    logger.info("Testing chunk_documents()")

    batches = chunk_documents(
        documents,
        chunk_size=200,
        chunk_overlap=30,
        batch_size=3,
    )

    total_chunks = 0

    for batch_number, batch in enumerate(batches, start=1):
        total_chunks += len(batch)

        logger.info(
            "Batch %d: %d chunk(s)",
            batch_number,
            len(batch),
        )

        for chunk in batch:
            logger.info(
                "Chunk metadata: %s | Content preview: %s",
                chunk.metadata,
                chunk.page_content[:80],
            )

    logger.info(
        "chunk_documents() completed. Total chunks: %d",
        total_chunks,
    )


def test_chunk_documents_lazy() -> None:
    """Verify that chunk_documents() yields batches incrementally."""
    documents = (
        Document(
            page_content=f"Sample document {index}. " * 30,
            metadata={"page": index, "document_id": "test-doc"},
        )
        for index in range(1, 6)
    )

    logger.info("Testing incremental batch generation")

    batches = chunk_documents(
        documents,
        chunk_size=100,
        chunk_overlap=20,
        batch_size=2,
    )

    first_batch = next(batches, None)

    if first_batch is None:
        logger.warning("No batches were generated.")
        return

    logger.info(
        "First batch yielded: %d chunk(s)",
        len(first_batch),
    )

    for chunk in first_batch:
        logger.info(
            "Chunk index: %s | Page: %s",
            chunk.metadata.get("chunk_index"),
            chunk.metadata.get("page"),
        )


if __name__ == "__main__":
    test_chunk_documents()
    test_chunk_documents_lazy()
