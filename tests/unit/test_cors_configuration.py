import pytest

from app.config.settings import settings
from main import get_allowed_origins


def test_production_cors_uses_deployed_origins_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "frontend_url", "https://app.example/")
    monkeypatch.setattr(
        settings,
        "cors_allowed_origins",
        "https://app.example, https://admin.example/",
    )

    assert get_allowed_origins() == [
        "https://admin.example",
        "https://app.example",
    ]


def test_development_cors_keeps_local_frontend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "environment", "development")
    monkeypatch.setattr(settings, "frontend_url", "https://app.example")
    monkeypatch.setattr(settings, "cors_allowed_origins", "")

    assert get_allowed_origins() == [
        "http://localhost:3000",
        "https://app.example",
    ]


def test_cors_rejects_wildcard_with_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "cors_allowed_origins", "*")

    with pytest.raises(ValueError, match="wildcard"):
        get_allowed_origins()
