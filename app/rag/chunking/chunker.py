from collections.abc import Iterable, Iterator

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class DocumentChunker:
    def __init__(
        self,
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
    ) -> None:
        self._validate_configuration(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def split_document(
        self,
        document: Document,
    ) -> list[Document]:
        if not document.page_content.strip():
            result: list[Document] = []

            return result

        chunks = self._splitter.split_documents(
            [document],
        )

        result = self._add_chunk_metadata(
            chunks=chunks,
            source_document=document,
        )

        return result

    def split_documents(
        self,
        documents: Iterable[Document],
    ) -> list[Document]:
        chunks: list[Document] = []

        for document in documents:
            document_chunks = self.split_document(
                document,
            )

            chunks.extend(document_chunks)

        result = chunks

        return result

    def iter_chunks(
        self,
        documents: Iterable[Document],
    ) -> Iterator[Document]:
        chunk_index = 0

        for document in documents:
            document_chunks = self.split_document(
                document,
            )

            for chunk in document_chunks:
                chunk.metadata["chunk_index"] = chunk_index

                yield chunk

                chunk_index += 1

    def iter_batches(
        self,
        documents: Iterable[Document],
        *,
        batch_size: int = 32,
    ) -> Iterator[list[Document]]:
        self._validate_batch_size(
            batch_size=batch_size,
        )

        batch: list[Document] = []

        for chunk in self.iter_chunks(documents):
            batch.append(chunk)

            if len(batch) >= batch_size:
                yield batch

                batch = []

        if batch:
            yield batch

    @staticmethod
    def _add_chunk_metadata(
        *,
        chunks: list[Document],
        source_document: Document,
    ) -> list[Document]:
        source_metadata = source_document.metadata.copy()

        for index, chunk in enumerate(chunks):
            chunk.metadata = {
                **source_metadata,
                **chunk.metadata,
                "chunk_index": index,
            }

        result = chunks

        return result

    @staticmethod
    def _validate_configuration(
        *,
        chunk_size: int,
        chunk_overlap: int,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError(
                "chunk_size must be greater than 0.",
            )

        if chunk_overlap < 0:
            raise ValueError(
                "chunk_overlap cannot be negative.",
            )

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size.",
            )

    @staticmethod
    def _validate_batch_size(
        *,
        batch_size: int,
    ) -> None:
        if batch_size <= 0:
            raise ValueError(
                "batch_size must be greater than 0.",
            )
