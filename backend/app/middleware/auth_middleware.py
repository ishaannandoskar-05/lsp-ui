"""JWT authentication middleware, token blocklist callbacks, and route guards."""

from functools import wraps

from flask import Flask, g
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.extensions import jwt
from app.middleware.error_handler import ForbiddenError, UnauthorizedError, error_response
from app.models.loan import AppUser, LoanTokenBlocklist


def register_jwt_callbacks(app: Flask) -> None:
    """Attach standardized JSON responses and blocklist checks to Flask-JWT-Extended."""

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header: dict, jwt_payload: dict) -> bool:
        jti = jwt_payload.get("jti")
        if not jti:
            return True
        return LoanTokenBlocklist.query.filter_by(jti=jti).first() is not None

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header: dict, jwt_payload: dict):
        return error_response(
            message="Your session token has expired. Please log in again.",
            status_code=401,
            error_code="TOKEN_EXPIRED",
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(reason: str):
        return error_response(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        )

    @jwt.unauthorized_loader
    def missing_token_callback(reason: str):
        return error_response(
            message="Missing Authorization Bearer token.",
            status_code=401,
            error_code="MISSING_TOKEN",
        )

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header: dict, jwt_payload: dict):
        return error_response(
            message="Token has been revoked. Please log in again.",
            status_code=401,
            error_code="TOKEN_REVOKED",
        )

    @jwt.needs_fresh_token_loader
    def fresh_token_callback(jwt_header: dict, jwt_payload: dict):
        return error_response(
            message="Fresh authentication token required.",
            status_code=401,
            error_code="FRESH_TOKEN_REQUIRED",
        )


def jwt_auth_required(fn):
    """Protect a route with JWT verification and load the active user into flask.g."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        identity = get_jwt_identity()

        try:
            user_id = int(identity)
        except (TypeError, ValueError) as exc:
            raise UnauthorizedError("Invalid token subject.", error_code="INVALID_TOKEN") from exc

        user = AppUser.query.filter_by(user_id=user_id).first()
        if user is None:
            raise UnauthorizedError(
                "User associated with this token no longer exists.",
                error_code="USER_NOT_FOUND",
            )

        if not user.is_active:
            raise ForbiddenError(
                "Your account is inactive or suspended. Access is forbidden.",
                error_code="ACCOUNT_INACTIVE",
            )

        g.current_user = user
        g.jwt_payload = get_jwt()
        return fn(*args, **kwargs)

    return wrapper
