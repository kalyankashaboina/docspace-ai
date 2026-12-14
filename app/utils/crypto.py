import json
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status

from app.config.settings import settings


def _get_fernet() -> Fernet:
    key = settings.byok_encryption_key
    if not key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="BYOK encryption is not configured on the server.",
        )
    try:
        return Fernet(key.encode("ascii"))
    except (UnicodeEncodeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="BYOK encryption is misconfigured on the server.",
        ) from error


def encrypt_api_key(api_key: str, user_id: UUID) -> str:
    payload = json.dumps(
        {"user_id": str(user_id), "api_key": api_key},
        separators=(",", ":"),
    ).encode("utf-8")
    return _get_fernet().encrypt(payload).decode("ascii")


def decrypt_api_key(encrypted_api_key: str, user_id: UUID) -> str:
    try:
        payload = json.loads(
            _get_fernet()
            .decrypt(encrypted_api_key.encode("ascii"))
            .decode("utf-8")
        )
    except (
        InvalidToken,
        UnicodeDecodeError,
        UnicodeEncodeError,
        json.JSONDecodeError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The saved provider credential cannot be decrypted.",
        ) from error
    if not isinstance(payload, dict) or payload.get("user_id") != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The saved provider credential is not valid for this user.",
        )
    api_key = payload.get("api_key")
    if not isinstance(api_key, str):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The saved provider credential cannot be decrypted.",
        )
    return api_key
