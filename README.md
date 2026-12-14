# AI Chatbot — Developer Guide

A full-stack AI chatbot application with:

* FastAPI backend
* PostgreSQL database
* ChromaDB vector database
* Background document ingestion worker
* RAG-based question answering
* Azure OpenAI
* Vanilla JavaScript frontend
* Docker Compose development environment
* pgAdmin for PostgreSQL administration
* ChromaDB UI for vector-store inspection

This README is the **project-level developer onboarding and runbook**.

For detailed RAG architecture and implementation, see:

`app/rag/README.md`

---

# 1. Project Overview

The application is composed of several independent services.

```text
                         ┌──────────────────────┐
                         │      Frontend        │
                         │   Vanilla JS / UI    │
                         │      Port 3000        │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │       FastAPI        │
                         │        API           │
                         │      Port 8000       │
                         └───────┬───────┬──────┘
                                 │       │
                    ┌────────────┘       └─────────────┐
                    ▼                                  ▼
          ┌──────────────────┐               ┌──────────────────┐
          │   PostgreSQL     │               │     ChromaDB     │
          │    Port 5432     │               │    Port 8001     │
          └────────┬─────────┘               └──────────────────┘
                   ▲
                   │
          ┌────────┴─────────┐
          │ Ingestion Worker │
          │  Separate Process│
          └──────────────────┘
```

The important architectural separation is:

```text
API process
    └── handles HTTP requests

Worker process
    └── handles background document ingestion
```

The worker is **not started by FastAPI**.

Both processes are managed independently by Docker Compose.

---

# 2. Main Components

| Component        | Purpose                         | Local Port |
| ---------------- | ------------------------------- | ---------: |
| FastAPI          | Backend REST/SSE API            |       8000 |
| Frontend         | Web application                 |       3000 |
| PostgreSQL       | Application database            |       5432 |
| ChromaDB         | Vector database                 |       8001 |
| ChromaDB UI      | Chroma development/debug UI     |       8090 |
| pgAdmin          | PostgreSQL development/debug UI |       5050 |
| Ingestion Worker | Background document processing  |          — |

---

# 3. Repository Structure

The project is organized roughly as follows:

```text
AI_chatbot/
│
├── app/
│   │
│   ├── api/
│   │   └── routers/
│   │
│   ├── core/
│   │
│   ├── db/
│   │
│   ├── models/
│   │
│   ├── repositories/
│   │
│   ├── schemas/
│   │
│   ├── services/
│   │
│   ├── rag/
│   │   ├── azure_openai.py
│   │   ├── chroma.py
│   │   ├── chunker.py
│   │   ├── embedder.py
│   │   ├── ingestion_pipeline.py
│   │   ├── service.py
│   │   ├── loaders/
│   │   ├── models/
│   │   └── README.md
│   │
│   └── workers/
│       └── ingestion_worker.py
│
├── alembic/
│
├── frontend/
│
├── tests/
│
├── main.py
├── worker.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env
├── .env.example
└── README.md
```

The exact directory structure may evolve, but the responsibility of each major area should remain clear.

---

# 4. Prerequisites

Before starting development, install:

## Required

* Git
* Docker
* Docker Compose
* A code editor such as VS Code

You do not need to install PostgreSQL or ChromaDB locally when using the provided Docker Compose setup.

The required infrastructure runs inside Docker containers.

---

# 5. Clone the Repository

Clone the project:

```bash
git clone <repository-url>
```

Move into the project directory:

```bash
cd AI_chatbot
```

If the repository uses a different directory name, use the actual cloned directory.

---

# 6. Environment Configuration

Create your local environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the required values.

Example:

```env
ENVIRONMENT=development

DATABASE_TYPE=postgresql
DATABASE_NAME=ai_chatbot
DATABASE_URL=postgresql://postgres:postgres@db:5432/ai_chatbot

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

AZURE_OPENAI_API_KEY=<your-api-key>
AZURE_OPENAI_ENDPOINT=<your-endpoint>
AZURE_OPENAI_API_VERSION=<your-api-version>
AZURE_OPENAI_DEPLOYMENT=<your-deployment>

CHROMA_HOST=chromadb
CHROMA_PORT=8000
```

Use the project's actual `.env.example` as the source of truth for the complete list of required variables.

Do not commit `.env` to Git.

---

# 7. Important Docker Networking Note

Inside Docker Compose, services communicate using their **service names**.

For example:

```text
PostgreSQL
db:5432

ChromaDB
chromadb:8000
```

Therefore, application containers should not use:

```text
localhost
```

to communicate with other containers.

For example:

```env
DATABASE_URL=postgresql://postgres:postgres@db:5432/ai_chatbot
```

not:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_chatbot
```

Similarly:

```env
CHROMA_HOST=chromadb
CHROMA_PORT=8000
```

Inside the Docker network.

From your host machine, ChromaDB is exposed as:

```text
localhost:8001
```

because Compose maps:

```text
8001:8000
```

---

# 8. Start the Complete Application

The normal development command is:

```bash
docker compose up --build
```

This starts the complete development environment.

The Compose stack includes:

```text
db
chromadb
chromadb-ui
pgadmin
app
worker
frontend
```

You normally do **not** need to start the worker manually.

The worker is already configured as a separate Compose service.

---

# 9. Start in Background Mode

To start everything in detached mode:

```bash
docker compose up --build -d
```

Check running services:

```bash
docker compose ps
```

View all logs:

```bash
docker compose logs -f
```

---

# 10. Backend

The FastAPI backend runs in the `app` container.

Container command:

```text
alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API is available at:

```text
http://localhost:8000
```

FastAPI Swagger documentation:

```text
http://localhost:8000/docs
```

ReDoc:

```text
http://localhost:8000/redoc
```

---

# 11. Backend Health Check

The application provides a health endpoint.

Open:

```text
http://localhost:8000/health
```

Or use:

```bash
curl http://localhost:8000/health
```

A successful response indicates that the API process is running.

---

# 12. Frontend

The frontend runs as a separate container.

It is available at:

```text
http://localhost:3000
```

The frontend depends on the backend service.

Normal startup is still:

```bash
docker compose up --build
```

There is no need to manually start the frontend when using Compose.

Chat messages are rendered as Markdown for both the user and assistant. The
renderer supports paragraphs, headings, bold and italic text (including
underscore emphasis), strikethrough, links, inline and fenced code, nested
ordered and unordered lists, task lists, blockquotes, horizontal rules, and
tables. HTML in message content is displayed
as text. Markdown links and bare HTTP, HTTPS, and `www.` URLs are clickable;
links are limited to HTTP, HTTPS, and mailto URLs.

Streamed assistant tokens and saved conversation history use the same renderer,
so formatting remains consistent while a response arrives and after the chat
is reopened. The frontend reads UTF-8 Server-Sent Events from the backend and
updates the assistant message as token events arrive.

---

# 13. PostgreSQL

PostgreSQL runs in the `db` container.

From the host machine:

```text
Host: localhost
Port: 5432
```

Inside the Docker network:

```text
Host: db
Port: 5432
```

Database credentials are configured through `.env`.

Example:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
DATABASE_NAME=ai_chatbot
```

---

# 14. Database Migrations

Database migrations are managed using Alembic.

The API container automatically runs:

```bash
alembic upgrade head
```

before starting Uvicorn.

Therefore, normal startup:

```bash
docker compose up --build
```

automatically applies pending migrations.

---

# 15. Run Migrations Manually

If you need to run migrations manually:

```bash
docker compose exec app alembic upgrade head
```

Check the current migration:

```bash
docker compose exec app alembic current
```

Show migration history:

```bash
docker compose exec app alembic history
```

---

# 16. Creating a Migration

After changing SQLAlchemy models:

```bash
docker compose exec app alembic revision --autogenerate -m "describe your change"
```

Review the generated migration carefully.

Then apply it:

```bash
docker compose exec app alembic upgrade head
```

Do not blindly trust autogenerated migrations.

Always inspect the migration before committing it.

---

# 17. Ingestion Worker

Document ingestion runs in a separate worker process.

The worker is defined in Docker Compose as:

```yaml
worker:
  ...
  command:
    [
      "python",
      "worker.py"
    ]
```

The worker starts automatically with:

```bash
docker compose up --build
```

Architecture:

```text
Document Upload
      │
      ▼
FastAPI
      │
      ▼
Create Ingestion Job
      │
      ▼
PostgreSQL
      │
      ▼
Ingestion Worker
      │
      ▼
Ingestion Pipeline
      │
      ▼
Vector Database
```

The API does not perform the long-running ingestion process itself.

---

# 18. Worker Logs

To view only worker logs:

```bash
docker compose logs -f worker
```

This is useful when debugging document ingestion.

Backend logs:

```bash
docker compose logs -f app
```

Frontend logs:

```bash
docker compose logs -f frontend
```

PostgreSQL logs:

```bash
docker compose logs -f db
```

ChromaDB logs:

```bash
docker compose logs -f chromadb
```

---

# 19. Restart the Worker

If the worker needs to be restarted:

```bash
docker compose restart worker
```

Or rebuild it:

```bash
docker compose up --build worker
```

Normally, you should not need to run:

```bash
python worker.py
```

directly during Docker-based development.

Use the Compose-managed worker instead.

---

# 20. Stop the Application

To stop all containers:

```bash
docker compose down
```

This stops the containers but keeps persistent Docker volumes.

---

# 21. Stop and Remove Volumes

To completely reset local persistent data:

```bash
docker compose down -v
```

This removes:

```text
postgres_data
chroma_data
pgadmin_data
```

This means you will lose local:

* PostgreSQL data
* ChromaDB data
* pgAdmin configuration

Use this command carefully.

---

# 22. Rebuild Containers

If dependencies or Docker configuration change:

```bash
docker compose build --no-cache
```

Then:

```bash
docker compose up
```

For normal code changes, a full rebuild is usually unnecessary because the source directory is mounted into the containers.

---

# 23. PostgreSQL — pgAdmin

pgAdmin is included for local development and debugging.

Open:

```text
http://localhost:5050
```

Default login:

```text
Email:
admin@example.com

Password:
admin123
```

These values come from the Compose configuration.

---

# 24. Connecting pgAdmin to PostgreSQL

When pgAdmin is running inside Docker, use the Docker service name.

Create a server connection using:

```text
Host:
db

Port:
5432

Username:
<POSTGRES_USER>

Password:
<POSTGRES_PASSWORD>

Database:
<DATABASE_NAME>
```

Do not use:

```text
localhost
```

for the PostgreSQL host from inside the pgAdmin container.

---

# 25. ChromaDB

ChromaDB is used as the application's vector database.

Inside Docker:

```text
chromadb:8000
```

From the host:

```text
http://localhost:8001
```

ChromaDB data is persisted in the Docker volume:

```text
chroma_data
```

---

# 26. ChromaDB UI

The project includes a ChromaDB UI for local development and debugging.

Open:

```text
http://localhost:8090
```

The UI connects to:

```text
http://chromadb:8000
```

This UI is intended for development/debugging rather than application functionality.

---

# 27. Application Data vs Vector Data

The project uses two different types of storage.

### PostgreSQL

Stores application/business data such as:

```text
users
document metadata and storage paths
document versions
ingestion jobs
messages
other relational data
```

Uploaded document files are stored under the Git-ignored `uploads/` directory,
shared by the API and ingestion worker. The worker reads the original file from
this directory when indexing it; document bytes are not written to PostgreSQL
for new uploads. This directory is anchored to the project root in
`app/config/constants.py`, so its location does not depend on the process
working directory. On startup, the worker moves older database-stored uploads
to this directory and clears their legacy database file data.

### ChromaDB

Stores vector-search data such as:

```text
document chunks
embeddings
chunk metadata
```

The two systems serve different purposes.

Do not treat ChromaDB as a replacement for PostgreSQL.

---

# 28. RAG Architecture

The detailed RAG implementation is documented separately.

Read:

```text
app/rag/README.md
```

At a high level:

```text
Document
   │
   ▼
Ingestion Job
   │
   ▼
Worker
   │
   ▼
Ingestion Pipeline
   │
   ├── Load
   ├── Chunk
   ├── Embed
   └── Store in ChromaDB


User Question
   │
   ▼
FastAPI
   │
   ▼
RAG Service
   │
   ├── Embed Query
   ├── Retrieve from ChromaDB
   └── Generate Answer
           │
           ▼
       Azure OpenAI
```

For implementation details, component responsibilities, chunking, embeddings, retrieval, streaming, loaders, metadata, and vector-store behavior, use:

```text
app/rag/README.md
```

---

# 29. Streaming Responses

The application supports streaming responses from the backend.

The backend uses Server-Sent Events (SSE) for streaming API responses.

High-level flow:

```text
Frontend
   │
   │ HTTP request
   ▼
FastAPI
   │
   ▼
RAG Service
   │
   ▼
Azure OpenAI
   │
   │ streamed tokens
   ▼
FastAPI SSE
   │
   ▼
Frontend
```

The detailed RAG streaming implementation is documented in:

```text
app/rag/README.md
```

---

# 30. API Development

API routes are located under:

```text
app/api/
```

Keep API responsibilities focused on:

* request handling
* validation
* calling application services
* returning responses

Avoid putting database or RAG implementation directly into routers.

---

# 31. Services

Application services contain business/application logic.

For example:

```text
DocumentService
MessageService
RAGService
```

Services should coordinate application behavior without unnecessarily duplicating infrastructure implementation.

Keep the architecture simple.

Do not introduce additional abstraction layers unless there is a concrete reason.

---

# 32. Repositories

Repositories handle database persistence.

They are located under:

```text
app/repositories/
```

Examples:

```text
DocumentRepository
IngestionJobRepository
```

Repositories should focus on database operations rather than HTTP or UI concerns.

---

# 33. Background Jobs

Document ingestion uses PostgreSQL-backed ingestion jobs.

The general job lifecycle is:

```text
QUEUED
   │
   ▼
PROCESSING
   │
   ├── COMPLETED
   │
   └── FAILED
```

The worker claims queued jobs and processes them independently of the API process.

Stale processing jobs can be recovered by the worker.

This allows ingestion to continue even though it is separated from the HTTP request lifecycle.

---

# 34. Testing

Run the test suite from the project environment.

If tests are configured inside Docker:

```bash
docker compose exec app pytest
```

For a specific test:

```bash
docker compose exec app pytest tests/path/to/test_file.py
```

For a specific test function:

```bash
docker compose exec app pytest tests/path/to/test_file.py::test_name
```

Use the project's existing test configuration as the source of truth.

---

# 35. Code Quality

Before opening a pull request:

1. Run tests.
2. Check imports.
3. Check formatting/linting if configured.
4. Review database migrations.
5. Verify Docker Compose startup.
6. Verify API health.
7. Verify worker startup.
8. Test document ingestion.
9. Test question answering.
10. Check logs for unexpected errors.

---

# 36. Useful Docker Commands

### List containers

```bash
docker compose ps
```

### Start

```bash
docker compose up
```

### Start and rebuild

```bash
docker compose up --build
```

### Start in background

```bash
docker compose up -d
```

### Stop

```bash
docker compose down
```

### Stop and remove volumes

```bash
docker compose down -v
```

### View all logs

```bash
docker compose logs -f
```

### View one service

```bash
docker compose logs -f app
```

### Restart one service

```bash
docker compose restart worker
```

### Open a shell in the API container

```bash
docker compose exec app sh
```

### Open a shell in the worker

```bash
docker compose exec worker sh
```

### Check running containers

```bash
docker ps
```

---

# 37. Development Workflow

A typical development workflow is:

## Step 1 — Pull the latest code

```bash
git pull
```

## Step 2 — Update environment if necessary

Check:

```text
.env.example
```

and update your local:

```text
.env
```

## Step 3 — Start the stack

```bash
docker compose up --build
```

## Step 4 — Verify services

Check:

```text
http://localhost:8000/health
http://localhost:8000/docs
http://localhost:3000
http://localhost:5050
http://localhost:8090
```

## Step 5 — Develop

Modify application code normally.

The API container uses:

```text
--reload
```

so FastAPI development changes are automatically reloaded.

## Step 6 — Check worker

Watch:

```bash
docker compose logs -f worker
```

when working on document ingestion.

## Step 7 — Run tests

```bash
docker compose exec app pytest
```

## Step 8 — Commit changes

```bash
git status
git add .
git commit -m "describe the change"
```

---

# 38. Git Workflow

Before starting work:

```bash
git pull
```

Create a feature branch:

```bash
git checkout -b feature/<feature-name>
```

Example:

```bash
git checkout -b feature/document-ingestion
```

After making changes:

```bash
git status
```

Review the changes:

```bash
git diff
```

Stage:

```bash
git add .
```

Commit:

```bash
git commit -m "Add document ingestion support"
```

Push:

```bash
git push -u origin feature/document-ingestion
```

---

# 39. What Should Not Be Committed

Do not commit local secrets or generated runtime data.

Typically, these should remain ignored:

```text
.env
__pycache__/
.pytest_cache/
.venv/
node_modules/
dist/
build/
```

Do not commit:

* API keys
* Azure credentials
* database passwords
* local Docker volume data
* generated temporary files
* personal development configuration

Use `.env.example` for documenting required environment variables without exposing secrets.

---

# 40. Troubleshooting

## API container is not starting

Check:

```bash
docker compose logs -f app
```

Common causes:

* invalid `.env`
* database unavailable
* migration failure
* missing Python dependency
* invalid application configuration

---

## Worker is not processing jobs

Check:

```bash
docker compose logs -f worker
```

Then verify:

```bash
docker compose ps
```

Make sure the worker is running.

Also verify that:

```text
db
chromadb
```

are healthy/available.

---

## Database connection error

Inside Docker, verify that the database host is:

```text
db
```

not:

```text
localhost
```

Check PostgreSQL:

```bash
docker compose logs -f db
```

Check the connection environment:

```text
DATABASE_URL
POSTGRES_USER
POSTGRES_PASSWORD
DATABASE_NAME
```

---

## ChromaDB connection error

Inside Docker, the application should connect to:

```text
chromadb:8000
```

From the host, ChromaDB is exposed at:

```text
localhost:8001
```

Check:

```bash
docker compose logs -f chromadb
```

---

## Worker starts but jobs remain queued

Check worker logs:

```bash
docker compose logs -f worker
```

Then inspect the ingestion job records in PostgreSQL.

Also verify that the worker can connect to:

```text
db
chromadb
```

and that the required environment variables are available to the worker.

---

## Frontend cannot reach backend

Verify the backend is running:

```text
http://localhost:8000/health
```

Then check:

```bash
docker compose logs -f frontend
```

Verify the frontend API configuration.

Remember that browser requests originate from the host/browser, while container-to-container requests use Docker service names.

---

## Migration problems

Check:

```bash
docker compose exec app alembic current
```

Then:

```bash
docker compose exec app alembic history
```

If the local database is disposable and you want a clean development environment:

```bash
docker compose down -v
docker compose up --build
```

Be aware that this deletes local PostgreSQL and ChromaDB data.

---

# 41. Fresh Local Reset

When you need a completely clean local environment:

```bash
docker compose down -v
```

Then:

```bash
docker compose up --build
```

This recreates:

```text
PostgreSQL
ChromaDB
pgAdmin
FastAPI
Worker
Frontend
```

with fresh persistent volumes.

Use this when debugging problems caused by stale local data.

---

# 42. Service URLs

After startup, the main development URLs are:

| Service     | URL                          |
| ----------- | ---------------------------- |
| Frontend    | http://localhost:3000        |
| FastAPI     | http://localhost:8000        |
| Swagger     | http://localhost:8000/docs   |
| ReDoc       | http://localhost:8000/redoc  |
| Health      | http://localhost:8000/health |
| ChromaDB    | http://localhost:8001        |
| ChromaDB UI | http://localhost:8090        |
| pgAdmin     | http://localhost:5050        |
| PostgreSQL  | localhost:5432               |

---

# 43. Docker Compose Architecture

The current Compose setup intentionally separates the application processes:

```text
docker compose
│
├── db
│   └── PostgreSQL
│
├── chromadb
│   └── Vector database
│
├── chromadb-ui
│   └── Chroma development UI
│
├── pgadmin
│   └── PostgreSQL development UI
│
├── app
│   └── FastAPI
│
├── worker
│   └── Ingestion Worker
│
└── frontend
    └── Web UI
```

The important distinction is:

```text
app
└── HTTP/API responsibilities

worker
└── background ingestion responsibilities
```

FastAPI does not start the worker.

Docker Compose manages both processes independently.

---

# 44. Adding a New Backend Feature

When adding a backend feature, first identify the responsibility.

A typical flow is:

```text
API Router
    │
    ▼
Application Service
    │
    ▼
Repository / RAG Component
    │
    ▼
Database / Vector Store / External Service
```

Keep each layer focused.

Avoid creating additional classes or abstraction layers just for the sake of abstraction.

Prefer the simplest structure that clearly expresses the responsibility.

---

# 45. Adding or Changing RAG Functionality

For RAG-related changes, first read:

```text
app/rag/README.md
```

That document contains the detailed RAG developer guide.

It covers:

* ingestion
* loaders
* chunking
* embeddings
* ChromaDB
* retrieval
* prompting
* source information
* streaming
* document versions
* metadata
* RAG component responsibilities
* extending the RAG system
* troubleshooting

Keep this root README focused on project-level development and operations.

---

# 46. Architecture Principles

The project follows a few simple principles.

### 1. Keep responsibilities clear

Each component should have one understandable purpose.

### 2. Keep API and worker processes separate

The API should not run long-running ingestion work.

### 3. Use PostgreSQL for application state

Application entities and ingestion jobs belong in PostgreSQL.

### 4. Use ChromaDB for vector search

Embeddings and searchable chunks belong in the vector store.

### 5. Keep RAG implementation inside `app/rag`

RAG-specific components should not be scattered throughout the project.

### 6. Avoid unnecessary abstraction

Do not introduce factories, containers, managers, wrappers, or additional service layers unless there is a concrete need.

### 7. Prefer explicit dependencies

It should be easy for a developer to understand where a component comes from and what it depends on.

### 8. Keep documentation close to the implementation

Project-level setup belongs here.

Detailed RAG documentation belongs in:

```text
app/rag/README.md
```

---

# 47. New Developer Quick Start

If you are joining the project for the first time:

### 1. Clone

```bash
git clone <repository-url>
cd AI_chatbot
```

### 2. Create environment file

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

### 3. Configure `.env`

Add the required database and Azure OpenAI settings.

### 4. Start everything

```bash
docker compose up --build
```

### 5. Open the application

```text
Frontend:
http://localhost:3000

API:
http://localhost:8000

Swagger:
http://localhost:8000/docs
```

### 6. Check infrastructure

```text
pgAdmin:
http://localhost:5050

ChromaDB UI:
http://localhost:8090
```

### 7. Check worker

```bash
docker compose logs -f worker
```

### 8. Run tests

```bash
docker compose exec app pytest
```

You are now ready to develop.

---

# 48. Further Documentation

For detailed RAG implementation and development guidance:

```text
app/rag/README.md
```

For database migrations:

```text
alembic/
```

For backend API implementation:

```text
app/api/
```

For database persistence:

```text
app/repositories/
```

For background processing:

```text
app/workers/
```

For frontend development:

```text
frontend/
```

---

# 49. Final Development Model

The project can be understood with this simple model:

```text
                    USER
                     │
                     ▼
                 FRONTEND
                     │
                     ▼
                  FASTAPI
                 /       \
                /         \
               ▼           ▼
          PostgreSQL     RAG Service
               ▲             │
               │             ▼
               │          ChromaDB
               │             │
               │             ▼
               │        Azure OpenAI
               │
               │
        Ingestion Jobs
               ▲
               │
          Ingestion Worker
               │
               ▼
       Ingestion Pipeline
```

Document ingestion:

```text
Upload
  ↓
API
  ↓
Ingestion Job
  ↓
PostgreSQL
  ↓
Worker
  ↓
Ingestion Pipeline
  ↓
ChromaDB
```

Question answering:

```text
Question
  ↓
API
  ↓
RAG Service
  ↓
ChromaDB
  ↓
Azure OpenAI
  ↓
Streaming Response
  ↓
Frontend
```

This separation keeps the system understandable:

```text
FastAPI  → HTTP/API
Worker   → background ingestion
Postgres → application state
Chroma   → vector search
RAG      → retrieval + generation
Frontend → user interface
```

---

# 50. Recommended First Steps for New Developers

After getting the project running:

1. Open the Swagger API:

   ```text
   http://localhost:8000/docs
   ```

2. Open the frontend:

   ```text
   http://localhost:3000
   ```

3. Upload a test document.

4. Watch the worker:

   ```bash
   docker compose logs -f worker
   ```

5. Inspect PostgreSQL using pgAdmin:

   ```text
   http://localhost:5050
   ```

6. Inspect vector data using ChromaDB UI:

   ```text
   http://localhost:8090
   ```

7. Ask a question through the application.

8. Read the detailed RAG guide:

   ```text
   app/rag/README.md
   ```

This gives a new developer a practical understanding of how the complete system works before they start modifying individual components.

---

# 51. Summary

The project uses a simple multi-service architecture:

```text
Frontend
   │
   ▼
FastAPI
   │
   ├──────────────► PostgreSQL
   │
   └──────────────► RAG
                       │
                       ├── ChromaDB
                       │
                       └── Azure OpenAI

Document Upload
   │
   ▼
PostgreSQL Job
   │
   ▼
Separate Worker
   │
   ▼
Ingestion Pipeline
   │
   ▼
ChromaDB
```

The complete local environment is managed by:

```bash
docker compose up --build
```

The API and worker are separate processes.

The root README documents **project setup and developer operations**.

The RAG README documents **RAG implementation and development**.

Keep both responsibilities separate so the documentation remains easy to navigate and maintain.
