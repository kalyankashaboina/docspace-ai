import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import Request, Response

from app.auth.google import GOOGLE_TOKEN_ENDPOINT, refresh_google_token
from app.dependencies.auth import get_current_user
from app.exceptions.chat_app_exceptions import GoogleTokenError
from app.routers.auth import logout


class GoogleTokenRefreshTests(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_uses_google_oauth_token_endpoint(self) -> None:
        google_client = SimpleNamespace(
            refresh_token=AsyncMock(
                return_value={
                    "access_token": "new-access-token",
                    "expires_in": 3600,
                },
            ),
        )

        with patch(
            "app.auth.google.get_google_client",
            return_value=google_client,
        ):
            token = await refresh_google_token("google-refresh-token")

        self.assertEqual(token["access_token"], "new-access-token")
        google_client.refresh_token.assert_awaited_once_with(
            GOOGLE_TOKEN_ENDPOINT,
            refresh_token="google-refresh-token",
        )

    async def test_expired_access_token_is_refreshed_and_cookie_updated(
        self,
    ) -> None:
        request = Request(
            {
                "type": "http",
                "method": "GET",
                "path": "/auth/me",
                "headers": [
                    (
                        b"cookie",
                        b"access_token=expired; google_refresh_token=refresh",
                    ),
                ],
            },
        )
        response = Response()
        user = SimpleNamespace(id="user-id", name="User", email="user@example.com")

        with (
            patch(
                "app.dependencies.auth.get_google_userinfo",
                new_callable=AsyncMock,
                side_effect=[
                    GoogleTokenError(detail="expired"),
                    {"sub": "google-user-id"},
                ],
            ),
            patch(
                "app.dependencies.auth.refresh_google_token",
                new_callable=AsyncMock,
                return_value={
                    "access_token": "new-access-token",
                    "expires_in": 3600,
                },
            ) as refresh_google_token,
            patch(
                "app.dependencies.auth.AuthRepo.get_user_by_google_id",
                new_callable=AsyncMock,
                return_value=user,
            ),
        ):
            current_user = await get_current_user(request, response, db=object())

        self.assertIs(current_user, user)
        refresh_google_token.assert_awaited_once_with("refresh")
        set_cookies = response.headers.getlist("set-cookie")
        self.assertTrue(
            any(
                cookie.startswith("access_token=new-access-token")
                and "HttpOnly" in cookie
                and "Max-Age=3600" in cookie
                for cookie in set_cookies
            ),
        )
        self.assertTrue(
            any(
                cookie.startswith("google_refresh_token=refresh")
                and "HttpOnly" in cookie
                and "Max-Age=15552000" in cookie
                for cookie in set_cookies
            ),
        )

    async def test_valid_access_token_does_not_trigger_refresh(self) -> None:
        request = Request(
            {
                "type": "http",
                "method": "GET",
                "path": "/auth/me",
                "headers": [(b"cookie", b"access_token=valid")],
            },
        )
        response = Response()
        user = SimpleNamespace(id="user-id", name="User", email="user@example.com")

        with (
            patch(
                "app.dependencies.auth.get_google_userinfo",
                new_callable=AsyncMock,
                return_value={"sub": "google-user-id"},
            ),
            patch(
                "app.dependencies.auth.refresh_google_token",
                new_callable=AsyncMock,
            ) as refresh_google_token,
            patch(
                "app.dependencies.auth.AuthRepo.get_user_by_google_id",
                new_callable=AsyncMock,
                return_value=user,
            ),
        ):
            current_user = await get_current_user(request, response, db=object())

        self.assertIs(current_user, user)
        refresh_google_token.assert_not_awaited()
        self.assertNotIn("set-cookie", response.headers)

    async def test_logout_clears_access_and_refresh_cookies(self) -> None:
        response = await logout()

        set_cookies = response.headers.getlist("set-cookie")
        self.assertTrue(
            any(cookie.startswith("access_token=") for cookie in set_cookies),
        )
        self.assertTrue(
            any(cookie.startswith("google_refresh_token=") for cookie in set_cookies),
        )


if __name__ == "__main__":
    unittest.main()
