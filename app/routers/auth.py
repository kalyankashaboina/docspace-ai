import secrets

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.google import (
    create_google_authorization_url,
    exchange_google_code,
    get_google_userinfo,
    google_access_token_max_age,
)
from app.auth.state import is_valid_oauth_state
from app.config.database import get_db
from app.config.settings import settings
from app.dependencies.auth import get_current_user
from app.exceptions.chat_app_exceptions import (
    GoogleTokenError,
    GoogleUserInfoError,
    InvalidOAuthState,
    MissingAuthenticationCode,
)
from app.models.user import User
from app.repositories.auth import AuthRepo
from app.services.auth import AuthService, GoogleUserInfo
from app.services.provider_config import (
    UserProviderConfigService,
    get_provider_config_service,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


def get_auth_service() -> AuthService:
    return AuthService(AuthRepo())


@router.get("/google")
async def google_login(request: Request) -> RedirectResponse:
    state = secrets.token_urlsafe(32)

    authorization_url = create_google_authorization_url(
        state,
    )

    response = RedirectResponse(
        url=authorization_url,
        status_code=status.HTTP_302_FOUND,
    )

    # Also set cookie as backup
    response.set_cookie(
        key="google_oauth_state",
        value=state,
        max_age=600,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/",
    )

    logger.debug("OAuth state created")

    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
    service: AuthService = Depends(get_auth_service),
) -> RedirectResponse:
    state = request.query_params.get("state")
    code = request.query_params.get("code")

    if not state:
        logger.error("OAuth state parameter is missing from query")
        raise InvalidOAuthState(detail="OAuth state parameter is missing")

    if not code:
        raise MissingAuthenticationCode(detail="Google authorization code is missing")

    cookie_state = request.cookies.get("google_oauth_state")
    if not is_valid_oauth_state(state, cookie_state):
        logger.error("OAuth state cookie is missing or does not match callback state")
        raise InvalidOAuthState(detail="Invalid OAuth state")

    try:
        token = await exchange_google_code(code)

        google_access_token = token.get(
            "access_token",
        )
        google_refresh_token = token.get("refresh_token")
        if not isinstance(google_refresh_token, str):
            google_refresh_token = request.cookies.get(settings.refresh_cookie_name)

        if not isinstance(
            google_access_token,
            str,
        ):
            raise GoogleTokenError(detail="Unable to retrieve Google access token")
        if not isinstance(google_refresh_token, str):
            raise GoogleTokenError(
                detail="Google did not return a refresh token. Please retry sign-in.",
            )

        user_info_dict = await get_google_userinfo(token)
        subject = user_info_dict.get("sub")
        email = user_info_dict.get("email")
        name = user_info_dict.get("name")
        email_verified = user_info_dict.get("email_verified")

        if (
            not isinstance(subject, str)
            or not isinstance(email, str)
            or email_verified is not True
        ):
            raise GoogleUserInfoError()

        user_info: GoogleUserInfo = {
            "sub": subject,
            "email": email,
            "email_verified": email_verified,
        }
        if isinstance(name, str):
            user_info["name"] = name

    except (
        InvalidOAuthState,
        MissingAuthenticationCode,
        GoogleTokenError,
        GoogleUserInfoError,
    ):
        raise
    except ValueError as exc:
        raise GoogleUserInfoError(detail=str(exc)) from exc

    user = await service.login_with_google(
        db=db,
        user_info=user_info,
    )

    # Log successful login
    logger.info(f"User logged in successfully: {user.email} (ID: {user.id})")

    response = RedirectResponse(
        url=settings.frontend_url,
        status_code=status.HTTP_302_FOUND,
    )

    response.set_cookie(
        key=settings.cookie_name,
        value=google_access_token,
        max_age=google_access_token_max_age(token),
        httponly=settings.cookie_httponly,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )

    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=google_refresh_token,
        max_age=settings.refresh_cookie_max_age_seconds,
        httponly=settings.cookie_httponly,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )

    response.delete_cookie(
        key="google_oauth_state",
        path="/",
    )

    return response


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user),
    provider_service: UserProviderConfigService = Depends(get_provider_config_service),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str | bool]:
    provider_config = await provider_service.get(db, current_user.id)
    return {
        "id": str(current_user.id),
        "name": current_user.name,
        "email": current_user.email,
        "has_byok": provider_config is not None,
    }


@router.post("/logout")
async def logout() -> JSONResponse:
    response = JSONResponse(
        content={
            "message": "Logged out successfully",
        },
    )

    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
    )
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path="/",
    )
    logger.info("User loggedout sucessfully")

    return response
