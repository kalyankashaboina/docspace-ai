import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse

from app.config.database import database
from app.config.settings import settings
from app.exceptions.chat_app_exceptions import AppException
from app.middleware.logging_middleware import logger_middleware
from app.rag.container import create_rag_container
from app.routers.auth import router as auth
from app.routers.conversation import router as conversation_router
from app.routers.document import router as document_router
from app.routers.message import router as message_router
from app.routers.user import router as user_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()

    worker_task: asyncio.Task[None] | None = None

    try:
        rag_container = create_rag_container(
            settings=settings,
        )
        app.state.rag = rag_container
        worker_task = asyncio.create_task(
            rag_container.ingestion_worker.run_forever(),
            name="rag-ingestion-worker",
        )

        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()

            try:
                await worker_task
            except asyncio.CancelledError:
                pass

        await database.close()


app = FastAPI(
    lifespan=lifespan,
    docs_url=None,
)

# CORS

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware

app.middleware("http")(logger_middleware)


# Routers

app.include_router(user_router)
app.include_router(conversation_router)
app.include_router(message_router)
app.include_router(auth)
app.include_router(document_router)


# ============================================================
# Swagger
# ============================================================


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui() -> HTMLResponse:
    openapi_url = app.openapi_url

    if openapi_url is None:
        raise RuntimeError("OpenAPI URL is not configured")

    swagger = get_swagger_ui_html(
        openapi_url=openapi_url,
        title=f"{app.title} - Swagger UI",
    )

    return HTMLResponse(
        content=bytes(swagger.body).decode("utf-8"),
    )


@app.exception_handler(AppException)
async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "message": exc.detail,
        },
    )


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "Welcome to Chat Application",
    }


@app.get("/health")
async def health_api() -> dict[str, str]:
    res = await database.db_health()

    if res:
        return {
            "message": "DB healthy",
            "status": "ok",
        }

    return {
        "message": "DB unhealthy",
        "status": "error",
    }
