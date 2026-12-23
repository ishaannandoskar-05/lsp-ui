"""Reusable request validation middleware for JSON API endpoints."""

from collections.abc import Callable, Sequence
from functools import wraps
from typing import Any

from flask import Flask, g, request

from app.middleware.error_handler import APIError, ValidationAPIError


def register_request_validation_hooks(app: Flask) -> None:
    """Register global before_request checks for API write endpoints."""

    @app.before_request
    def enforce_json_for_api_writes():
        if not request.path.startswith("/api/"):
            return None
        if request.method in {"POST", "PUT", "PATCH"}:
            # Allow empty body only if explicitly handled; if data exists, require JSON.
            if request.content_length and request.content_length > 0 and not request.is_json:
                raise APIError(
                    "Content-Type must be application/json.",
                    status_code=415,
                    error_code="UNSUPPORTED_MEDIA_TYPE",
                )
        return None


def validate_json_request(
    required_fields: Sequence[str] = (),
    validator_fn: Callable[[dict[str, Any]], tuple[dict[str, Any], dict[str, Any]]] | None = None,
):
    """Validate that the request contains a JSON object and satisfies field rules."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not request.is_json:
                raise APIError(
                    "Content-Type must be application/json.",
                    status_code=415,
                    error_code="UNSUPPORTED_MEDIA_TYPE",
                )

            payload = request.get_json(silent=True)
            if payload is None or not isinstance(payload, dict):
                raise ValidationAPIError(
                    "Request body must be a valid JSON object.",
                    error_code="INVALID_JSON",
                )

            missing_fields = [
                field
                for field in required_fields
                if field not in payload
                or payload[field] is None
                or (isinstance(payload[field], str) and payload[field].strip() == "")
            ]

            if validator_fn is not None:
                cleaned_data, field_errors = validator_fn(payload)
                if field_errors:
                    raise ValidationAPIError(
                        "Validation failed for one or more fields.",
                        error_code="VALIDATION_ERROR",
                        details=field_errors,
                    )
                g.validated_data = cleaned_data
            else:
                if missing_fields:
                    raise ValidationAPIError(
                        "Missing required fields.",
                        error_code="MISSING_FIELDS",
                        details={field: f"{field} is required." for field in missing_fields},
                    )
                g.validated_data = payload

            return fn(*args, **kwargs)

        return wrapper

    return decorator
