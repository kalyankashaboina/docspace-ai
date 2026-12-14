from __future__ import annotations

from collections.abc import AsyncIterator

from app.rag.azure_openai import AzureOpenAI
from app.rag.chroma import ChromaVectorStore
from app.rag.embedder import Embedder
from app.rag.models.entities import RetrievedChunk
from app.rag.models.results import RAGAnswer, RAGAnswerStream, Source


class RAGService:
    def __init__(
        self,
        *,
        embedder: Embedder,
        vector_store: ChromaVectorStore,
        llm: AzureOpenAI,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._llm = llm

    async def answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | None = None,
        top_k: int = 5,
    ) -> RAGAnswer:
        normalized_question = self._validate_request(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        retrieved_chunks = await self._retrieve(
            question=normalized_question,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
        )

        prompt = self._build_prompt(
            question=normalized_question,
            retrieved_chunks=retrieved_chunks,
        )

        answer = await self._llm.generate(
            prompt,
        )

        sources = self._build_sources(
            retrieved_chunks,
        )

        result = RAGAnswer(
            answer=answer,
            sources=sources,
            has_context=bool(sources),
        )

        return result

    async def stream_answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | None = None,
        top_k: int = 5,
    ) -> RAGAnswerStream:
        normalized_question = self._validate_request(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        retrieved_chunks = await self._retrieve(
            question=normalized_question,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
        )

        prompt = self._build_prompt(
            question=normalized_question,
            retrieved_chunks=retrieved_chunks,
        )

        sources = self._build_sources(
            retrieved_chunks,
        )

        tokens = self._stream_answer(
            prompt,
        )

        result = RAGAnswerStream(
            tokens=tokens,
            sources=sources,
            has_context=bool(sources),
        )

        return result

    async def _retrieve(
        self,
        *,
        question: str,
        user_id: str,
        document_id: str | None,
        top_k: int,
    ) -> list[RetrievedChunk]:
        query_embedding = await self._embedder.embed_query(
            question,
        )

        filters: dict[str, object] = {
            "user_id": user_id,
        }

        if document_id:
            filters["document_id"] = document_id

        retrieved_chunks = await self._vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filters=filters,
        )

        result = retrieved_chunks

        return result

    async def _stream_answer(
        self,
        prompt: str,
    ) -> AsyncIterator[str]:
        async for token in self._llm.stream(
            prompt,
        ):
            yield token

    @staticmethod
    def _build_prompt(
        *,
        question: str,
        retrieved_chunks: list[RetrievedChunk],
    ) -> str:
        if not retrieved_chunks:
            context = "No relevant context was found."
        else:
            context_parts: list[str] = []

            for index, retrieved_chunk in enumerate(
                retrieved_chunks,
                start=1,
            ):
                chunk = retrieved_chunk.chunk

                source = chunk.metadata.get(
                    "file_name",
                    "Unknown source",
                )

                context_part = (
                    f"[Source {index}: {source}]\n"
                    f"{chunk.content}"
                )

                context_parts.append(
                    context_part,
                )

            context = "\n\n".join(
                context_parts,
            )

        prompt = f"""
You are a helpful AI assistant.

Answer the user's question using the provided context.

Rules:
- Use the context as the primary source of truth.
- Do not invent information that is not supported by the context.
- If the context does not contain enough information,
  clearly say that you do not have enough information.
- Keep the answer concise and relevant.

Context:
{context}

Question:
{question}

Answer:
""".strip()

        result = prompt

        return result

    @staticmethod
    def _build_sources(
        retrieved_chunks: list[RetrievedChunk],
    ) -> list[Source]:
        sources = [
            Source(
                document_id=retrieved_chunk.chunk.metadata[
                    "document_id"
                ],
                document_version=retrieved_chunk.chunk.metadata[
                    "document_version"
                ],
                chunk_id=retrieved_chunk.chunk.id,
                file_name=retrieved_chunk.chunk.metadata[
                    "file_name"
                ],
                score=retrieved_chunk.score,
            )
            for retrieved_chunk in retrieved_chunks
        ]

        result = sources

        return result

    @staticmethod
    def _validate_request(
        *,
        question: str,
        user_id: str,
        top_k: int,
    ) -> str:
        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError(
                "question is required.",
            )

        if not user_id:
            raise ValueError(
                "user_id is required.",
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero.",
            )

        result = normalized_question

        return result
