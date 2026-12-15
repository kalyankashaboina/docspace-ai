# DocSpace AI

DocSpace AI is a document workspace for asking grounded questions about your
files. It combines a React and TypeScript frontend, a FastAPI backend, and a
separate background worker that indexes uploaded documents for retrieval.

## Features

- Google OAuth sign-in and private document workspaces.
- Upload PDF, Word, text, spreadsheet, and presentation files (up to 20 MB).
- Background ingestion with visible queued, processing, ready, and failed states.
- Retrieval-augmented chat with streamed answers and document citations.
- Bring-your-own-key model configuration for Azure OpenAI, OpenAI, xAI/Grok,
  Groq, Google Gemini, and Anthropic/Claude.
- Chroma or Qdrant vector storage, with local filesystem or Cloudinary file
  storage.

## Architecture

```text
Browser (React + TypeScript)
            |
            v
       FastAPI API ---------------- PostgreSQL
         |     |                    users, chats,
         |     |                    documents, jobs
         |     |
         |     +------------------ File storage
         |
         +------------------------ LLM provider
         |
         +------------------------ Vector store
                                      Chroma / Qdrant
                                           ^
                                           |
                               Ingestion worker
                          load -> chunk -> embed -> index
```

The API stores an uploaded file and queues an ingestion job in PostgreSQL. The
worker is a separate process: it reads queued jobs, extracts and chunks the
document, creates embeddings, and writes searchable vectors to the configured
vector store. The API and worker must use the same database, file-storage, and
vector-store configuration.

## Quick start with Docker Compose

### Requirements

- Docker Desktop with Docker Compose.
- A Google OAuth client for sign-in.
- An LLM provider configuration for chat.

### Configure and start

1. Copy `.env.example` to `.env`.
2. Set the required values for authentication and your chosen model provider.
   Set `BYOK_ENCRYPTION_KEY` if users will save provider credentials. Keep
   secrets out of source control.
3. Start the stack:

   ```powershell
   docker compose up --build
   ```

The Compose stack starts PostgreSQL, the API, the ingestion worker, the
frontend, Chroma, and Qdrant. The API container runs database migrations before
starting.

| Service         | Local URL                      |
| --------------- | ------------------------------ |
| Web application | <http://localhost:3000>        |
| API             | <http://localhost:8000>        |
| API health      | <http://localhost:8000/health> |
| OpenAPI docs    | <http://localhost:8000/docs>   |

Chroma is the default vector-store backend. To use Qdrant, set
`VECTOR_STORE_BACKEND=qdrant` and configure the Qdrant connection values in
`.env`. Within Compose, use service names such as `db`, `chroma`, and `qdrant`
as hostnames.

Uploaded files are stored on the local filesystem by default. To use
Cloudinary, configure all three values: `CLOUDINARY_CLOUD_NAME`,
`CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`. Partial Cloudinary
configuration is rejected rather than silently falling back to local storage.

## Local development

Use a dedicated development database and vector store. If the API and worker
connect to hosted services, verify that you intend to run migrations and process
queued jobs against those services. Both processes must load the same root
`.env` file.

For local Google OAuth, configure:

- `FRONTEND_URL=http://localhost:3000`
- `GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback`
- Local frontend origins in `CORS_ALLOWED_ORIGINS`
- `COOKIE_SECURE=false` and `COOKIE_SAMESITE=lax`

Register the exact callback URL with the Google OAuth client.

### 1. Start the API

Requires Python 3.12 or newer and `uv`.

```powershell
uv sync --group dev
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn main:app --host 127.0.0.1 --port 8000
```

Run migrations only against a database where schema changes are intended.

### 2. Start the ingestion worker

The API only queues jobs; it does not ingest documents itself. Start the worker
in a second terminal so uploaded documents move from queued to indexed:

```powershell
uv run --env-file .env python worker.py
```

### 3. Start the frontend

Requires Node.js and npm.

```powershell
Set-Location ai-document-workspace
npm ci
$env:API_BASE_URL = "http://localhost:8000"
npm run dev -- --host 127.0.0.1 --port 3000
```

Open <http://localhost:3000>. For local Compose development, the default
`/api` frontend URL uses the Vite proxy to reach the API container.

## Model credentials and privacy

Users can configure Azure OpenAI, OpenAI, xAI/Grok, Groq, Google Gemini, or
Anthropic/Claude as their model provider. Credentials are tested against the
selected provider before being encrypted and saved. Failed connection checks do
not save the submitted key, and saved keys are never returned to the frontend.
Chat uses the user's configured provider; configure `BYOK_ENCRYPTION_KEY` to
enable saved credentials.

## Deployment

The repository supports frontend deployment to Vercel and backend image
publishing to Docker Hub, with optional backend deployment to Render:

1. Deploy the frontend from `ai-document-workspace` on Vercel. Set the
   `API_BASE_URL` project environment variable to `/api` for Production and
   Preview builds. The frontend environment template is in
   `ai-document-workspace/.env.example`; `vercel.json` reverse-proxies `/api/*`
   to `https://docspace-ai-api.onrender.com` and routes other paths to the Vite
   app.
2. GitHub Actions runs separate backend and frontend workflows on matching
   changes. Backend CI currently checks Ruff linting and formatting; frontend
   CI checks types, lint, and the production build.
3. After Backend CI succeeds for a push to `main`, Backend CD builds separate
   API and worker images and publishes them to Docker Hub with `latest` and
   commit-SHA tags. Backend CD is triggered by Backend CI and does not wait for
   the separate Frontend CI workflow.
4. If the Render deploy hooks and service URLs are configured, Backend CD
   deploys and verifies the API and worker. If Render configuration is absent,
   it skips Render deployment while still publishing both images.

### One-time deployment setup

1. Create Docker Hub repositories named `docspace-ai-api` and
   `docspace-ai-worker`. If they are private, configure Docker Hub pull
   credentials in Render.
2. Create an image-backed Render API service using
   `docker.io/<DOCKERHUB_USERNAME>/docspace-ai-api:latest`. Use `/health` as its
   health-check path. The image runs Alembic migrations before starting
   Uvicorn on Render's `PORT`.
3. Create an image-backed Render worker service using
   `docker.io/<DOCKERHUB_USERNAME>/docspace-ai-worker:latest`. Set its command
   to `python worker.py` and its health-check path to `/health`. Deploy and
   verify the API before starting the worker.
4. Configure both Render services with the required backend environment values
   from `.env.example`.
5. Add these GitHub repository secrets:
   `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `RENDER_API_DEPLOY_HOOK_URL`, and
   `RENDER_WORKER_DEPLOY_HOOK_URL`.
6. Add the repository variables `RENDER_API_URL` and `RENDER_WORKER_URL`.

### Production configuration

- Use deployed PostgreSQL and vector-store endpoints.
- Use Cloudinary or a persistent disk for uploaded files; Render's default
  filesystem is ephemeral.
- Set `FRONTEND_URL` to the Vercel origin. Because API calls use the Vercel
  same-origin proxy, set `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax`.
- Set `CORS_ALLOWED_ORIGINS` to the production frontend origin and any
  explicitly trusted preview origins.
- Register
  `https://<vercel-host>/api/auth/google/callback` as `GOOGLE_REDIRECT_URI` and
  in the Google OAuth client. The callback must use the Vercel proxy origin so
  the authentication cookies are set for the frontend domain.
- Never commit production credentials, OAuth secrets, or deploy-hook URLs.

## Troubleshooting

### A document remains queued

The API accepted the upload, but the worker may not be running or may be
connected to a different `DATABASE_URL`. Check worker health and logs, and
confirm that the API and worker use the same environment.

### A document fails to index

Check the worker logs for the failed ingestion stage and verify that the
configured embedding model and vector store are reachable.

### The API cannot reach the vector store

Check `VECTOR_STORE_BACKEND` and the matching Chroma or Qdrant connection
settings. The API health endpoint reports the configured vector-store
connectivity.

## Development checks

Install and enable the repository's pre-commit hooks:

```powershell
uv tool install pre-commit
pre-commit install
```

Frontend hooks require dependencies installed with `npm ci` in
`ai-document-workspace`. To run all hooks manually, use `pre-commit run --all-files`.

```powershell
uv run python -m pytest
uv run ruff check app tests main.py worker.py
Set-Location ai-document-workspace
npm run type-check
npm run lint
npm run build
```

For ingestion internals and vector-store details, see the
[RAG developer guide](app/rag/README.md).
