
from collections.abc import Iterable, Iterator

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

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
        raise ValueError("chunk_size must be greater than 0.")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size."
        )

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    batch: list[Document] = []
    chunk_index = 0

    for document in documents:
        logger.debug(
            "Processing page with metadata: %s",
            document.metadata,
        )

        # Skip pages that contain no readable text.
        if not document.page_content.strip():
            continue

        # Split this page independently.
        chunks = splitter.split_documents([document])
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
