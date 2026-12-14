from typing import Any, cast

from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.httpx_client import AsyncOAuth2Client
from httpx import Response

from app.config.settings import settings
from app.exceptions.chat_app_exceptions import (
    GoogleTokenError,
    GoogleUserInfoError,
)

GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"

GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"

GOOGLE_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"


def google_access_token_max_age(token: dict[str, object]) -> int:
    expires_in = token.get("expires_in")
    if isinstance(expires_in, int) and expires_in > 0:
        return expires_in
    return 3600


def get_google_client() -> AsyncOAuth2Client:
    return AsyncOAuth2Client(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scope="openid email profile",
        redirect_uri=settings.google_redirect_uri,
    )


def create_google_authorization_url(
    state: str,
) -> str:
    google: Any = get_google_client()

    authorization_url, _ = google.create_authorization_url(
        GOOGLE_AUTHORIZATION_ENDPOINT,
        state=state,
        access_type="offline",
        prompt="consent select_account",
    )

    return str(authorization_url)


async def exchange_google_code(
    code: str,
) -> dict[str, object]:
    google: Any = get_google_client()

    token = await google.fetch_token(
        GOOGLE_TOKEN_ENDPOINT,
        code=code,
    )

    if not isinstance(token, dict):
        raise ValueError("Invalid Google token response")

    typed_token = cast(dict[str, object], token)
    return {str(key): value for key, value in typed_token.items()}


async def refresh_google_token(
    refresh_token: str,
) -> dict[str, object]:
    google: Any = get_google_client()

    try:
        token = await google.refresh_token(
            GOOGLE_TOKEN_ENDPOINT,
            refresh_token=refresh_token,
        )
    except OAuthError as exc:
        raise GoogleTokenError(detail="Unable to refresh Google access token") from exc

    if not isinstance(token, dict):
        raise GoogleTokenError(detail="Invalid Google refresh token response")

    typed_token = cast(dict[str, object], token)
    return {str(key): value for key, value in typed_token.items()}


async def get_google_userinfo(
    token: dict[str, object],
) -> dict[str, object]:
    google: Any = get_google_client()

    google.token = token

    response: Response = await google.get(
        GOOGLE_USERINFO_ENDPOINT,
    )

    if response.status_code != 200:
        if response.status_code == 401:
            raise GoogleTokenError(detail="Google access token is invalid or expired")
        raise GoogleUserInfoError(
            detail="Unable to retrieve Google user information",
        )

    data: object = response.json()

    if not isinstance(data, dict):
        raise GoogleUserInfoError(detail="Invalid Google user information")

    typed_data = cast(dict[str, object], data)
    return {str(key): value for key, value in typed_data.items()}
