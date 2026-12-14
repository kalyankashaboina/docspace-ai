# Standalone RAG Application

A full-stack document question-answering application. The React frontend uses a
FastAPI backend for authentication, conversations, document management, and
streamed RAG responses. A separate worker processes uploaded documents.

## Architecture

```text
React + TypeScript
        |
        v
FastAPI API ---- PostgreSQL (users, chats, documents, ingestion jobs)
        |                         ^
        v                         |
Configured vector store     Ingestion worker
 (Chroma or Qdrant)          loaders -> chunks -> FastEmbed embeddings
        ^                         |
        +-------------------------+

Uploaded files: local filesystem by default, optionally Cloudinary
LLM: user-configured provider credentials or Azure OpenAI configuration
```

The API and ingestion worker are independent processes. Uploads create
versioned ingestion jobs in PostgreSQL; the worker parses documents, chunks
their content, generates embeddings, and writes them to the selected vector
store. Chat requests retrieve authorized document chunks and stream a grounded
response.

## Run with Docker Compose

Prerequisites: Docker Desktop with Docker Compose.

1. Copy `.env.example` to `.env`.
2. Set a strong `JWT_SECRET` and `POSTGRES_PASSWORD`. Configure Google OAuth,
   SMTP, and an LLM provider for the corresponding features. Set
   `BYOK_ENCRYPTION_KEY` to a generated Fernet key if users will save provider
   credentials.
3. Start the application:

   ```powershell
   docker compose up --build
   ```

The API container applies Alembic migrations before starting. The web
application is available at `http://localhost:3000`, the API at
`http://localhost:8000`, and OpenAPI documentation at `http://localhost:8000/docs`.
The default vector store is Chroma. Qdrant is also started by Compose and can be
selected by setting `VECTOR_STORE_BACKEND=qdrant` in `.env`.

The database URL may include its database path. `DATABASE_NAME` is used only
when the URL has no database path. Within Compose, use service names such as
`db`, `chroma`, and `qdrant` as hostnames.

Uploaded files use local storage by default. To use Cloudinary, set all three
`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`
values. Partial Cloudinary configuration is rejected rather than silently
falling back to local storage.

## Local development

For local development with your configured PostgreSQL/Qdrant endpoints, keep
those deployed service URLs in the root `.env`. Set `FRONTEND_URL` to
`http://localhost:3000`, `GOOGLE_REDIRECT_URI` to
`http://localhost:8000/auth/google/callback`, and use local CORS origins.
Register that exact Google callback URL in the Google OAuth client settings.
For local HTTP, use `COOKIE_SECURE=false` and `COOKIE_SAMESITE=lax`.

Backend dependencies and tests use `uv`:

```powershell
uv sync --group dev
uv run --env-file .env uvicorn main:app --host 127.0.0.1 --port 8000
```

Run the frontend in a second terminal, pointing its API requests to the local
backend:

```powershell
Set-Location ai-document-workspace
npm ci
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
npm run dev -- --host 127.0.0.1 --port 3000
```

Open `http://localhost:3000`. The API health endpoint is
`http://localhost:8000/health`. Do not run Alembic migrations or the background
worker against a deployed database unless you intend to change its schema or
process its queued ingestion jobs.

For Docker Compose, the default `/api` frontend URL uses the Vite proxy to the
local API container. Set `VITE_API_BASE_URL` only when intentionally using a
different API endpoint.

## Checks

```powershell
uv run python -m pytest
uv run ruff check app tests main.py worker.py
Set-Location ai-document-workspace
npm run type-check
npm run lint
npm run build
```

For implementation details, see [the RAG developer guide](app/rag/README.md).
