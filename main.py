import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config.database import database
from app.config.settings import settings
from app.exceptions.chat_app_exceptions import AppException
from app.middleware.logging_middleware import logger_middleware
from app.rag.store import vector_database
from app.routers.auth import router as auth
from app.routers.conversation import router as conversation_router
from app.routers.document import router as document_router
from app.routers.message import router as message_router
from app.routers.user import router as user_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        await database.connect()
        await vector_database.connect()
        yield
    finally:
        await database.close()


app = FastAPI(
    lifespan=lifespan,
    docs_url="/docs",
)


def get_allowed_origins() -> list[str]:
    """Resolve explicit browser origins without enabling credentialed wildcards."""

    configured_origins = settings.cors_allowed_origins.strip()
    if configured_origins.startswith("["):
        parsed_origins = json.loads(configured_origins)
        if not isinstance(parsed_origins, list) or not all(
            isinstance(origin, str) for origin in parsed_origins
        ):
            raise ValueError("CORS_ALLOWED_ORIGINS must contain a list of strings.")
        extra_origins = parsed_origins
    else:
        extra_origins = configured_origins.split(",") if configured_origins else []

    allowed_origins = {
        origin.strip().rstrip("/")
        for origin in [settings.frontend_url, *extra_origins]
        if origin.strip()
    }

    if (settings.environment or "development").lower() not in {
        "production",
        "prod",
    }:
        allowed_origins.add("http://localhost:3000")

    if "*" in allowed_origins:
        raise ValueError("CORS_ALLOWED_ORIGINS cannot include a wildcard.")

    return sorted(allowed_origins)


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.middleware("http")(logger_middleware)


app.include_router(user_router)
app.include_router(conversation_router)
app.include_router(message_router)
app.include_router(auth)
app.include_router(document_router)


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
async def health_api(response: Response) -> dict[str, str]:
    res = await database.db_health()

    if res:
        try:
            await vector_database.health_check()
        except ConnectionError:
            response.status_code = 503
            return {
                "message": "Vector database unhealthy",
                "status": "error",
                "version": settings.app_version,
            }
        return {
            "message": "Database and vector store healthy",
            "status": "ok",
            "version": settings.app_version,
        }

    response.status_code = 503
    return {
        "message": "Database unhealthy",
        "status": "error",
        "version": settings.app_version,
    }
