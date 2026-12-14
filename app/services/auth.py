from typing import TypedDict

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.auth import AuthRepo


class GoogleUserInfo(TypedDict, total=False):
    sub: str
    email: str
    name: str
    email_verified: bool


class AuthService:
    def __init__(self, repo: AuthRepo):
        self.repo = repo

    async def login_with_google(
        self,
        db: AsyncSession,
        user_info: GoogleUserInfo,
    ) -> User:
        google_id = user_info.get("sub")
        email = user_info.get("email")
        name = user_info.get("name")

        if not google_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account ID is missing",
            )

        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account email is missing",
            )

        if user_info.get("email_verified") is not True:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account email is not verified",
            )

        if not name:
            name = email.split("@", 1)[0]

        user = await self.repo.get_user_by_google_id(
            db,
            google_id,
        )

        if user is not None:
            return user

        user = await self.repo.get_user_by_email(
            db,
            email,
        )

        if user is not None:
            if user.google_id is None:
                return await self.repo.link_google_user(
                    db=db,
                    user=user,
                    google_id=google_id,
                )
            if user.google_id != google_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email is linked to a different Google account",
                )
            return user

        return await self.repo.create_google_user(
            db=db,
            name=name,
            email=email,
            google_id=google_id,
        )
