from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    verify_password,
)
from app.exceptions import InvalidCredentialsError, InvalidRefreshTokenError
from app.repositories.user_repository import UserRepository
from app.shared.messages import Messages
from app.shared.schemas.auth import AccessTokenData


class AuthService:
    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repository = user_repository

    async def login(self, username: str, password: str) -> tuple[AccessTokenData, str]:
        """Returns (access token data, refresh_token) — the refresh token is cookie-only."""
        user = await self._user_repository.find_by_username(username)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError(Messages.INVALID_CREDENTIALS)

        access_token_data = AccessTokenData(access_token=create_access_token(user.id))
        return access_token_data, create_refresh_token(user.id)

    async def refresh(self, refresh_token: str | None) -> AccessTokenData:
        if refresh_token is None:
            raise InvalidRefreshTokenError(Messages.INVALID_REFRESH_TOKEN)

        user_id = decode_refresh_token(refresh_token)
        user = await self._user_repository.find_by_id(user_id)
        if user is None:
            raise InvalidRefreshTokenError(Messages.INVALID_REFRESH_TOKEN)

        return AccessTokenData(access_token=create_access_token(user.id))
