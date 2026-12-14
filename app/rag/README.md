# RAG Developer Guide

This document explains the RAG architecture, component responsibilities, ingestion flow, retrieval flow, streaming flow, and development guidelines for this project.

The goal is to keep the RAG implementation **simple, understandable, and easy to maintain** without introducing unnecessary abstraction layers.

---

## 1. What is RAG?

RAG stands for **Retrieval-Augmented Generation**.

Instead of asking the LLM to answer a question using only its trained knowledge, the application first retrieves relevant information from the application's document collection and then gives that information to the LLM as context.

The basic flow is:

```text
User Question
      |
      v
Generate Query Embedding
      |
      v
Search the configured vector database
      |
      v
Relevant Document Chunks
      |
      v
Build Prompt With Context
      |
      v
Azure OpenAI
      |
      v
Answer
```

For document ingestion, the flow works in the opposite direction:

```text
Document
   |
   v
Loader
   |
   v
Document Chunks
   |
   v
Embeddings
   |
   v
Qdrant
```

These two flows are independent.

---

# 2. High-Level Architecture

The application has two separate runtime processes.

### API process

The API handles:

* Authentication
* Users
* Conversations
* Messages
* Document uploads
* Creating ingestion jobs
* RAG question answering
* Streaming answers

### Worker process

The worker handles:

* Finding queued ingestion jobs
* Claiming jobs
* Running document ingestion
* Updating ingestion progress
* Marking jobs as completed or failed
* Recovering stale jobs

The API does **not** start the ingestion worker.

---

# 3. Runtime Architecture

```text
                    ┌──────────────────────┐
                    │      FastAPI API     │
                    │       main.py        │
                    └──────────┬───────────┘
                               |
              ┌────────────────┴────────────────┐
              |                                 |
              v                                 v
       Document Upload                     Message API
              |                                 |
              v                                 v
       DocumentService                    MessageService
              |                                 |
              v                                 v
       IngestionJob                    RAGService
        QUEUED state                       |
                                             |
                                             v
                                   Embedder + Qdrant
                                             |
                                             v
                                       Azure OpenAI
                                             |
                                             v
                                          SSE
```

The worker is a separate process:

```text
                    ┌──────────────────────┐
                    │      worker.py       │
                    └──────────┬───────────┘
                               |
                               v
                    ┌──────────────────────┐
                    │  IngestionWorker     │
                    └──────────┬───────────┘
                               |
                               v
                    ┌──────────────────────┐
                    │ IngestionPipeline    │
                    └──────────┬───────────┘
                               |
             ┌─────────────────┼─────────────────┐
             |                 |                 |
             v                 v                 v
           Loader           Chunker           Embedder
                                               |
                                               v
                                             Qdrant
```

---

# 4. Project Structure

The RAG package separates orchestration, embeddings, retrieval, generation,
storage, source loaders, and shared models. Utility modules expose functions;
the pipeline and answer service orchestrate workflows as classes, while
source loaders encapsulate their loader behavior.

```text
app/rag/
├── exceptions.py
├── rag_service.py
├── embedding/
│   ├── embedder.py
│   └── embedder_model.py
├── generation/
│   ├── llm.py
│   ├── lcel.py
│   ├── output_parser.py
│   └── prompt.py
├── ingestion/
│   ├── chunker.py
│   ├── pipeline.py
│   └── loaders/
│       ├── base.py
│       ├── detector.py
│       ├── registry.py
│       ├── docx.py
│       ├── image.py
│       ├── pdf.py
│       ├── text.py
│       ├── url.py
│       └── xlsx.py
├── retrieval/
│   └── retrieval.py
├── store/
│   ├── base.py
│   ├── factory.py
│   ├── chroma.py
│   └── qdrant.py
├── models/
│   ├── entities.py
│   ├── enums.py
│   └── results.py
└── __init__.py
```

Worker code:

```text
app/workers/
└── ingestion_worker.py
```

Worker entry point:

```text
worker.py
```

API entry point:

```text
main.py
```

---

# 5. RAG Components

The RAG implementation has a small number of components.

## `generation/llm.py`

Provides cached Azure chat-model clients for generation and vision. The normal
chat model uses `AZURE_OPENAI_DEPLOYMENT`; the image loader uses
`AZURE_OPENAI_VISION_DEPLOYMENT` when configured and otherwise uses that same
deployment.

`RAGService` builds its prompt/model/output-parser chain from the chat model.
Non-streaming answers use the chain's `ainvoke()` method; streamed answers use
the chain's `astream()` method. The module does not expose separate `generate()`
or `stream()` functions.

```python
get_chat_model()
```

```python
get_vision_model()
```

returns the configured models. Image loading calls the synchronous vision model
from a worker thread so the async ingestion event loop is not blocked.

---

## `embedder.py`

Responsible for converting text into vector embeddings.

It provides:

```python
embed_documents()
```

for document chunks and:

```python
embed_query()
```

for user questions.

The current implementation uses:

```text
SentenceTransformer
```

and normalizes embeddings before returning them.

---

## `chunker.py`

Responsible for splitting loaded documents into smaller chunks.

The project uses:

```text
RecursiveCharacterTextSplitter
```

The chunker supports:

* Chunk size
* Chunk overlap
* Chunk metadata
* Batch iteration

Example:

```text
Large Document
      |
      v
Chunk 0
Chunk 1
Chunk 2
Chunk 3
...
```

Chunking is performed before embeddings are generated.

---

## `store/`

`base.py` defines the common `VectorStore` interface. `factory.py` selects
the configured backend, and the Qdrant and Chroma modules implement the same
operations for writing, searching, retrieving, and deleting chunks.

Set `VECTOR_STORE_BACKEND=qdrant` or `VECTOR_STORE_BACKEND=chroma` to select
the backend. Qdrant is the default. Configure its endpoint and collection with
`QDRANT_HOST`, `QDRANT_PORT`, and `QDRANT_COLLECTION_NAME`; configure Chroma
with `CHROMA_HOST`, `CHROMA_PORT`, and `CHROMA_COLLECTION_NAME`.

Both backends support `upsert_chunks()`, `search_chunks()`, `get_chunk()`,
`get_chunks()`, deletion by chunk ID, `delete_document()`,
`delete_user()`, and metadata-filtered deletion with `delete_by_filter()`.
Document ingestion, retrieval, and user/document deletion use the selected
backend through `get_vector_store()`. Switching backends does not migrate
existing vectors; point the chosen backend at a collection containing the
desired data.

---

## `loaders/`

Loaders convert different document sources into LangChain `Document` objects.

Supported loaders currently include:

```text
PDF
DOCX
XLSX
Text
Image
URL
```

The loader system contains:

```text
base.py
detector.py
registry.py
```

The detector determines the source type.

The registry selects the appropriate loader.

The pipeline then uses the loader to read the document.

URL ingestion accepts only HTTP(S) URLs whose resolved addresses are public.
Redirects and environment-configured proxies are disabled, and requests have a
finite timeout. These checks are defense in depth; deployments should also
restrict outbound network access to prevent DNS-rebinding and routing-based
access to internal services. URL query strings are retained in stored source
metadata, so do not ingest URLs that contain credentials or signed tokens.

Image ingestion uses Azure OpenAI vision to describe the image and transcribe
readable text before chunking and embedding the description. PNG, JPEG, BMP,
TIFF, and WebP files are normalized to JPEG; animated or multi-page images send
up to 10 frames in one request. Images are resized to at most 2048 pixels per
dimension, and converted data is limited to 20 MiB per request. Configure
`AZURE_OPENAI_VISION_DEPLOYMENT` to use a separate vision-capable deployment;
when unset, image ingestion uses `AZURE_OPENAI_DEPLOYMENT`, which must support
image inputs. The vision request is made during worker ingestion, so the worker
needs the Azure endpoint, API key, API version, and a vision-capable deployment.

---

# 6. Ingestion Architecture

Document ingestion is asynchronous from the API's perspective.

The upload request does **not** perform document parsing, chunking, embedding, and vector indexing directly.

Instead:

```text
Upload
  |
  v
DocumentService
  |
  v
Create Document
  |
  v
Create IngestionJob
  |
  v
QUEUED
```

The API can return after the job has been committed.

The worker later processes the job.

---

# 7. Complete Ingestion Flow

The complete ingestion flow is:

```text
                    Document Upload
                           |
                           v
                    DocumentService
                           |
                           v
                     Database
                           |
                           v
                 IngestionJob = QUEUED
                           |
                           |
                 separate worker process
                           |
                           v
                    IngestionWorker
                           |
                           v
                  Claim queued job
                           |
                           v
                  IngestionPipeline
                           |
                           v
                    Detect source
                           |
                           v
                        Loader
                           |
                           v
                     Documents
                           |
                           v
                       Chunker
                           |
                           v
                      Chunks
                           |
                           v
                       Embedder
                           |
                           v
                     Embeddings
                           |
                           v
                        Qdrant
```

---

# 8. `IngestionWorker`

The worker is intentionally small.

Its responsibility is queue management.

It:

1. Polls the database.
2. Recovers stale processing jobs.
3. Claims the next queued job.
4. Calls `IngestionPipeline`.
5. Marks the job as completed when ingestion succeeds.
6. Marks the job as failed when ingestion raises an error.
7. Continues polling.

The worker does **not** contain:

* Loader creation
* Chunking logic
* Embedding logic
* Qdrant indexing logic
* Document parsing logic

Those responsibilities belong to `IngestionPipeline`.

---

# 9. `worker.py`

`worker.py` is only the executable entry point for the worker process.

Conceptually:

```text
worker.py
   |
   v
IngestionPipeline
   |
   v
IngestionWorker
   |
   v
run_forever()
```

Start it separately from the API:

```bash
python worker.py
```

Do not start it from FastAPI lifespan.

---

# 10. `IngestionPipeline`

`IngestionPipeline` is the main ingestion component.

It owns the technical ingestion dependencies required to process a document:

```text
get_loader(source_type)
chunk_documents()
embed_documents()
upsert_chunks()
```

This keeps component construction and ingestion execution together instead of spreading it across multiple service/container classes.

The pipeline performs:

```text
Source Detection
      ↓
Loader Selection
      ↓
Document Loading
      ↓
Chunking
      ↓
Embedding
      ↓
Vector Indexing
```

It also handles ingestion-specific progress callbacks.

---

# 11. Why There Is No `IngestionService`

There is intentionally no separate:

```text
IngestionService
```

layer.

The previous architecture could have looked like:

```text
Worker
  ↓
IngestionService
  ↓
IngestionPipeline
  ↓
Loader / Chunker / Embedder / Qdrant
```

That adds another layer without providing enough value.

The simplified architecture is:

```text
Worker
  ↓
IngestionPipeline
  ↓
Loader / Chunker / Embedder / Qdrant
```

This makes the ownership clearer.

### Worker

Responsible for:

```text
Job queue
Claim
Retry/recovery
Completed/failed state
Polling
```

### Pipeline

Responsible for:

```text
Document ingestion
Loading
Chunking
Embedding
Indexing
Ingestion progress
```

---

# 12. Ingestion Job Lifecycle

An ingestion job normally moves through these states:

```text
QUEUED
   |
   v
PROCESSING
   |
   +-------> COMPLETED
   |
   +-------> FAILED
   |
   +-------> SKIPPED
```

The worker claims a `QUEUED` job and changes it to `PROCESSING`.
It marks a job `SKIPPED` when the document is missing or its version changed
before ingestion starts.

The worker tracks the current stage and in-flight batch in memory while
processing. It writes one progress checkpoint after each batch has been
embedded and indexed, including the last completed batch number, chunk/page
counters, stage, and update time. If processing fails, it persists the failing
stage and error details (including the in-flight batch in the error message)
while preserving the last successful batch checkpoint and counters.

The job row is also written when a worker claims a job and when it completes or
fails. Stage changes during an active batch are not written individually.

```

---

# 13. Stale Job Recovery

The worker also protects against jobs becoming permanently stuck.

For example:

```text
PROCESSING
    |
    | worker crashes
    |
    v
stale job
```

On a later worker cycle, stale processing jobs are recovered:

```text
PROCESSING
    |
    v
stale
    |
    v
QUEUED
```

The job can then be processed again.

This logic belongs to `IngestionWorker` because it is queue/job management rather than document processing.

---

# 14. Document Versioning

Documents have versions.

For example:

```text
Document A
    version 1
```

After the file is updated:

```text
Document A
    version 2
```

The vector store keeps version information in chunk metadata.

A chunk ID follows this pattern:

```text
{document_id}:v{document_version}:chunk-{chunk_index}
```

Example:

```text
123:v2:chunk-15
```

This makes vector records unique across document versions.

---

# 15. Handling Document Updates

When a document file is updated:

```text
Document version 1
        |
        v
Update file
        |
        v
Document version 2
        |
        v
Create new ingestion job
        |
        v
Worker processes version 2
```

After successful ingestion, obsolete vector versions can be removed.

The pipeline also validates that the document version did not change unexpectedly while ingestion was running.

---

# 16. Handling Document Deletion and Archive

When a document is deleted or archived, its vectors must also be removed from Qdrant.

The vector store provides:

```python
delete_document()
```

for removing all vectors belonging to a document.

It also provides `delete_version()` for removing one specific version.

`delete_old_versions()` removes older versions after the current version has
been successfully indexed.

---

# 17. Metadata

Every indexed chunk contains metadata.

Important metadata includes:

```text
document_id
document_version
user_id
file_name
mime_type
source_type
chunk_index
```

Example:

```python
{
    "document_id": "...",
    "document_version": 1,
    "user_id": "...",
    "file_name": "example.pdf",
    "mime_type": "application/pdf",
    "source_type": "pdf",
    "chunk_index": 5,
}
```

This metadata is important for:

* Filtering retrieval by selected document IDs
* Identifying sources
* Version management
* Deleting document vectors

---

# 18. Question Answering Flow

The question-answering flow is separate from ingestion.

```text
User Question
      |
      v
Message API
      |
      v
MessageService
      |
      v
RAGService
      |
      v
Embed Query
      |
      v
Search Qdrant
      |
      v
Retrieved Chunks
      |
      v
Build Prompt
      |
      v
Azure OpenAI
      |
      v
Answer
```

The RAG service does not load or chunk documents.

Documents are already indexed by the ingestion pipeline.

---

# 19. `RAGService`

`RAGService` is responsible for question answering.

It coordinates:

```text
embed_query()
search_chunks()
cached Azure chat model (`get_chat_model`)
```

Its main operations are:

```python
answer()
```

and:

```python
stream_answer()
```

The service:

1. Validates the question.
2. Creates the query embedding.
3. Searches Qdrant.
4. Builds the context.
5. Builds the LLM prompt.
6. Calls Azure OpenAI.
7. Builds source information.
8. Returns the answer.

---

# 20. Retrieval

For every question:

```text
Question
   |
   v
embed_query()
   |
   v
Query Embedding
   |
   v
search_chunks()
```

The search is filtered by explicitly selected document ID(s):

```text
document_id
```

The query filters by both `user_id` and the selected document IDs. The message
flow first loads active document IDs belonging to the current user, then passes
those IDs to RAG.

---

# 21. Top-K Retrieval

The RAG service uses `top_k` to control how many chunks are retrieved.

Example:

```python
top_k = 5
```

means the vector store attempts to return the five most relevant chunks.

The default should remain small enough to keep the prompt focused.

---

# 22. Prompt Construction

The retrieved chunks are converted into context.

Conceptually:

```text
Context:

[Source 1: document.pdf]
Relevant text...

[Source 2: manual.pdf]
Relevant text...

Question:
How does feature X work?

Answer:
```

The prompt instructs the model to:

* Use the provided context as the primary source.
* Avoid inventing unsupported information.
* Clearly say when the context is insufficient.
* Keep the response concise and relevant.

---

# 23. Source Information

The RAG service also returns source information for retrieved chunks.

Each source contains information such as:

```text
document_id
document_version
chunk_id
file_name
score
```

This allows the API/client to understand which documents contributed to the answer.

---

# 24. True Streaming

The application uses actual Azure OpenAI streaming.

The flow is:

```text
Azure OpenAI
      |
      | token/chunk
      v
RAGService._stream()
      |
      v
RAGService.stream_answer()
      |
      v
MessageService
      |
      v
SSE
      |
      v
Client
```

The RAG chain streams with:

```python
chain.astream()
```

The chain streams output-parser chunks as they arrive; it does not wait for the
entire answer before streaming.

---

# 25. SSE Streaming

The message API exposes the response as:

```text
text/event-stream
```

The client receives answer chunks incrementally.

Conceptually:

```text
data: {"type":"token","content":"Hello"}

data: {"type":"token","content":" there"}

data: {"type":"token","content":"!"}

data: {"type":"done", ...}
```

The exact event format is controlled by `MessageService`.

Token content is plain text and can contain Markdown. The browser renders the
same supported Markdown formats during streaming and when loading saved
messages. Bare HTTP, HTTPS, and `www.` URLs are clickable; embedded HTML is
displayed as text, and Markdown links only activate HTTP, HTTPS, and mailto
URLs. Bold and italic emphasis, including underscore-delimited emphasis,
nested ordered/unordered lists, and horizontal rules are supported. Keep the
SSE event shape unchanged when updating the frontend renderer.

---

# 26. API and Worker Separation

This separation is intentional.

### API process

```text
main.py
```

Handles:

```text
HTTP
Authentication
Documents
Messages
RAG queries
SSE
```

### Worker process

```text
worker.py
```

Handles:

```text
Ingestion jobs
Document processing
Vector indexing
Job recovery
```

The API does not perform heavy document ingestion during the upload request.

The worker does not expose HTTP endpoints.

---

# 27. Starting the Application

Start the API:

```bash
uvicorn main:app --reload
```

Start the worker separately:

```bash
python worker.py
```

Both processes need access to:

```text
PostgreSQL
Qdrant
Embedding model
Azure OpenAI configuration
```

depending on which operations they perform.

---

# 28. API and Worker Communication

The API and worker communicate through the database.

The API creates:

```text
IngestionJob
status = QUEUED
```

The worker queries the database for queued jobs.

Therefore there is no direct API-to-worker HTTP call.

```text
API
 |
 | INSERT ingestion job
 v
Database
 |
 | worker polls
 v
Worker
 |
 | process document
 v
Qdrant
```

This makes the worker independently scalable.

---

# 29. Multiple Workers

The ingestion job repository uses database row locking with:

```python
with_for_update(skip_locked=True)
```

This allows multiple workers to safely compete for jobs.

Conceptually:

```text
                Database
                   |
        ┌──────────┼──────────┐
        |          |          |
        v          v          v
    Worker 1   Worker 2   Worker 3
        |          |          |
        v          v          v
      Job A      Job B      Job C
```

A worker does not accidentally process the same queued job as another worker.

---

# 30. Component Responsibilities

Keep responsibilities simple.

| Component           | Responsibility                               |
| ------------------- | -------------------------------------------- |
| `generation/llm.py` | Cached Azure chat and vision model clients   |
| `embedder.py`       | Generate document/query embeddings           |
| `chunk_documents`   | Split documents into batches of chunks       |
| `store/qdrant.py`   | Store/search/delete vectors                  |
| `get_loader()`      | Select the correct document loader           |
| Loaders             | Read individual source formats               |
| `IngestionPipeline` | Complete document ingestion flow             |
| `IngestionWorker`   | Poll and process ingestion jobs              |
| `RAGService`        | Retrieve context and generate answers        |
| `DocumentService`   | Document CRUD and creation of ingestion jobs |
| `MessageService`    | Message handling and SSE response            |

---

# 31. What Should NOT Be Added

Keep the RAG architecture simple.

Do not introduce additional layers such as:

```text
RAGContainer
RAGFactory
IngestionService
RetrievalService
GenerationService
EmbeddingService
VectorStoreService
LLMService
```

unless there is a concrete requirement for them.

The existing components already have clear responsibilities.

Prefer:

```text
Worker
  ↓
IngestionPipeline
```

over:

```text
Worker
  ↓
Service
  ↓
Pipeline
  ↓
Factory
  ↓
Container
  ↓
Components
```

The goal is readable code, not maximum abstraction.

---

# 32. Dependency Construction

There are two different dependency contexts.

## API

The API needs the components required for question answering.

Conceptually:

```text
RAGService
 ├── embed_query()
 ├── search_chunks()
 └── cached Azure chat model (`get_chat_model`)
```

These can be provided through FastAPI dependencies.

## Worker

The worker needs the ingestion components and the Azure vision model when it
processes image sources.

Conceptually:

```text
IngestionPipeline
 ├── get_loader()
 ├── chunk_documents()
 ├── Embedder
 ├── add_chunks()
 └── Azure vision model (for image sources)
```

The important rule is:

**The worker should not contain the detailed construction of every RAG component.**

The pipeline owns the ingestion dependencies.

---

# 33. Why API and Worker Dependencies Are Separate

The API does not need:

```text
get_loader()
chunk_documents()
```

to answer a question.

The worker does not need the chat model for ordinary text/document ingestion,
but image ingestion calls Azure OpenAI vision. Therefore the worker needs the
Azure OpenAI configuration when image sources are accepted.

Keeping the two flows separate avoids unnecessary initialization and keeps each process focused.

---

# 34. Error Handling

Ingestion errors should cause the job to become:

```text
FAILED
```

The worker catches processing exceptions and records the error message on the ingestion job.

The worker then continues processing future jobs.

A single failed document should not terminate the worker process.

RAG-specific exception types are defined in [`exceptions.py`](./exceptions.py).
Catch `RAGError` when a caller handles all RAG failures; catch the narrowest
subclass when behavior depends on the failure stage:
Raise these exception classes without arguments. Each class defines its
user-facing `detail`, which is also the exception message.

* `RAGFileLoadError` and `RAGURLLoadError` identify source-loading failures.
* `RAGUnsupportedSourceError` identifies unsupported file or source types.
* `RAGChunkingError` identifies failures while splitting source documents.
* `RAGStorageError` identifies failures persisting or deleting chunks.
* `RAGEmbeddingError`, `RAGRetrievalError`, and `RAGGenerationError` identify
  their respective pipeline stages.
* `RAGValidationError`, `RAGConfigurationError`, and `RAGConnectionError`
  identify invalid inputs, configuration, and dependency connectivity.

`RAGLoaderError` and `RAGIngestionError` are category base classes for shared
handling of loader and ingestion failures.

---

# 35. Empty Documents

If a loader produces no usable text, the ingestion pipeline should not silently mark the document as successfully indexed.

The pipeline raises an error such as:

```text
No text could be extracted from the document.
```

The worker then marks the ingestion job as failed.

---

# 36. Development Guidelines

When adding or changing RAG functionality:

### Keep components focused

For example:

```text
Embedder → embeddings
store/qdrant.py → vector operations
chunk_documents() → chunking
```

Do not mix unrelated responsibilities.

### Prefer simple composition

Use direct objects instead of introducing factories or containers without a real need.

### Keep ingestion and question answering separate

Ingestion:

```text
Document → Chunks → Embeddings → Qdrant
```

Question answering:

```text
Question → Embedding → Qdrant → LLM
```

### Do not put worker logic into FastAPI

The worker must remain a separate process.

### Do not put ingestion logic into `RAGService`

`RAGService` is for retrieval and generation.

---

# 37. Adding a New Document Type

To support a new document type:

1. Create a loader under:

```text
app/rag/ingestion/loaders/
```

2. Implement the loader interface from:

```text
base.py
```

3. Add source-type detection if required under
   `app/rag/ingestion/loaders/detector.py`.

4. Add the loader to the mapping in:

```text
registry.py
```

5. The ingestion pipeline will select the loader through `get_loader()`.

The chunking, embedding, and vector indexing logic does not need to be duplicated for every file type.

---

# 38. Adding a New Embedding Model

The embedding implementation is isolated in:

```text
app/rag/embedding/embedder.py
```

Changing the embedding model should primarily affect the `Embedder` configuration/implementation.

Be aware that changing embedding dimensions or model behavior generally requires rebuilding the vector collection/index.

---

# 39. Changing Vector Storage

Vector operations are isolated in:

```text
app/rag/store/qdrant.py
```

The ingestion pipeline and RAG service interact with the vector store through its existing methods.

A future vector database change should therefore be localized rather than spread throughout the application.

---

# 40. Changing the LLM Provider

LLM communication is isolated in:

```text
app/rag/generation/llm.py
```

The rest of the RAG flow should not need to know Azure-specific implementation details.

The module exposes cached `get_chat_model()` and `get_vision_model()` clients.
`RAGService` uses `ainvoke()` for complete answers and `astream()` for streaming
through its composed LangChain chain.

---

# 41. Performance Considerations

Document ingestion can be expensive because it involves:

```text
File parsing
Chunking
Embedding
Vector indexing
```

This is why ingestion runs in a separate worker process.

The pipeline processes chunks in batches rather than embedding and indexing every chunk individually.

The default batch size is 32 chunks. It can be changed when constructing
`IngestionPipeline`; it is not currently an environment setting.

---

# 42. Qdrant Networking

The application connects to Qdrant through:

```text
HTTP
```

The Qdrant host and port come from application configuration.

The API and worker must be able to reach the Qdrant server when they perform vector operations.

Typical Compose configuration:

```text
From the host:      localhost:6333
Inside Compose:     qdrant:6333
```

The Qdrant dashboard is available from the host at `http://localhost:6333/dashboard`.

---

# 43. Database Networking

The worker also requires access to the application's PostgreSQL database because ingestion jobs are stored there.

The API and worker therefore need compatible database configuration.

The worker cannot process jobs if it cannot connect to PostgreSQL.

---

# 44. Troubleshooting

## Upload succeeds but ingestion never starts

When using Docker Compose, check that the worker is running:

```bash
docker compose ps worker
docker compose logs -f worker
```

Then check the ingestion job status.

A newly uploaded document should create:

```text
QUEUED
```

---

## Job remains QUEUED

Likely causes:

* Worker is not running.
* Worker cannot connect to PostgreSQL.
* Worker is using incorrect database configuration.

---

## Job remains PROCESSING

Check the worker logs.

If the worker crashed or stopped unexpectedly, stale-job recovery should eventually move the job back to:

```text
QUEUED
```

---

## Vector search returns no results

Check:

1. The document ingestion job completed.
2. Qdrant is reachable.
3. The correct collection is being used.
4. The request supplies the intended document ID(s).
5. The document metadata contains the expected `document_id`.
6. The embedding model is consistent between ingestion and retrieval.

---

## Answers are not streaming

The RAG chain streams with:

```python
chain.astream()
```

and that the message endpoint returns:

```text
text/event-stream
```

The backend should not use the chain's non-streaming `ainvoke()` method for
streaming requests.

---

# 45. Important Design Rules

These rules summarize the intended architecture.

### Rule 1

**API and worker are separate processes.**

### Rule 2

**The API creates ingestion jobs; it does not process the document.**

### Rule 3

**The worker owns job polling and job state transitions.**

### Rule 4

**`IngestionPipeline` owns the actual ingestion process and its technical ingestion components.**

### Rule 5

**There is no separate `IngestionService`.**

### Rule 6

**`RAGService` is responsible for question answering, not document ingestion.**

### Rule 7

**Azure OpenAI streaming must remain true streaming using `astream()`.**

### Rule 8

**Qdrant is the vector store for both ingestion and retrieval.**

### Rule 9

**User filtering must be applied during retrieval.**

### Rule 10

**Avoid unnecessary abstraction layers.**

---

# 46. Final Architecture

The final architecture can be summarized as two simple pipelines.

## Ingestion

```text
                 API
                  |
                  v
           DocumentService
                  |
                  v
          IngestionJob QUEUED
                  |
                  v
            IngestionWorker
                  |
                  v
          IngestionPipeline
                  |
        ┌─────────┼─────────┐
        v         v         v
      Loader   Chunker   Embedder
                           |
                           v
                         Qdrant
```

## Question Answering

```text
                  API
                   |
                   v
             MessageService
                   |
                   v
               RAGService
                   |
          ┌────────┼────────┐
          v        v        v
       Embedder  Qdrant  Azure chat model
                           |
                           v
                         SSE
                           |
                           v
                         Client
```

This separation keeps the system easy to understand:

```text
IngestionPipeline
    = put documents into the knowledge base

RAGService
    = retrieve knowledge and answer questions

IngestionWorker
    = run ingestion jobs

DocumentService
    = manage documents and create ingestion jobs

MessageService
    = manage conversations/messages and stream answers
```

That is the intended RAG architecture for this project.
