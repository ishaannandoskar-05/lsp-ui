"""Authentication business logic for the loan schema.

Uses the existing JWT + Werkzeug password-hashing approach. Signup writes
loan.customer and loan.app_user in a single transaction.
"""

from datetime import datetime, timezone
from typing import Any

from flask import current_app
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.middleware.error_handler import (
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
)
from app.models.loan import AppUser, Customer, LoanTokenBlocklist


class AuthService:
    """Encapsulate registration, authentication and token revocation."""

    @staticmethod
    def register_user(data: dict[str, Any]) -> AppUser:
        """Create a customer and an app_user atomically."""
        if AppUser.query.filter_by(email=data["email"]).first() is not None:
            raise ConflictError(
                "An account with this email is already registered.",
                error_code="EMAIL_ALREADY_EXISTS",
            )
        if Customer.query.filter_by(pan=data["pan_number"]).first() is not None:
            raise ConflictError(
                "An account with this PAN number is already registered.",
                error_code="PAN_ALREADY_EXISTS",
            )

        customer = Customer(
            customer_type="INDIVIDUAL",
            full_name=data["full_name"],
            birth_or_incorporation_date=data["date_of_birth"],
            pan=data["pan_number"],
            mobile=data["phone_number"],
            email=data["email"],
        )
        app_user = AppUser(email=data["email"])
        app_user.set_password(data["password"])

        try:
            db.session.add(customer)
            db.session.flush()
            app_user.customer_id = customer.customer_id
            db.session.add(app_user)
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise ConflictError(
                "An account with these details already exists.",
                error_code="DUPLICATE_USER",
            ) from exc

        return app_user

    @staticmethod
    def authenticate_user(email: str, password: str) -> dict[str, Any]:
        """Verify credentials and issue a JWT identity for loan.app_user."""
        user = AppUser.query.filter_by(email=email).first()

        if user is None or not user.verify_password(password):
            raise UnauthorizedError(
                "Invalid email or password.",
                error_code="INVALID_CREDENTIALS",
            )
        if not user.is_active:
            raise ForbiddenError(
                "Your account is inactive or suspended. Access is forbidden.",
                error_code="ACCOUNT_INACTIVE",
            )

        access_token = create_access_token(identity=str(user.user_id))
        expires_delta = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES")
        expires_in = int(expires_delta.total_seconds()) if expires_delta else 3600

        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": expires_in,
            "user": user.to_safe_dict(),
        }

    @staticmethod
    def revoke_token(jwt_payload: dict[str, Any], user_id: int) -> None:
        """Persistently revoke a JWT by jti in loan.token_blocklist."""
        jti = jwt_payload.get("jti")
        if not jti:
            return
        if LoanTokenBlocklist.query.filter_by(jti=jti).first() is not None:
            return

        exp_timestamp = jwt_payload.get("exp")
        expires_at = (
            datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
            if isinstance(exp_timestamp, (int, float))
            else None
        )
        db.session.add(
            LoanTokenBlocklist(jti=jti, user_id=user_id, expires_at=expires_at)
        )
        db.session.commit()

    @staticmethod
    def update_profile(user: AppUser, data: dict[str, str]) -> AppUser:
        """Update editable customer contact details in loan.customer."""
        customer = user.customer
        if customer is None:
            raise UnauthorizedError(
                "Customer profile not found.",
                error_code="CUSTOMER_NOT_FOUND",
            )

        if "full_name" in data:
            customer.full_name = data["full_name"]
        if "phone_number" in data:
            customer.mobile = data["phone_number"]

        try:
            db.session.commit()
            db.session.refresh(user)
        except Exception:
            db.session.rollback()
            raise

        return user
