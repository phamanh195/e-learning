class AppException(Exception):
    error_code: str
    http_status: int

    def __init__(self, message: str, detail: dict[str, list[str]] | None = None) -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)


class ValidationError(AppException):
    error_code = "validation_error"
    http_status = 422


class NotFoundError(AppException):
    error_code = "not_found"
    http_status = 404


class UnauthorizedError(AppException):
    error_code = "unauthorized"
    http_status = 401


class ConflictError(AppException):
    error_code = "conflict"
    http_status = 409


class InvalidCredentialsError(UnauthorizedError):
    """Login rejected — frontend renders this distinctly from a generic 401."""

    error_code = "invalid_credentials"


class InvalidRefreshTokenError(UnauthorizedError):
    """Refresh token cookie missing/expired/revoked — frontend redirects to login specifically."""

    error_code = "invalid_refresh_token"
