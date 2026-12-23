"""REST API routes for authentication and backend health checks."""

import logging

from flask import Blueprint, current_app, g, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.middleware.auth_middleware import jwt_auth_required
from app.middleware.error_handler import UnauthorizedError
from app.middleware.security_middleware import get_client_rate_limit_key
from app.middleware.validation_middleware import validate_json_request
from app.services.auth_service import AuthService
from app.utils.validators import (
    LOGIN_REQUIRED_FIELDS,
    SIGNUP_REQUIRED_FIELDS,
    validate_login_payload,
    validate_profile_update_payload,
    validate_signup_payload,
)

logger = logging.getLogger("lsp.routes")

auth_bp = Blueprint("api", __name__, url_prefix="/api")


@auth_bp.route("/auth/signup", methods=["POST"])
@validate_json_request(
    required_fields=SIGNUP_REQUIRED_FIELDS,
    validator_fn=validate_signup_payload,
)
def signup():
    """Register a new LSP user account."""
    user = AuthService.register_user(g.validated_data)
    return (
        jsonify(
            {
                "success": True,
                "message": "Account created successfully.",
                "data": {
                    "user": user.to_safe_dict(),
                },
            }
        ),
        201,
    )


@auth_bp.route("/auth/login", methods=["POST"])
@validate_json_request(
    required_fields=LOGIN_REQUIRED_FIELDS,
    validator_fn=validate_login_payload,
)
def login():
    """Authenticate an existing user and return a JWT access token."""
    rate_limiter = current_app.extensions.get("login_rate_limiter")
    rate_key = get_client_rate_limit_key()

    try:
        auth_data = AuthService.authenticate_user(
            email=g.validated_data["email"],
            password=g.validated_data["password"],
        )
    except UnauthorizedError:
        if rate_limiter is not None:
            rate_limiter.record_failure(rate_key)
        raise

    if rate_limiter is not None:
        rate_limiter.reset(rate_key)

    return (
        jsonify(
            {
                "success": True,
                "message": "Login successful.",
                "data": auth_data,
            }
        ),
        200,
    )


@auth_bp.route("/auth/me", methods=["GET"])
@jwt_auth_required
def get_current_user():
    """Return the authenticated user's profile."""
    return (
        jsonify(
            {
                "success": True,
                "message": "User profile retrieved successfully.",
                "data": {
                    "user": g.current_user.to_safe_dict(),
                },
            }
        ),
        200,
    )


@auth_bp.route("/auth/me", methods=["PATCH"])
@jwt_auth_required
@validate_json_request(validator_fn=validate_profile_update_payload)
def update_current_user():
    """Update editable customer profile fields for the authenticated user."""
    updated_user = AuthService.update_profile(g.current_user, g.validated_data)
    return (
        jsonify(
            {
                "success": True,
                "message": "Profile updated successfully.",
                "data": {
                    "user": updated_user.to_safe_dict(),
                },
            }
        ),
        200,
    )


@auth_bp.route("/auth/logout", methods=["POST"])
@jwt_auth_required
def logout():
    """Revoke the active JWT access token."""
    AuthService.revoke_token(g.jwt_payload, g.current_user.user_id)
    return (
        jsonify(
            {
                "success": True,
                "message": "Logged out successfully. Access token has been revoked.",
            }
        ),
        200,
    )


@auth_bp.route("/health", methods=["GET"])
def health_check():
    """Check backend and PostgreSQL database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        return (
            jsonify(
                {
                    "success": True,
                    "status": "healthy",
                    "service": "lsp-backend",
                    "database": "connected",
                }
            ),
            200,
        )
    except SQLAlchemyError as exc:
        logger.error("Health check database ping failed: %s", type(exc).__name__)
        return (
            jsonify(
                {
                    "success": False,
                    "status": "unhealthy",
                    "service": "lsp-backend",
                    "database": "disconnected",
                    "error": {
                        "code": "DATABASE_UNAVAILABLE",
                    },
                }
            ),
            503,
        )
