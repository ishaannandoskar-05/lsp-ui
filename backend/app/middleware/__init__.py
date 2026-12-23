"""Middleware package exports."""

from app.middleware.auth_middleware import jwt_auth_required, register_jwt_callbacks
from app.middleware.error_handler import register_error_handlers
from app.middleware.security_middleware import (
    LoginRateLimiter,
    get_client_rate_limit_key,
    register_security_middleware,
)
from app.middleware.validation_middleware import (
    register_request_validation_hooks,
    validate_json_request,
)

__all__ = [
    "LoginRateLimiter",
    "get_client_rate_limit_key",
    "jwt_auth_required",
    "register_error_handlers",
    "register_jwt_callbacks",
    "register_request_validation_hooks",
    "register_security_middleware",
    "validate_json_request",
]
