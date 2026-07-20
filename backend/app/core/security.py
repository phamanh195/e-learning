from datetime import UTC, datetime, timedelta
from typing import Literal

import bcrypt
import jwt

from app.core.config import settings
from app.exceptions import InvalidRefreshTokenError, UnauthorizedError
from app.shared.messages import Messages

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password.encode())


def _encode_token(user_id: int, token_type: TokenType, ttl_seconds: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + timedelta(seconds=ttl_seconds),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def _decode_token(
    token: str, expected_type: TokenType, error_cls: type[UnauthorizedError], message: str
) -> int:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise error_cls(message) from exc

    if payload.get("type") != expected_type:
        raise error_cls(message)
    return int(payload["sub"])


def create_access_token(user_id: int) -> str:
    return _encode_token(user_id, "access", settings.access_token_ttl_seconds)


def decode_access_token(token: str) -> int:
    return _decode_token(token, "access", UnauthorizedError, Messages.INVALID_ACCESS_TOKEN)


def create_refresh_token(user_id: int) -> str:
    return _encode_token(user_id, "refresh", settings.refresh_token_ttl_seconds)


def decode_refresh_token(token: str) -> int:
    return _decode_token(token, "refresh", InvalidRefreshTokenError, Messages.INVALID_REFRESH_TOKEN)
