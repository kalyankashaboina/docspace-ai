from fastapi import Depends, Request
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.config.settings import settings
from app.exceptions.chat_app_exceptions import (
    AppException,
    AuthenticationError,
    GoogleTokenError,
    GoogleUserInfoError,
    UserNotFound,
)
from app.models.user import User
from app.repositories.auth import AuthRepo
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    google_access_token = request.cookies.get(settings.cookie_name)

    if not google_access_token:
        raise AuthenticationError(detail="Not authenticated")

    # Verify Google access token
    try:
        async with AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/oauth2/v1/tokeninfo",
                params={"access_token": google_access_token},
            )

            if response.status_code != 200:
                raise GoogleTokenError(detail="Invalid Google access token")

            token_info = response.json()

            # Verify token is not expired
            if token_info.get("expires_in", 0) < 0:
                raise GoogleTokenError(detail="Google access token has expired")

    except AppException:
        raise
    except Exception as e:
        raise GoogleTokenError(detail="Failed to verify Google access token") from e

    # Get user info from Google
    try:
        async with AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {google_access_token}"},
            )

            if response.status_code != 200:
                raise GoogleUserInfoError(
                    detail="Unable to retrieve user info from Google",
                )

            user_info = response.json()
            logger.info(user_info)
            google_id = user_info.get("id")

    except AppException:
        raise
    except Exception as e:
        raise GoogleUserInfoError(detail="Failed to get user info from Google") from e

    # Find user by Google ID
    user = await AuthRepo().get_user_by_google_id(
        db,
        google_id,
    )

    if user is None:
        raise UserNotFound()

    return user
