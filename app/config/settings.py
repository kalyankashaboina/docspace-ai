from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config.constants import UPLOADS_DIR, VectorStoreBackend


class Settings(BaseSettings):
    app_version: str = "unknown"
    database_url: str
    database_type: str
    database_name: str

    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_from_email: str

    environment: str | None = None

    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    cookie_name: str = "access_token"
    refresh_cookie_name: str = "google_refresh_token"
    refresh_cookie_max_age_seconds: int = 60 * 60 * 24 * 180
    cookie_secure: bool = False
    cookie_httponly: bool = True
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    frontend_url: str = "http://localhost:3000"
    cors_allowed_origins: str = ""
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_deployment: str | None = None
    azure_openai_vision_deployment: str | None = None
    azure_openai_api_version: str = "2024-10-21"

    byok_encryption_key: str | None = None

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    fastembed_cache_path: str | None = None
    vector_store_backend: VectorStoreBackend = VectorStoreBackend.chroma
    qdrant_url: str | None = None
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333
    qdrant_api_key: str | None = None
    qdrant_collection_name: str = "documents"
    chroma_host: str = "chroma"
    chroma_port: int = 8000
    chroma_collection_name: str = "documents"
    uploads_dir: Path = UPLOADS_DIR
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# Pydantic Settings loads these values from .env/environment.
settings = Settings()  # type: ignore[call-arg]  # pyright: ignore[reportCallIssue]
