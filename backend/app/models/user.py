"""Database models for LSP users and JWT token revocation."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Index, func, text
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

ALLOWED_EMPLOYMENT_TYPES = (
    "Salaried",
    "Self-employed",
    "Student",
    "Business Owner",
    "Other",
)


class User(db.Model):
    """Represents a registered LSP platform user stored in PostgreSQL."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone_number = db.Column(db.String(15), nullable=False, index=True)
    city = db.Column(db.String(100), nullable=False)
    employment_type = db.Column(db.String(50), nullable=False)
    pan_number = db.Column(db.String(10), unique=True, nullable=False, index=True)
    employer_name = db.Column(db.String(150), nullable=False)
    year_in_college = db.Column(db.String(50), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "employment_type IN ('Salaried', 'Self-employed', 'Student', 'Business Owner', 'Other')",
            name="ck_users_employment_type",
        ),
        Index("ix_users_created_at", "created_at"),
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store the user's password using Werkzeug."""
        self.password_hash = generate_password_hash(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        """Verify a candidate plain-text password against the stored hash."""
        if not self.password_hash or not raw_password:
            return False
        return check_password_hash(self.password_hash, raw_password)

    def to_safe_dict(self) -> dict:
        """Return safe user attributes; never exposes password_hash or pan_number."""
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone_number": self.phone_number,
            "city": self.city,
            "employment_type": self.employment_type,
            "employer_name": self.employer_name,
            "year_in_college": self.year_in_college,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"


class TokenBlocklist(db.Model):
    """Stores revoked JWT IDs (jti) so logout invalidates tokens persistently."""

    __tablename__ = "token_blocklist"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    revoked_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<TokenBlocklist jti={self.jti!r} user_id={self.user_id}>"
