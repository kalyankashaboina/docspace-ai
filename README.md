# AI Chatbot

A full-stack chat application with Google sign-in, a FastAPI backend, PostgreSQL
persistence, and a retrieval-augmented generation (RAG) pipeline for uploaded
documents. The repository includes a browser-based frontend and a Compose stack
for local development.

> **Project status:** this repository is configured as a development application.
> Review authentication, cookie security, secrets, observability, upload limits,
> and service hardening before exposing it to the public internet.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Quick start with Compose](#quick-start-with-compose)
- [Configuration](#configuration)
- [Using the application](#using-the-application)
- [API overview](#api-overview)
- [Useful Compose commands](#useful-compose-commands)
- [Local development without Compose](#local-development-without-compose)
- [Tests and code quality](#tests-and-code-quality)
- [Troubleshooting](#troubleshooting)
- [RAG developer guide](app/rag/README.md)

## Features

- Google OAuth sign-in and authenticated, user-owned conversations.
- Conversation and message persistence in PostgreSQL.
- PDF, DOCX, XLSX, TXT, Markdown, CSV, and LOG file uploads.
- Background document ingestion: text extraction, chunking, embedding, and
  indexing in ChromaDB.
- User-scoped vector retrieval and answer generation through Azure OpenAI.
- A browser UI served by Nginx.
- Alembic migrations run automatically when the backend container starts.

Image uploads are not supported: image OCR is not implemented. URL and plain
text loaders exist in the RAG package, but the current public document API
accepts uploaded files rather than URLs or raw text.

## Architecture

```text
Browser (Nginx :3000)
        │ HTTP / SSE, cookie authentication
        ▼
FastAPI (:8000) ─────────────── Azure OpenAI
   │       │
   │       └── ingestion worker ── sentence-transformers embeddings
   │                                      │
   ▼                                      ▼
PostgreSQL (:5432)                    ChromaDB (:8001 host)
```

PostgreSQL stores users, conversations, messages, uploaded file data, and
ingestion jobs. ChromaDB stores document chunks and their embeddings. The
backend starts the ingestion worker as part of its application lifespan.

For the detailed RAG flow, supported file types, lifecycle, and limitations,
see the [RAG developer guide](app/rag/README.md).

## Requirements

- Podman with its Compose provider (`podman compose`).
- Google OAuth client credentials with the callback URL configured below.
- An Azure OpenAI resource, API key, deployment, and API version.
- Internet access on initial startup so the embedding model can be downloaded.

Docker Compose may also work if it is installed and configured, but the
commands below use `podman compose`, which is the configured Compose command
for this environment.

## Quick start with Compose

Run these commands from the repository root in PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and fill in the required values described in
[Configuration](#configuration). At minimum, provide real Google OAuth and
Azure OpenAI credentials and a long random JWT secret.

Build and start the stack:

```powershell
podman compose up --build
```

The first build can take a while. The backend applies database migrations
before starting FastAPI, and the embedding model may be downloaded the first
time the backend initializes.

Open:

| Service | URL | Purpose |
| --- | --- | --- |
| Frontend | <http://localhost:3000> | Chat and document UI |
| API | <http://localhost:8000> | FastAPI application |
| Swagger UI | <http://localhost:8000/docs> | Interactive API reference |
| ChromaDB | <http://localhost:8001> | Vector database host port |
| pgAdmin | <http://localhost:5050> | PostgreSQL administration UI; Compose defaults are `admin@example.com` / `admin123` |

The optional ChromaDB browser UI is disabled by default. To start it explicitly,
run `podman compose --profile debug up --build`; it is available at
<http://localhost:8090>. If pulling its GHCR image returns `403 Forbidden`,
the core application can still run without enabling this profile.

The database and ChromaDB data are stored in named Compose volumes and survive
container restarts. The pgAdmin defaults are for local development only; change
them before exposing the service to a network you do not fully trust.

## Configuration

Copy [`.env.example`](.env.example) to `.env`. Do not commit `.env` or put real
credentials in `.env.example`.

### Required application settings

| Variable | Example / guidance |
| --- | --- |
| `ENVIRONMENT` | `development` |
| `DATABASE_TYPE` | `postgresql` |
| `DATABASE_NAME` | `test`; also used as the database name in the connection URL |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:change-this-password@db:5432` in Compose; **omit the database name** because the backend appends `DATABASE_NAME` |
| `POSTGRES_USER` | Must match the database username in `DATABASE_URL` |
| `POSTGRES_PASSWORD` | Must match the database password in `DATABASE_URL` |
| `CHROMA_HOST` | `chromadb` inside Compose; use `localhost` for a local backend |
| `CHROMA_PORT` | `8000` inside the Compose network; use `8001` from the host |
| `GOOGLE_CLIENT_ID` | OAuth client ID from Google Cloud |
| `GOOGLE_CLIENT_SECRET` | OAuth client secret from Google Cloud |
| `GOOGLE_REDIRECT_URI` | `http://localhost:8000/auth/google/callback` |
| `JWT_SECRET` | Long, random secret used to sign the application token |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI resource endpoint, e.g. `https://<resource>.openai.azure.com/` |
| `AZURE_OPENAI_API_KEY` | Secret key for the Azure OpenAI resource |
| `AZURE_OPENAI_DEPLOYMENT` | Name of the deployed chat model |
| `AZURE_OPENAI_API_VERSION` | API version enabled for the Azure resource |
| `SMTP_HOST` | SMTP server hostname |
| `SMTP_PORT` | SMTP server port, commonly `587` |
| `SMTP_USERNAME` | SMTP account username |
| `SMTP_PASSWORD` | SMTP account password |
| `SMTP_FROM_EMAIL` | Sender address used by email features |

### Optional application settings

| Variable | Default | Notes |
| --- | --- | --- |
| `JWT_ALGORITHM` | `HS256` | Signing algorithm |
| `JWT_EXPIRE_MINUTES` | `10080` | Token lifetime |
| `COOKIE_NAME` | `access_token` | Authentication cookie name |
| `COOKIE_SECURE` | `false` | Set to `true` when served over HTTPS |
| `COOKIE_HTTPONLY` | `true` | Prevent JavaScript access to the auth cookie |
| `COOKIE_SAMESITE` | `lax` | Allowed values: `lax`, `strict`, `none` |
| `FRONTEND_URL` | `http://localhost:3000` | OAuth callback destination |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformers model identifier |
| `CHROMA_COLLECTION_NAME` | `documents` | Chroma collection used by this app |

### Google OAuth setup

In Google Cloud Console, create an OAuth client for a web application and
configure:

- **Authorized redirect URI:** `http://localhost:8000/auth/google/callback`
- **Authorized JavaScript origin:** `http://localhost:3000`

Set the resulting client ID and secret in `.env`. For non-local environments,
update the redirect URI, frontend URL, cookie settings, and OAuth origins to
match the deployed HTTPS domains.

### Compose networking notes

Values differ depending on where a process runs:

- The backend container reaches PostgreSQL using host `db` and ChromaDB using
  host `chromadb`.
- Programs running on the host reach PostgreSQL at `localhost:5432` and
  ChromaDB at `localhost:8001`.
- The backend constructs its PostgreSQL database URL by adding
  `/<DATABASE_NAME>` to `DATABASE_URL`.
- The Compose backend mounts the repository at `/app`, so Pydantic Settings
  reads the project `.env` file from that mounted directory. The Compose
  service also explicitly passes several environment variables to the
  container; existing process environment values take precedence over values
  read from `.env`.

## Using the application

1. Start the Compose stack and open <http://localhost:3000>.
2. Sign in with the configured Google account.
3. Upload a supported file from the document UI.
4. The API saves the upload and queues an ingestion job. The background worker
   extracts text, splits it into chunks, creates embeddings, and indexes those
   chunks.
5. Ask questions in a conversation. The backend searches chunks belonging to
   the authenticated user and passes the retrieved context to Azure OpenAI.

Uploads are accepted before ingestion finishes. The current API does not expose
an ingestion-job status endpoint; inspect backend logs and the database when
diagnosing a queued or failed job.

The streaming endpoint sends Server-Sent Events (`start`, `token`, `done`, or
`error`). The current Azure provider generates the complete answer before the
backend emits it in word-sized `token` events; model generation is not streamed
token-by-token.

## API overview

Authentication requirements are endpoint-specific; protected conversation,
message, and document routes require the signed-in user's cookie. The
interactive API reference at `/docs` is the authoritative source for request
and response schemas.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/auth/google` | Begin Google OAuth sign-in |
| `GET` | `/auth/google/callback` | Complete OAuth sign-in |
| `GET` | `/auth/me` | Get the signed-in user |
| `POST` | `/auth/logout` | Clear the authentication cookie |
| `POST` | `/user/` | Create a user |
| `POST` | `/conversations/` | Create a conversation |
| `GET` | `/conversations/` | List the signed-in user's conversations |
| `GET` | `/conversations/{conversation_id}` | Get a conversation and its messages |
| `DELETE` | `/conversations/{conversation_id}` | Delete a conversation |
| `POST` | `/conversations/{conversation_id}/messages/stream` | Send a question and receive an SSE RAG answer |
| `POST` | `/conversations/{conversation_id}/messages/` | Create a user message without generating an answer |
| `GET` | `/conversations/{conversation_id}/messages/` | List messages in a conversation |
| `POST` | `/documents/` | Upload a document and queue ingestion |
| `GET` | `/documents/` | List the signed-in user's documents |
| `GET` | `/documents/{document_id}` | Get document metadata |
| `PATCH` | `/documents/{document_id}` | Rename a document |
| `PUT` | `/documents/{document_id}/file` | Replace a document file and queue its new version |
| `POST` | `/documents/{document_id}/archive` | Archive a document and remove its vectors |
| `DELETE` | `/documents/{document_id}` | Delete a document |
| `GET` | `/health` | Check PostgreSQL connectivity |

The upload endpoints use `multipart/form-data`. The upload field is `file`; the
initial upload also accepts an optional `name` field.

## Repository layout

```text
app/
  auth/             OAuth helpers and state validation
  config/           Settings and database connection
  models/           SQLAlchemy models
  repositories/     Database queries
  routers/          FastAPI endpoints
  schemas/           Request and response schemas
  services/          Application business logic
  rag/               Loaders, ingestion, retrieval, embeddings, generation
  workers/           Background ingestion worker
alembic/             Database migrations
frontend/            Static browser application served by Nginx
tests/unit/          Unit tests
compose.yaml         Local development service stack
```

## Useful Compose commands

Run from the repository root:

```powershell
# Start/rebuild the stack in the foreground
podman compose up --build

# Start in the background
podman compose up --build -d

# Show running services
podman compose ps

# Follow backend logs (worker and API)
podman compose logs -f app

# Follow all service logs
podman compose logs -f

# Stop services but keep named volumes
podman compose down
```

To remove persistent database and vector-store data as well, use
`podman compose down -v`. **This permanently deletes the PostgreSQL, ChromaDB,
and pgAdmin volumes.**

## Local development without Compose

Compose is the supported, simplest development path. Running the backend
directly requires a reachable PostgreSQL database and ChromaDB instance, plus
all required `.env` settings. When the backend runs on the host, set
`DATABASE_URL` to use the host database name (for example `localhost`) and
`CHROMA_HOST=localhost`, `CHROMA_PORT=8001`.

With Python 3.11 or newer:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with host-accessible service addresses and real credentials.
alembic upgrade head
uvicorn main:app --reload
```

The web frontend is static content served by Nginx in Compose. For direct
frontend development, serve the `frontend` directory with a static HTTP server
on port `3000`; the frontend currently calls the API at
`http://localhost:8000`.

## Tests and code quality

With the project dependencies installed:

```powershell
python -m unittest discover -s tests\unit -p "test_*.py" -v
ruff check .
```

RAG unit tests mock infrastructure. To verify the live Azure OpenAI provider,
set `RUN_AZURE_OPENAI_INTEGRATION_TESTS=1` and run:

```powershell
$env:RUN_AZURE_OPENAI_INTEGRATION_TESTS = "1"
python -m unittest discover -s tests\integration -p "test_*.py" -v
```

This sends a real greeting request to the configured Azure OpenAI deployment
and requires valid Azure OpenAI settings in `.env`. It does not require
PostgreSQL or ChromaDB, and may incur API usage charges. Without the opt-in
environment variable, the integration test is skipped.

## Troubleshooting

### Backend exits during startup

Check that every required setting exists in `.env`. Inspect `podman compose
logs app`; the application applies Alembic migrations before starting Uvicorn.

### PostgreSQL connection fails

Confirm `db` is healthy with `podman compose ps`, and that `POSTGRES_USER`,
`POSTGRES_PASSWORD`, `DATABASE_NAME`, and the credentials in `DATABASE_URL`
agree. Within the backend container, the database host must be `db`, not
`localhost`. Do not append the database name to `DATABASE_URL`; the app adds it.

### ChromaDB connection fails

Allow ChromaDB to finish starting. Inside Compose, use `CHROMA_HOST=chromadb`
and `CHROMA_PORT=8000`. Port `8001` is only for connections from the host.

### Google sign-in fails

Verify Google client credentials, the exact callback URI
`http://localhost:8000/auth/google/callback`, and that `FRONTEND_URL` matches
the browser origin.

### Document uploads do not appear in answers

Check backend logs for ingestion errors. The worker runs in the backend process,
and ingestion can take time on first startup while the embedding model is
downloaded. Verify that the file is supported and contains extractable text.
Image OCR and scans without embedded text are not supported.

### Azure OpenAI errors

Verify the endpoint, API key, deployment name, and API version. The deployment
must be a chat model supported by the configured Azure OpenAI client.
