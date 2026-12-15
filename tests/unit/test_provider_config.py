import asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from pydantic import SecretStr, ValidationError

from app.config.settings import settings
from app.models.provider_config import UserProviderConfig
from app.models.user import User
from app.routers.auth import get_me
from app.routers.user import get_provider_config
from app.schemas.provider_config import ProviderConfigUpdate
from app.schemas.response import ResponseStatus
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


def test_provider_config_accepts_only_azure_resource_endpoints() -> None:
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
