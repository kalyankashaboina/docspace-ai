from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config.database import database
from app.config.settings import settings
from app.exceptions.chat_app_exceptions import AppException
from app.middleware.logging_middleware import logger_middleware
from app.routers.artifact import router as artifact_router
from app.routers.auth import router as auth
from app.routers.conversation import router as conversation_router
from app.routers.document import router as document_router
from app.routers.message import router as message_router
from app.routers.template import router as template_router
from app.routers.user import router as user_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await database.connect()

    try:
        yield
    finally:
        await database.close()


app = FastAPI(
    lifespan=lifespan,
    docs_url="/docs",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:3000",
    ],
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
app.include_router(artifact_router)
app.include_router(template_router)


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
