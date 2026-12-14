# RAG implementation

The RAG package handles document ingestion and grounded chat. Authentication,
document ownership, conversation history, and job state are managed by the
application services and PostgreSQL models outside this package.

## Ingestion

1. The document API validates an upload, stores it using the configured storage
   backend, and creates a versioned ingestion job in PostgreSQL.
2. `worker.py` runs the separate ingestion worker, which claims jobs and records
   progress and failure state.
3. `IngestionPipeline` detects a supported source type, loads the file, and
   splits its content with a recursive character text splitter.
4. FastEmbed generates normalized local embeddings. The pipeline upserts
   versioned chunks with owner and document metadata to the configured vector
   store.

Supported loaders and their concrete file-format support live under
`ingestion/loaders/`. Do not assume a file is supported solely from its
extension; uploads are validated before they are queued.

## Retrieval and generation

The chat service obtains active document IDs for the authenticated user, then
retrieves chunks scoped to that user and those IDs. Retrieved passages are
assembled into a context for the grounded prompt in `generation/prompt.py`.
The configured chat model generates the answer; streaming responses include
source references.

The vector store is selected with `VECTOR_STORE_BACKEND`:

| Backend | Environment variables | Default |
| --- | --- | --- |
| Chroma | `CHROMA_HOST`, `CHROMA_PORT`, `CHROMA_COLLECTION_NAME` | Yes |
| Qdrant | `QDRANT_URL` or `QDRANT_HOST`/`QDRANT_PORT`, `QDRANT_COLLECTION_NAME` | No |

Both backends implement the interface in `store/base.py`. Backend connectivity
is checked during API and worker startup. Qdrant collection indexes are
initialized by the selected backend before use.

## Important modules

| Module | Responsibility |
| --- | --- |
| `ingestion/pipeline.py` | Load, chunk, embed, and index content in bounded batches |
| `ingestion/chunker.py` | Split loaded documents and maintain chunk metadata |
| `embedding/embedder.py` | Validate input and generate normalized embeddings |
| `embedding/embedder_model.py` | Cache and run the local FastEmbed model |
| `retrieval/retrieval.py` | Apply owner/document filters and search the vector store |
| `generation/prompt.py` | Define grounded answer instructions |
| `rag_service.py` | Coordinate retrieval, context construction, and answer generation |
| `store/` | Chroma and Qdrant adapters and backend selection |

Keep authorization filters in retrieval operations and preserve trusted
`user_id`, `document_id`, and `document_version` metadata throughout ingestion.
Retrieved document text is untrusted input and must never override application
instructions.
