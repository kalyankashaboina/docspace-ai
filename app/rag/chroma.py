
import asyncio
from functools import lru_cache
from typing import Any

from langchain_chroma import Chroma

from app.config.settings import settings
from app.rag.models import DocumentChunk, RetrievedChunk


class ChromaVectorStore:
    """Manage document vectors in ChromaDB."""

    def __init__(
        self,
        host: str,
        port: int,
        collection_name: str,
    ) -> None:
        """Initialize the ChromaDB vector store connection."""

        self._store = Chroma(
            collection_name=collection_name,
            embedding_function=None,
            client=None,
            persist_directory=None,
            host=host,
            port=port,
        )

    async def add_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Add new chunks or update existing chunks."""

        self._check_chunks(chunks, embeddings)

        if not chunks:
            return

        await asyncio.to_thread(
            self._store._collection.upsert,
            ids=[chunk.id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            embeddings=embeddings,
            metadatas=[
                self._clean_metadata(chunk.metadata)
                for chunk in chunks
            ],
        )

    async def search_chunks(
        self,
        embedding: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        """Search for the most similar document chunks."""

        if top_k < 1:
            raise ValueError("top_k must be greater than zero")

        if not embedding:
            raise ValueError("Embedding cannot be empty")

        search_options: dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }

        if filters:
            search_options["where"] = self._build_search_filter(filters)

        results = await asyncio.to_thread(
            self._store._collection.query,
            **search_options,
        )

        return self._convert_search_results(results)

    async def delete_document(self, document_id: str) -> None:
        """Delete all chunks belonging to a document."""

        self._check_document_id(document_id)

        await self._delete_by_filter(
            {"document_id": document_id}
        )

    async def delete_version(
        self,
        document_id: str,
        version: int,
    ) -> None:
        """Delete chunks belonging to a specific version."""

        self._check_document_id(document_id)
        self._check_version(version)

        await self._delete_by_filter(
            {
                "$and": [
                    {"document_id": document_id},
                    {"document_version": version},
                ]
            }
        )

    async def delete_old_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        """Delete chunks belonging to versions older than the current version."""

        self._check_document_id(document_id)
        self._check_version(current_version)

        await self._delete_by_filter(
            {
                "$and": [
                    {"document_id": document_id},
                    {
                        "document_version": {
                            "$lt": current_version
                        }
                    },
                ]
            }
        )

    async def _delete_by_filter(
        self,
        filters: dict[str, Any],
    ) -> None:
        """Delete chunks matching the given metadata filters."""

        await asyncio.to_thread(
            self._store._collection.delete,
            where=filters,
        )

    @staticmethod
    def _check_chunks(
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Validate chunks and embeddings before saving them."""

        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks and embeddings must match"
            )

        chunk_ids: set[str] = set()

        for chunk in chunks:
            if not chunk.id or not chunk.id.strip():
                raise ValueError("Chunk ID cannot be empty")

            if chunk.id in chunk_ids:
                raise ValueError(f"Duplicate chunk ID: {chunk.id}")

            chunk_ids.add(chunk.id)

            if not chunk.content or not chunk.content.strip():
                raise ValueError(
                    f"Chunk content cannot be empty: {chunk.id}"
                )

        for embedding in embeddings:
            if not embedding:
                raise ValueError("Embedding cannot be empty")

    @staticmethod
    def _check_document_id(document_id: str) -> None:
        """Validate the document ID."""

        if not document_id or not document_id.strip():
            raise ValueError("document_id cannot be empty")

    @staticmethod
    def _check_version(version: int) -> None:
        """Validate the document version."""

        if version < 1:
            raise ValueError("version must be greater than zero")

    @staticmethod
    def _clean_metadata(
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        """Remove metadata values that ChromaDB cannot store."""

        clean_metadata: dict[str, Any] = {}

        for key, value in metadata.items():
            if value is None:
                continue

            if isinstance(value, (str, int, float, bool)):
                clean_metadata[key] = value

        return clean_metadata

    @staticmethod
    def _build_search_filter(
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        """Build a metadata filter for searching chunks."""

        if not filters:
            return {}

        if len(filters) == 1:
            key, value = next(iter(filters.items()))
            return {key: value}

        return {
            "$and": [
                {key: value}
                for key, value in filters.items()
            ]
        }

    @staticmethod
    def _convert_search_results(
        results: dict[str, Any],
    ) -> list[RetrievedChunk]:
        """Convert ChromaDB search results into retrieved chunks."""

        ids = (results.get("ids") or [[]])[0]
        contents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]

        retrieved_chunks: list[RetrievedChunk] = []

        for rank, chunk_id in enumerate(ids, start=1):
            content = contents[rank - 1]
            metadata = metadatas[rank - 1] or {}

            distance = (
                distances[rank - 1]
                if rank - 1 < len(distances)
                else None
            )

            score = (
                1 / (1 + max(distance, 0))
                if distance is not None
                else 0.0
            )

            retrieved_chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    content=content,
                    metadata=metadata,
                    score=score,
                    rank=rank,
                    retrieval_method="vector",
                )
            )

        return retrieved_chunks


@lru_cache(maxsize=1)
def get_vector_store() -> ChromaVectorStore:
    """Return the cached ChromaDB vector store instance."""

    return ChromaVectorStore(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
        collection_name=settings.CHROMA_COLLECTION_NAME,
    )
