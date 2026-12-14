"""Domain exceptions raised by the RAG pipeline."""


class RAGError(Exception):
    """Base exception for retrieval-augmented generation failures."""

    detail = "RAG operation failed."

    def __init__(self) -> None:
        super().__init__(self.detail)


class RAGConfigurationError(RAGError):
    """Raised when RAG service configuration is invalid."""

    detail = "RAG configuration is invalid."


class RAGValidationError(RAGError):
    """Raised when RAG input or data fails validation."""

    detail = "RAG input or data validation failed."


class RAGConnectionError(RAGError):
    """Raised when a RAG dependency cannot be reached."""

    detail = "Could not connect to a RAG dependency."


class RAGEmbeddingError(RAGError):
    """Raised when text embedding generation fails."""

    detail = "Could not generate embeddings."


class RAGRetrievalError(RAGError):
    """Raised when retrieving relevant document chunks fails."""

    detail = "Could not retrieve valid document chunks."


class RAGGenerationError(RAGError):
    """Raised when answer generation fails."""

    detail = "Could not generate a valid answer."


class RAGIngestionError(RAGError):
    """Raised when preparing or storing document chunks fails."""

    detail = "Could not ingest the source document."


class RAGLoaderError(RAGIngestionError):
    """Raised when loading a source fails."""

    detail = "Could not load the source."


class RAGFileLoadError(RAGLoaderError):
    """Raised when a local file cannot be read or parsed."""

    detail = "Could not load the local file."


class RAGURLLoadError(RAGLoaderError):
    """Raised when a remote URL cannot be loaded."""

    detail = "Could not load content from the URL."


class RAGUnsupportedSourceError(RAGLoaderError):
    """Raised when no loader supports a source type."""

    detail = "The source type is not supported."


class RAGChunkingError(RAGIngestionError):
    """Raised when document content cannot be split into chunks."""

    detail = "Could not split the source document into chunks."


class RAGStorageError(RAGIngestionError):
    """Raised when document chunks cannot be stored."""

    detail = "Could not store or search document chunks."
