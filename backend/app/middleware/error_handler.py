"""Centralized error handling middleware and custom API exception classes."""

import logging
from typing import Any

from flask import Flask, jsonify
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

logger = logging.getLogger("lsp.errors")


class APIError(Exception):
    """Base application exception serialized into a consistent JSON response."""

    status_code = 400
    error_code = "BAD_REQUEST"

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class ValidationAPIError(APIError):
    """Raised when request fields fail schema or business-rule validation."""

    status_code = 400
    error_code = "VALIDATION_ERROR"


class UnauthorizedError(APIError):
    """Raised when authentication fails or credentials/tokens are invalid."""

    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(APIError):
    """Raised when an authenticated user is not permitted to perform an action."""

    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(APIError):
    """Raised when a requested resource does not exist."""

    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(APIError):
    """Raised on duplicate registration (e.g., duplicate email or PAN)."""

    status_code = 409
    error_code = "CONFLICT"


class RateLimitError(APIError):
    """Raised when too many requests hit a rate-limited endpoint."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"


class DatabaseUnavailableError(APIError):
    """Raised when PostgreSQL cannot be reached or fails unexpectedly."""

    status_code = 503
    error_code = "DATABASE_UNAVAILABLE"


def error_response(
    message: str,
    status_code: int,
    error_code: str,
    details: Any = None,
):
    """Build a standardized JSON error response tuple."""
    payload: dict[str, Any] = {
        "success": False,
        "message": message,
        "error": {
            "code": error_code,
        },
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def register_error_handlers(app: Flask) -> None:
    """Register global HTTP, database, and unexpected error handlers on Flask."""

    @app.errorhandler(APIError)
    def handle_api_error(exc: APIError):
        return error_response(
            message=exc.message,
            status_code=exc.status_code,
            error_code=exc.error_code,
            details=exc.details,
        )

    @app.errorhandler(400)
    def handle_bad_request(exc: HTTPException):
        return error_response(
            message="Bad request. Please verify your request payload.",
            status_code=400,
            error_code="BAD_REQUEST",
        )

    @app.errorhandler(401)
    def handle_unauthorized(exc: HTTPException):
        return error_response(
            message="Authentication is required to access this resource.",
            status_code=401,
            error_code="UNAUTHORIZED",
        )

    @app.errorhandler(403)
    def handle_forbidden(exc: HTTPException):
        return error_response(
            message="You do not have permission to access this resource.",
            status_code=403,
            error_code="FORBIDDEN",
        )

    @app.errorhandler(404)
    def handle_not_found(exc: HTTPException):
        return error_response(
            message="The requested endpoint or resource was not found.",
            status_code=404,
            error_code="NOT_FOUND",
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(exc: HTTPException):
        return error_response(
            message="HTTP method is not allowed for this endpoint.",
            status_code=405,
            error_code="METHOD_NOT_ALLOWED",
        )

    @app.errorhandler(413)
    def handle_payload_too_large(exc: HTTPException):
        return error_response(
            message="Request payload exceeds the maximum allowed size.",
            status_code=413,
            error_code="PAYLOAD_TOO_LARGE",
        )

    @app.errorhandler(415)
    def handle_unsupported_media_type(exc: HTTPException):
        return error_response(
            message="Content-Type must be application/json.",
            status_code=415,
            error_code="UNSUPPORTED_MEDIA_TYPE",
        )

    @app.errorhandler(429)
    def handle_too_many_requests(exc: HTTPException):
        return error_response(
            message="Too many requests. Please try again later.",
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
        )

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(exc: IntegrityError):
        from app.extensions import db

        db.session.rollback()
        logger.warning("Database integrity constraint violation occurred.")
        return error_response(
            message="A record with the provided unique details already exists.",
            status_code=409,
            error_code="CONFLICT",
        )

    @app.errorhandler(OperationalError)
    def handle_operational_error(exc: OperationalError):
        from app.extensions import db

        db.session.rollback()
        logger.error("PostgreSQL operational/connection error: %s", type(exc).__name__)
        return error_response(
            message="Database service is currently unavailable. Please try again later.",
            status_code=503,
            error_code="DATABASE_UNAVAILABLE",
        )

    @app.errorhandler(SQLAlchemyError)
    def handle_sqlalchemy_error(exc: SQLAlchemyError):
        from app.extensions import db

        db.session.rollback()
        logger.error("Database error occurred: %s", type(exc).__name__)
        return error_response(
            message="A database error occurred while processing your request.",
            status_code=500,
            error_code="DATABASE_ERROR",
        )

    @app.errorhandler(500)
    def handle_internal_server_error(exc: Exception):
        logger.exception("Unhandled internal server error.")
        return error_response(
            message="An internal server error occurred.",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
        )

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        if isinstance(exc, HTTPException):
            return error_response(
                message=exc.description or "HTTP error occurred.",
                status_code=exc.code or 500,
                error_code="HTTP_ERROR",
            )
        logger.exception("Unhandled exception: %s", type(exc).__name__)
        return error_response(
            message="An internal server error occurred.",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
        )
