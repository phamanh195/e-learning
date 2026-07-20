import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions import AppException
from app.shared.schemas.base import ErrorResponse

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        body = ErrorResponse(code=exc.error_code, msg=exc.message, detail=exc.detail)
        return JSONResponse(status_code=exc.http_status, content=body.model_dump())

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        detail: dict[str, list[str]] = {}
        for error in exc.errors():
            field = ".".join(str(part) for part in error["loc"] if part != "body")
            detail.setdefault(field or "non_field_errors", []).append(error["msg"])

        body = ErrorResponse(code="validation_error", msg="Validation failed", detail=detail)
        return JSONResponse(status_code=422, content=body.model_dump())

    @app.exception_handler(Exception)
    def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error", exc_info=exc)
        body = ErrorResponse(code="internal_error", msg="Internal server error")
        return JSONResponse(status_code=500, content=body.model_dump())
