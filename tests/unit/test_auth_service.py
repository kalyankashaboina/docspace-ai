import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.auth import AuthService


def test_login_links_verified_google_account_to_existing_email() -> None:
    user = SimpleNamespace(google_id=None)
    repo = MagicMock()
    repo.get_user_by_google_id = AsyncMock(return_value=None)
    repo.get_user_by_email = AsyncMock(return_value=user)
    repo.link_google_user = AsyncMock(return_value=user)
    service = AuthService(repo)
    db = MagicMock()

    result = asyncio.run(
        service.login_with_google(
            db,
            {
                "sub": "google-user-id",
                "email": "user@example.com",
                "email_verified": True,
            },
        )
    )

    assert result is user
    repo.link_google_user.assert_awaited_once_with(
        db=db,
        user=user,
        google_id="google-user-id",
    )


def test_login_rejects_unverified_google_email() -> None:
    repo = MagicMock()
    service = AuthService(repo)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            service.login_with_google(
                MagicMock(),
                {
                    "sub": "google-user-id",
                    "email": "user@example.com",
                    "email_verified": False,
                },
            )
        )

    assert error.value.status_code == 401
    repo.get_user_by_google_id.assert_not_called()


def test_login_rejects_email_linked_to_different_google_account() -> None:
    repo = MagicMock()
    repo.get_user_by_google_id = AsyncMock(return_value=None)
    repo.get_user_by_email = AsyncMock(
        return_value=SimpleNamespace(google_id="another-google-id")
    )
    service = AuthService(repo)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            service.login_with_google(
                MagicMock(),
                {
                    "sub": "google-user-id",
                    "email": "user@example.com",
                    "email_verified": True,
                },
            )
        )

    assert error.value.status_code == 409
    repo.link_google_user.assert_not_called()
