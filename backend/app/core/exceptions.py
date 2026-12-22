"""Reusable application exceptions and global FastAPI error handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger
from app.schemas.common import ErrorDetail, ErrorResponse
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


class AppException(Exception):
    """Base exception for all controlled application errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        code: str = "INTERNAL_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class BadRequestException(AppException):
    """Raised when a client request fails domain validation."""

    def __init__(self, message: str = "Invalid request.", *, details: Any = None) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            code="BAD_REQUEST",
            details=details,
        )


class NotFoundException(AppException):
    """Raised when a requested resource cannot be found."""

    def __init__(self, message: str = "Resource not found.", *, details: Any = None) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            details=details,
        )


class DatabaseException(AppException):
    """Raised when a database infrastructure operation fails."""

    def __init__(
        self,
        message: str = "A database error occurred.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="DATABASE_ERROR",
            details=details,
        )


class ExternalServiceException(AppException):
    """Base exception for upstream external API failures."""

    def __init__(
        self,
        message: str = "An external service request failed.",
        *,
        status_code: int = status.HTTP_502_BAD_GATEWAY,
        code: str = "EXTERNAL_SERVICE_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status_code,
            code=code,
            details=details,
        )


class GeminiServiceException(ExternalServiceException):
    """Raised when a Google Gemini API call fails."""

    def __init__(
        self,
        message: str = "Gemini API request failed.",
        *,
        status_code: int = status.HTTP_502_BAD_GATEWAY,
        code: str = "GEMINI_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status_code,
            code=code,
            details=details,
        )


class GeminiTimeoutException(GeminiServiceException):
    """Raised when a Google Gemini API request exceeds its timeout."""

    def __init__(
        self,
        message: str = "Gemini API request timed out.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            code="GEMINI_TIMEOUT",
            details=details,
        )


class GeminiQuotaException(GeminiServiceException):
    """Raised when Google Gemini API quota or rate limits are exceeded."""

    def __init__(
        self,
        message: str = "Gemini API quota or rate limit exceeded.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="GEMINI_QUOTA_EXCEEDED",
            details=details,
        )


class GeminiInvalidResponseException(GeminiServiceException):
    """Raised when Google Gemini returns malformed or schema-invalid output."""

    def __init__(
        self,
        message: str = "Gemini API returned an invalid response.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="GEMINI_INVALID_RESPONSE",
            details=details,
        )


class TavilyServiceException(ExternalServiceException):
    """Raised when a Tavily Search API call fails."""

    def __init__(
        self,
        message: str = "Tavily Search API request failed.",
        *,
        status_code: int = status.HTTP_502_BAD_GATEWAY,
        code: str = "TAVILY_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status_code,
            code=code,
            details=details,
        )


class TavilyTimeoutException(TavilyServiceException):
    """Raised when a Tavily Search API request exceeds its timeout."""

    def __init__(
        self,
        message: str = "Tavily Search API request timed out.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            code="TAVILY_TIMEOUT",
            details=details,
        )


class TavilyRateLimitException(TavilyServiceException):
    """Raised when Tavily Search API rate limits are exceeded."""

    def __init__(
        self,
        message: str = "Tavily Search API rate limit exceeded.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="TAVILY_RATE_LIMIT",
            details=details,
        )


class TavilyInvalidResponseException(TavilyServiceException):
    """Raised when Tavily Search API returns an invalid payload."""

    def __init__(
        self,
        message: str = "Tavily Search API returned an invalid response.",
        *,
        details: Any = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="TAVILY_INVALID_RESPONSE",
            details=details,
        )


def build_error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    path: str,
    details: Any = None,
) -> JSONResponse:
    """Create a JSONResponse matching the standard ErrorResponse envelope."""
    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            path=path,
            timestamp=utc_now_iso(),
        )
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        logger.warning(
            "application_error",
            code=exc.code,
            status_code=exc.status_code,
            message=exc.message,
            path=request.url.path,
        )
        return build_error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            path=request.url.path,
            details=exc.details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        code = f"HTTP_{exc.status_code}"
        message = str(exc.detail) if exc.detail else "HTTP error occurred."
        return build_error_response(
            status_code=exc.status_code,
            code=code,
            message=message,
            path=request.url.path,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        logger.warning(
            "validation_error",
            path=request.url.path,
            error_count=len(exc.errors()),
        )
        return build_error_response(
            status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            path=request.url.path,
            details=exc.errors(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled_exception",
            path=request.url.path,
            error_type=type(exc).__name__,
        )
        return build_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal server error occurred.",
            path=request.url.path,
        )
