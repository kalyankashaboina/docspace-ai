import asyncio
from typing import Literal
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from pydantic import SecretStr, ValidationError

from app.config.settings import settings
from app.models.provider_config import UserProviderConfig
from app.models.user import User
from app.providers.llm.factory import create_provider_chat_model
from app.routers.auth import get_me
from app.routers.user import get_provider_config
from app.schemas.provider_config import ProviderConfigUpdate
from app.schemas.response import ResponseStatus
from app.services import provider_config as provider_config_module
from app.services.provider_config import (
    UserProviderConfigService,
    provider_config_response,
)
from app.utils import decrypt_api_key, encrypt_api_key


def test_api_key_is_encrypted_and_bound_to_user(monkeypatch) -> None:
    user_id = uuid4()
    other_user_id = uuid4()
    monkeypatch.setattr(
        settings,
        "byok_encryption_key",
        Fernet.generate_key().decode("ascii"),
    )

    encrypted_api_key = encrypt_api_key("user-secret-key", user_id)

    assert encrypted_api_key != "user-secret-key"
    assert decrypt_api_key(encrypted_api_key, user_id) == "user-secret-key"
    with pytest.raises(HTTPException, match="not valid for this user"):
        decrypt_api_key(encrypted_api_key, other_user_id)


def test_api_key_encryption_requires_a_server_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "byok_encryption_key", None)

    with pytest.raises(HTTPException, match="not configured"):
        encrypt_api_key("user-secret-key", uuid4())


def test_provider_config_accepts_azure_resource_endpoints() -> None:
    config = ProviderConfigUpdate(
        provider="azure-openai",
        deployment_name="chat-deployment",
        endpoint="https://example.openai.azure.com/",
        api_version="2024-10-21",
        api_key=SecretStr("user-secret-key"),
    )

    assert config.endpoint == "https://example.openai.azure.com"
    assert config.api_key is not None
    assert config.api_key.get_secret_value() == "user-secret-key"

    with pytest.raises(ValidationError):
        ProviderConfigUpdate(
            provider="azure-openai",
            deployment_name="chat-deployment",
            endpoint="https://127.0.0.1",
            api_version="2024-10-21",
            api_key=SecretStr("user-secret-key"),
        )


@pytest.mark.parametrize(
    ("provider", "endpoint", "model_name"),
    [
        ("openai", "https://api.openai.com/v1", "gpt-4o-mini"),
        ("grok", "https://api.x.ai/v1", "grok-4.7"),
        ("groq", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
        (
            "gemini",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
            "gemini-4-hydrogen",
        ),
        ("anthropic", "https://api.anthropic.com/v1", "claude-sonnet-5-5"),
    ],
)
def test_provider_config_accepts_supported_endpoints(
    provider: Literal["openai", "grok", "groq", "gemini", "anthropic"],
    endpoint: str,
    model_name: str,
) -> None:
    config = ProviderConfigUpdate(
        provider=provider,
        deployment_name=model_name,
        endpoint=endpoint,
        api_key=SecretStr("provider-secret"),
    )

    assert config.endpoint == endpoint.rstrip("/")
    assert config.api_version == ""


@pytest.mark.parametrize(
    ("provider", "endpoint"),
    [
        ("openai", "https://api.openai.com.attacker.example/v1"),
        ("grok", "https://api.x.ai.attacker.example/v1"),
        ("groq", "https://api.groq.com.attacker.example/openai/v1"),
        (
            "gemini",
            "https://generativelanguage.googleapis.com.attacker.example/v1beta/openai",
        ),
        ("anthropic", "https://api.anthropic.com.attacker.example/v1"),
    ],
)
def test_provider_rejects_untrusted_endpoint(
    provider: Literal["openai", "grok", "groq", "gemini", "anthropic"],
    endpoint: str,
) -> None:
    with pytest.raises(ValidationError):
        ProviderConfigUpdate(
            provider=provider,
            deployment_name="model-id",
            endpoint=endpoint,
            api_key=SecretStr("provider-secret"),
        )


@pytest.mark.parametrize(
    ("provider", "model_name", "endpoint"),
    [
        ("openai", "gpt-4o-mini", "https://api.openai.com/v1"),
        ("grok", "grok-4.7", "https://api.x.ai/v1"),
        ("groq", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
        (
            "gemini",
            "gemini-4-hydrogen",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
        ),
        ("anthropic", "claude-sonnet-5-5", "https://api.anthropic.com/v1"),
    ],
)
def test_provider_chat_model_uses_provider_sdk_and_endpoint(
    provider: Literal["openai", "grok", "groq", "gemini", "anthropic"],
    model_name: str,
    endpoint: str,
) -> None:
    model = create_provider_chat_model(
        provider,
        model_name,
        api_key="provider-secret",
        endpoint=endpoint,
        api_version="",
    )

    if provider == "anthropic":
        assert isinstance(model, ChatAnthropic)
        assert model.model == model_name
    else:
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == model_name
        assert str(model.openai_api_base).rstrip("/") == endpoint.rstrip("/")


def test_switching_provider_requires_a_new_api_key() -> None:
    user_id = uuid4()
    repo = MagicMock()
    repo.get_by_user_id = AsyncMock(
        return_value=UserProviderConfig(
            user_id=user_id,
            provider="azure-openai",
            deployment_name="azure-deployment",
            endpoint="https://example.openai.azure.com",
            api_version="2024-10-21",
            encrypted_api_key="existing-ciphertext",
        )
    )
    service = UserProviderConfigService(repo)
    payload = ProviderConfigUpdate(
        provider="grok",
        deployment_name="grok-4.7",
        endpoint="https://api.x.ai/v1",
    )

    with pytest.raises(HTTPException, match="when switching providers"):
        asyncio.run(service.save(MagicMock(), user_id, payload))


def test_provider_config_response_never_contains_the_encrypted_key() -> None:
    response = provider_config_response(
        UserProviderConfig(
            user_id=uuid4(),
            provider="azure-openai",
            deployment_name="chat-deployment",
            endpoint="https://example.openai.azure.com",
            api_version="2024-10-21",
            encrypted_api_key="ciphertext",
        )
    )

    assert response == {
        "provider": "azure-openai",
        "deployment_name": "chat-deployment",
        "endpoint": "https://example.openai.azure.com",
        "api_version": "2024-10-21",
        "is_configured": True,
    }


def test_provider_config_response_is_null_when_not_configured() -> None:
    assert provider_config_response(None) is None


def test_get_provider_config_returns_null_for_unconfigured_user() -> None:
    user_id = uuid4()
    service = MagicMock()
    service.get = AsyncMock(return_value=None)

    response = asyncio.run(
        get_provider_config(
            db=MagicMock(),
            current_user=User(
                id=user_id,
                name="Test User",
                email="test@example.com",
            ),
            service=service,
        )
    )

    assert response.status is ResponseStatus.SUCCESS
    assert response.data is None


@pytest.mark.parametrize(
    ("provider_config", "expected_status"),
    [
        (None, False),
        (
            UserProviderConfig(
                user_id=uuid4(),
                provider="azure-openai",
                deployment_name="chat-deployment",
                endpoint="https://example.openai.azure.com",
                api_version="2024-10-21",
                encrypted_api_key="ciphertext",
            ),
            True,
        ),
    ],
)
def test_get_me_includes_byok_status(provider_config, expected_status: bool) -> None:
    user = User(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
    )
    service = MagicMock()
    service.get = AsyncMock(return_value=provider_config)

    response = asyncio.run(
        get_me(
            current_user=user,
            provider_service=service,
            db=MagicMock(),
        )
    )

    assert response["has_byok"] is expected_status


def test_saving_provider_config_stores_only_ciphertext(monkeypatch) -> None:
    user_id = uuid4()
    monkeypatch.setattr(
        settings,
        "byok_encryption_key",
        Fernet.generate_key().decode("ascii"),
    )
    verify_connection = AsyncMock()
    monkeypatch.setattr(
        provider_config_module, "verify_provider_connection", verify_connection
    )
    repo = MagicMock()
    repo.get_by_user_id = AsyncMock(return_value=None)
    repo.save = AsyncMock(
        return_value=UserProviderConfig(
            user_id=user_id,
            provider="azure-openai",
            deployment_name="chat-deployment",
            endpoint="https://example.openai.azure.com",
            api_version="2024-10-21",
            encrypted_api_key="ciphertext",
        )
    )
    service = UserProviderConfigService(repo)
    payload = ProviderConfigUpdate(
        provider="azure-openai",
        deployment_name="chat-deployment",
        endpoint="https://example.openai.azure.com",
        api_version="2024-10-21",
        api_key=SecretStr("user-secret-key"),
    )

    asyncio.run(service.save(MagicMock(), user_id, payload))

    encrypted_api_key = repo.save.await_args.kwargs["encrypted_api_key"]
    assert encrypted_api_key != "user-secret-key"
    assert decrypt_api_key(encrypted_api_key, user_id) == "user-secret-key"
    verify_connection.assert_awaited_once()


def test_failed_provider_verification_does_not_save_credentials(monkeypatch) -> None:
    user_id = uuid4()
    repo = MagicMock()
    repo.get_by_user_id = AsyncMock(return_value=None)
    repo.save = AsyncMock()
    verify_connection = AsyncMock(
        side_effect=HTTPException(
            status_code=422,
            detail="OpenAI rejected the API key.",
        )
    )
    encrypt_key = MagicMock(return_value="ciphertext")
    monkeypatch.setattr(
        provider_config_module,
        "verify_provider_connection",
        verify_connection,
    )
    monkeypatch.setattr(provider_config_module, "encrypt_api_key", encrypt_key)
    service = UserProviderConfigService(repo)
    payload = ProviderConfigUpdate(
        provider="openai",
        deployment_name="gpt-4o-mini",
        endpoint="https://api.openai.com/v1",
        api_key=SecretStr("invalid-api-key"),
    )

    with pytest.raises(HTTPException, match="rejected the API key"):
        asyncio.run(service.save(MagicMock(), user_id, payload))

    repo.save.assert_not_awaited()
    encrypt_key.assert_not_called()
