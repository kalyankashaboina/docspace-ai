# RAG subsystem

This guide documents the repository's retrieval-augmented generation
implementation: how uploaded files are ingested, how their chunks are stored
and retrieved, how chat answers are generated, and what is currently not
implemented.

For full application setup, environment configuration, and Compose commands,
start with the [root README](../../README.md).

## Overview

```text
Document upload
    │
    ├─ store file and create ingestion job in PostgreSQL
    ▼
Background ingestion worker
    ├─ load/extract document text
    ├─ split text into overlapping chunks
    ├─ embed chunks with Sentence Transformers
    └─ upsert vectors and metadata into ChromaDB

Chat question
    ├─ embed the question with the same embedding provider
    ├─ search ChromaDB filtered to the authenticated user
    ├─ build a context prompt from the retrieved chunks
    └─ generate an answer with Azure OpenAI
```

PostgreSQL stores file bytes, document metadata, and ingestion-job state.
ChromaDB stores chunk text, metadata, and vectors. Documents are not indexed
synchronously in the upload request; the API stores each upload and a worker
processes the queued job in the backend process.

## Runtime components

| Component | Implementation | Responsibility |
| --- | --- | --- |
| Loader selection | `loaders/detector.py`, `loaders/registry.py` | Detect the source type and choose its loader |
| File loaders | `loaders/` | Extract text and preserve source metadata |
| Chunking | `chunking/chunker.py` | Split documents into overlapping chunks and assign indexes |
| Embedding service | `embeddings/` | Validate text and call the selected embedding provider |
| Ingestion pipeline | `ingestion/pipeline.py` | Load, chunk, embed, and index batches |
| Job service and worker | `ingestion/service.py`, `../workers/ingestion_worker.py` | Process jobs, update stages/progress, record completion/failure |
| Vector store | `vectorstore/` | Upsert, search, and remove chunks in ChromaDB |
| Retriever | `retrieval/retriever.py` | Embed the query and apply ownership/document filters |
| Generation | `generation/service.py`, `llm/` | Build the context prompt and call Azure OpenAI |
| Composition | `container.py` | Construct the shared providers and services |

The worker is started and stopped by the FastAPI
[application lifespan](../../main.py). It polls the job table, claims queued
jobs, and recovers jobs that remain in processing beyond its stale-job
threshold.

## Supported sources

### Current file-upload flow

| Type | Extensions |
| --- | --- |
| PDF | `.pdf` |
| Word document | `.docx` |
| Excel workbook | `.xlsx` |
| Text | `.txt`, `.md`, `.csv`, `.log` |

Source detection uses the supplied MIME type and/or filename. A file can be
accepted for upload but still fail ingestion if it is corrupt, unsupported, or
contains no extractable text.

### Not supported by document upload

- Images: OCR is not implemented. Image uploads are rejected before job
  creation.
- Legacy `.doc` and `.xls` files.
- URL ingestion or raw text ingestion through the public API. URL and text
  loaders are registered internally, but there are no corresponding document
  creation endpoints.
- Scanned PDFs with no embedded text layer.

## Ingestion lifecycle

1. `POST /documents/` or `PUT /documents/{document_id}/file` stores a document
   version and queues an ingestion job in PostgreSQL.
2. The worker claims a queued job, checks that the document is active and still
   has the version recorded by the job, then writes its bytes to a temporary
   file for the loader.
3. The loader yields LangChain `Document` values. Source metadata includes the
   document ID, version, owner ID, filename, and MIME type.
4. `DocumentChunker` splits the content. Defaults are **1,000 characters per
   chunk**, **150 characters of overlap**, and **32 chunks per embedding/index
   batch**.
5. Each batch is embedded and upserted to ChromaDB. Chunk IDs are stable for a
   document version and chunk number:
   `document_id:v<version>:chunk-<index>`.
6. After indexing, the service verifies that the document is still active and
   the indexed version is still current, then removes older chunks.
7. The job is marked complete. If extraction, embedding, or indexing fails,
   the worker records the failure and logs the error.

An empty extraction is treated as a failed ingestion. It does not remove a
previously indexed version. If a document is archived or deleted, its vectors
are removed from ChromaDB. If the document changes during processing, chunks
from the outdated job are removed.

Job stage and chunk progress are stored in PostgreSQL, but there is currently
no public ingestion-job status endpoint. Use backend logs and database records
to diagnose a queued or failed job.

## Retrieval and answer generation

`Retriever.retrieve()` validates the query parameters, embeds a non-empty
question, and searches ChromaDB. Every chat retrieval includes a `user_id`
filter so one user's chunks are not returned for another user. An optional
`document_id` filter is supported internally, but the current chat endpoint
does not expose document selection: it searches the signed-in user's indexed
documents.

The Chroma collection is configured by `CHROMA_COLLECTION_NAME` (default
`documents`). The application supplies normalized vectors directly; Chroma's
default embedding function is not used. The default query count is **5 chunks**.

The generation service formats retrieved chunk text with source labels and
instructs Azure OpenAI to answer from the context without inventing unsupported
facts. The message streaming endpoint uses Azure OpenAI's asynchronous
`astream()` API and forwards each generated text chunk as an SSE `token` event
as it arrives. The terminal `done` event includes the complete answer, whether
retrieval provided context, and source records with document ID/version,
chunk ID, filename, and retrieval score. Non-streaming callers can use
`RAGService.answer()` to receive the structured `RAGAnswer` directly.

When no chunks are found, the generation prompt tells the model that no
relevant context was found and to identify insufficient context; the returned
answer has an empty `sources` list and `has_context` set to `false`.

## Configuration

RAG uses the main application's `.env` file:

| Setting | Default / Compose value | Purpose |
| --- | --- | --- |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformers model used for documents and queries |
| `CHROMA_HOST` | `chromadb` | Chroma hostname from inside Compose |
| `CHROMA_PORT` | `8000` | Chroma port from inside Compose |
| `CHROMA_COLLECTION_NAME` | `documents` | Chroma collection |
| `AZURE_OPENAI_ENDPOINT` | Required | Azure OpenAI resource endpoint |
| `AZURE_OPENAI_API_KEY` | Required | Azure OpenAI credential |
| `AZURE_OPENAI_DEPLOYMENT` | Required | Chat model deployment |
| `AZURE_OPENAI_API_VERSION` | Required | Azure OpenAI API version |

See [`.env.example`](../../.env.example) for the complete template. On first
startup the Sentence Transformers model may need to be downloaded; the backend
requires outbound network access and enough disk space. For host-run
development, use Chroma at `localhost:8001`; within Compose, use
`chromadb:8000`.

## Development and tests

From the repository root, run:

```powershell
python -m unittest discover -s tests\unit -p "test_*.py" -v
```

RAG unit tests mock ChromaDB, model inference, PostgreSQL, and Azure OpenAI.
They verify component contracts and metadata/filter behavior, but do not prove
that external services are reachable. To perform a live check:

1. Start Compose and confirm services with `podman compose ps`.
2. Follow backend logs with `podman compose logs -f app`.
3. Upload a small text-based PDF, DOCX, XLSX, or text file.
4. Wait for ingestion, then ask a question answered by that file.
5. Confirm ingestion completed in the logs and the answer uses its content.

## Operational notes and limitations

- The worker runs inside each backend process. Multiple backend replicas
  therefore run multiple workers; PostgreSQL row locking with `skip_locked`
  coordinates job claiming.
- PostgreSQL and ChromaDB do not share a transaction. A new version is indexed
  first, then checked for current/active status, and older vectors are removed.
  A process failure between vector writes and job completion may require retry
  or operator inspection.
- The public API does not expose ingestion status or vector-store health.
- Changing the embedding model requires re-embedding existing documents. A
  Chroma collection must not mix incompatible vector dimensions or embedding
  spaces.
- Chunk sizes are character-based, not tokenizer-token-based.
