# DocSpace AI

**A document-grounded AI workspace for asking questions about your own files.**

DocSpace AI combines a React frontend, a FastAPI backend, and a separate
ingestion worker. It uses retrieval-augmented generation (RAG) to find relevant
passages in a user's indexed documents and provide them as context to a
configured language model.

The application is designed for document-grounded answers, not web search.
Factual questions are instructed to use the retrieved context and to acknowledge
when it is insufficient.

> For AI coding assistants, see [`prompt.md`](prompt.md). For RAG internals, see
> [`app/rag/README.md`](app/rag/README.md).

## Live application

- **Frontend:** <https://docspace-ai-zeta.vercel.app/>
- **API health:** <https://docspace-ai-zeta.vercel.app/api/health>

The API health route currently responds through the Vercel proxy. Documents and
conversations require Google sign-in; chat also requires a configured model
provider.

## What it does

- Google OAuth sign-in and user-specific workspaces.
- Upload common PDF, Word, text, spreadsheet, and presentation documents (up to
  20 MB; actual format support is validated by the configured loaders).
- Queue document processing and display ingestion progress in the UI.
- Ask questions about active, indexed documents and receive streamed responses
  with source references.
- Configure supported model providers with Bring Your Own Key (BYOK).
- Store vectors in Chroma (default) or Qdrant.
- Store files on the local filesystem or optionally use Cloudinary.

## How it works

```text
React + TypeScript frontend
            |
            v
       FastAPI API ---------------- PostgreSQL
         |     |                    users, documents, jobs,
         |     |                    conversations, messages
         |     |
         |     +------------------ Local files or Cloudinary
         |
         +------------------------ Configured chat model
         |
         +------------------------ Chroma or Qdrant
                                      ^
                                      |
                               Ingestion worker
                       load -> chunk -> embed -> index
```

### Upload and indexing

1. The frontend uploads a file to the API.
2. The API validates the upload, stores the file, creates a document record, and
   queues a versioned ingestion job in PostgreSQL.
3. The separate worker claims the job, extracts and chunks the content, creates
   normalized embeddings with FastEmbed, and indexes chunks in the configured
   vector store.
4. The frontend reads the document's ingestion status. A successful upload is
   not searchable until the worker has completed indexing.

The API and worker must use the same PostgreSQL, file-storage, and vector-store
configuration.

### Grounded chat

For each chat request, the backend obtains active document IDs for the
authenticated user, retrieves matching chunks scoped to that user and those
documents, and passes the retrieved context to the configured model. Responses
stream to the frontend with source references. The application does not
integrate web search for answering document questions.

### Model providers

The provider catalog includes OpenAI, Azure OpenAI, xAI/Grok, Groq, Google
Gemini, and Anthropic/Claude. The exact model options are defined in the
frontend provider catalog and backend provider service.

Submitted credentials are tested before saving, encrypted with
`BYOK_ENCRYPTION_KEY`, and never returned to the frontend after saving.

## Technology

| Area                     | Technologies                                                                   |
| ------------------------ | ------------------------------------------------------------------------------ |
| Frontend                 | React, TypeScript, Vite, Material UI, SCSS, Redux Toolkit Query                |
| Backend                  | Python 3.12+, FastAPI, async SQLAlchemy, PostgreSQL, Alembic                   |
| RAG                      | LangChain, FastEmbed, Chroma, Qdrant                                           |
| Storage                  | Local filesystem or optional Cloudinary                                        |
| Local development        | Docker Compose, `uv`, npm                                                      |
| Deployment configuration | Vercel frontend; Docker images and optional Render services for API and worker |

## Run locally with Docker Compose

### Requirements

- Docker Desktop with Docker Compose.
- Google OAuth client credentials for sign-in.
- A model provider configured in the app for chat.
- A Fernet key in `BYOK_ENCRYPTION_KEY` if users should save provider
  credentials.

### Start

1. Copy the example environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Set the required values in `.env`. Use development credentials only, and
   never commit the file or place secrets in frontend variables.
3. Start the stack:

   ```powershell
   docker compose up --build
   ```

Compose starts PostgreSQL, the API, the ingestion worker, the frontend, Chroma,
and Qdrant. Chroma is selected by default; set `VECTOR_STORE_BACKEND=qdrant` to
use Qdrant instead. The API container runs Alembic migrations before starting.

| Service               | Local URL                      |
| --------------------- | ------------------------------ |
| Web application       | <http://localhost:3000>        |
| API                   | <http://localhost:8000>        |
| API health            | <http://localhost:8000/health> |
| OpenAPI documentation | <http://localhost:8000/docs>   |

Within Compose, use service names such as `db`, `chroma`, and `qdrant` as
hostnames. Uploaded files use the local filesystem by default. To use
Cloudinary, configure `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and
`CLOUDINARY_API_SECRET` together; partial Cloudinary configuration is rejected.

## Run services separately

This workflow requires Python 3.12+, `uv`, Node.js, and npm. Use a dedicated
development database and vector store. When running processes on the host rather
than in Compose, set database and vector-store hostnames to addresses reachable
from the host (for example, `localhost`).

For local Google OAuth, configure these values and register the exact callback
URL with the Google OAuth client:

```text
FRONTEND_URL=http://localhost:3000
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
COOKIE_SECURE=false
COOKIE_SAMESITE=lax
```

Start the API:

```powershell
uv sync --group dev
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn main:app --host 127.0.0.1 --port 8000
```

Start the worker in another terminal. It must load the same configuration as
the API:

```powershell
uv run --env-file .env python worker.py
```

Start the frontend in a third terminal:

```powershell
Set-Location ai-document-workspace
npm ci
$env:API_BASE_URL = "http://localhost:8000"
npm run dev -- --host 127.0.0.1 --port 3000
```

For local Compose frontend development, leave `API_BASE_URL` as `/api`; the Vite
development proxy forwards requests to the API container.

## Configuration and security

The root [`.env.example`](.env.example) lists backend and local-development
settings. It is a template, not a production configuration. Important settings
include:

- `DATABASE_URL`, `DATABASE_TYPE`, and `DATABASE_NAME` for PostgreSQL.
- `VECTOR_STORE_BACKEND` and the matching Chroma or Qdrant settings.
- Google OAuth client credentials and the exact `GOOGLE_REDIRECT_URI`.
- `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, and cookie settings.
- `BYOK_ENCRYPTION_KEY` for saved provider keys.
- Optional Cloudinary settings for persistent file storage.

Never commit `.env`, provider credentials, OAuth secrets, database passwords,
or deploy-hook URLs. In production, use HTTPS cookies and persistent file
storage; a container's local filesystem may be ephemeral.

Document text is untrusted input. Keep user ownership checks in API services
and retrieval filters, and do not allow retrieved content to override
application instructions.

## Deployment

The repository includes configuration for a Vercel frontend and separate API
and worker images. Backend image publishing and optional Render deployment are
handled by GitHub Actions. A deployment is only active when the corresponding
Vercel project settings, GitHub secrets/variables, and Render services are
configured.

### Vercel frontend

- Set the Vercel project root directory to `ai-document-workspace`.
- Set `API_BASE_URL=/api` for Production and Preview.
- [`ai-document-workspace/vercel.json`](ai-document-workspace/vercel.json)
  proxies API paths, including trailing-slash paths, to the Render API and
  marks API responses `private, no-store`. The remaining paths fall back to the
  Vite single-page application.
- Redeploy after changing `vercel.json`. Verify `/api/health` and protected
  API routes in the deployed environment; an API path must return JSON rather
  than the SPA's `index.html`.

### Render API and worker

The backend uses two images: `docspace-ai-api` and `docspace-ai-worker`. The API
image applies Alembic migrations before starting Uvicorn; the worker runs
`python worker.py`. Configure both services with the same database, vector
store, storage, and application settings. Configure `/health` for the API and
worker health checks.

For automated deployment, Backend CD requires these GitHub secrets:

- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`
- `RENDER_API_DEPLOY_HOOK_URL`
- `RENDER_WORKER_DEPLOY_HOOK_URL`

It also requires the repository variables `RENDER_API_URL` and
`RENDER_WORKER_URL`. Images are published after successful Backend CI. Render
deployment is skipped when its hooks or service URLs are not configured.

### Production OAuth

For a Vercel same-origin API proxy, set `API_BASE_URL=/api` in Vercel and set
the backend values to the actual frontend origin:

```text
FRONTEND_URL=https://<vercel-domain>
GOOGLE_REDIRECT_URI=https://<vercel-domain>/api/auth/google/callback
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
```

Register that exact callback URL in the Google OAuth client. Add the frontend
origin to `CORS_ALLOWED_ORIGINS` when needed. Do not send the callback directly
to the Render hostname when OAuth was started through the Vercel proxy; the
state cookie is associated with the frontend origin.

## Development checks

Install the repository's pre-commit hooks:

```powershell
uv tool install pre-commit
pre-commit install
```

Frontend hooks require dependencies installed with `npm ci` in
`ai-document-workspace`. Run all hooks manually with `pre-commit run --all-files`.

Backend checks:

```powershell
uv run python -m pytest
uv run ruff check app main.py worker.py tests
uv run ruff format --check app main.py worker.py tests
```

Frontend checks (from `ai-document-workspace`):

```powershell
npm run type-check
npm run lint
npm run build
```

The current GitHub workflows run backend lint/format and frontend type-check,
lint, and build. Test steps are currently commented out in CI; run tests
locally and do not treat them as CI-verified until the workflows enable them.

## Troubleshooting

### A document stays queued or processing

The API accepted the upload, but the worker may not be running or may use
different database, file-storage, or vector-store settings. Check worker
health/logs and the PostgreSQL ingestion-job state.

### A document is complete but cannot be retrieved

Confirm that the job completed, the worker indexed the current document
version, and the API and worker use the same vector-store configuration. Check
worker logs for extraction, embedding, or indexing errors.

### An API route returns HTML or `304`

Inspect the response content type, cache headers, response body, and Vercel
cache status. Protected document and conversation routes should reach FastAPI;
they should not return the frontend SPA HTML. A `304 Not Modified` by itself
does not prove that the API returned usable JSON.

### OAuth returns an invalid state error

Check that OAuth starts through the same Vercel origin used by the registered
`GOOGLE_REDIRECT_URI`, that the callback path is proxied to Render, and that
the callback URL is registered exactly in Google Cloud.

## Project documentation

- [`prompt.md`](prompt.md) — context and operating guidance for AI coding
  assistants.
- [`app/rag/README.md`](app/rag/README.md) — ingestion, retrieval, generation,
  vector-store details, and key RAG modules.
