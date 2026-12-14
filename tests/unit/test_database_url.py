import pytest

from app.config.database import build_database_url


def test_build_database_url_accepts_managed_postgresql_url() -> None:
    database_url = build_database_url(
        "postgresql://user:password@db.example:5432/rag"
        "?sslmode=require&channel_binding=require",
        "fallback",
    )

    assert database_url.drivername == "postgresql+asyncpg"
    assert database_url.database == "rag"
    assert database_url.query == {"ssl": "require"}


def test_build_database_url_uses_database_name_when_path_is_missing() -> None:
    database_url = build_database_url(
        "postgresql+asyncpg://user:password@db.example:5432",
        "rag",
    )

    assert database_url.database == "rag"


def test_build_database_url_rejects_non_postgresql_scheme() -> None:
    with pytest.raises(ValueError, match="PostgreSQL"):
        build_database_url("sqlite:///rag.db", "rag")
