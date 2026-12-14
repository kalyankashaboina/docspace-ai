from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.google import (
    get_google_userinfo,
    google_access_token_max_age,
    refresh_google_token,
)
from app.config.database import get_db
from app.config.settings import settings
from app.exceptions.chat_app_exceptions import (
    AuthenticationError,
    GoogleTokenError,
    UserNotFound,
)
from app.models.user import User
from app.repositories.auth import AuthRepo


async def get_current_user(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> User:
    google_access_token = request.cookies.get(settings.cookie_name)

    if not google_access_token:
        raise AuthenticationError(detail="Not authenticated")

    try:
        user_info = await get_google_userinfo(
            {"access_token": google_access_token},
        )
    except GoogleTokenError as access_token_error:
        google_refresh_token = request.cookies.get(settings.refresh_cookie_name)
        if not google_refresh_token:
            raise AuthenticationError(
                detail="Google access token expired; sign in again",
            ) from access_token_error

        refreshed_token = await refresh_google_token(google_refresh_token)
        refreshed_access_token = refreshed_token.get("access_token")
        if not isinstance(refreshed_access_token, str):
            raise GoogleTokenError(
                detail="Unable to retrieve refreshed Google access token",
            ) from access_token_error

        user_info = await get_google_userinfo(refreshed_token)

        response.set_cookie(
            key=settings.cookie_name,
            value=refreshed_access_token,
            max_age=google_access_token_max_age(refreshed_token),
            httponly=settings.cookie_httponly,
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
            path="/",
        )

        rotated_refresh_token = refreshed_token.get("refresh_token")
        response.set_cookie(
            key=settings.refresh_cookie_name,
            value=(
                rotated_refresh_token
                if isinstance(rotated_refresh_token, str)
                else google_refresh_token
            ),
            max_age=settings.refresh_cookie_max_age_seconds,
            httponly=settings.cookie_httponly,
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
            path="/",
        )

    google_id = user_info.get("sub")
    if not isinstance(google_id, str):
        raise GoogleTokenError(detail="Google user ID is missing")

    user = await AuthRepo().get_user_by_google_id(
        db,
        google_id,
    )

    if user is None:
        raise UserNotFound()

    return user
