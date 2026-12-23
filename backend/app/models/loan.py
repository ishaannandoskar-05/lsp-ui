"""ORM models for the loan schema.

Public tables are intentionally untouched. Password handling reuses the
existing Werkzeug helpers from the original User model.
"""

from datetime import datetime, timezone
from itertools import count

from sqlalchemy import func, text
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

LOAN_SCHEMA = "loan"

# SQLite test databases have no loan.application_no_seq. The counter is only
# used there; PostgreSQL continues to use the schema's sequence.
_sqlite_application_no_counter = count(123)


def _next_application_no() -> str:
    bind = db.session.get_bind()
    if bind.dialect.name == "postgresql":
        value = db.session.execute(
            text("SELECT nextval('loan.application_no_seq')")
        ).scalar_one()
    else:
        value = next(_sqlite_application_no_counter)
    return f"LE-{int(value):06d}"


class Customer(db.Model):
    __tablename__ = "customer"
    __table_args__ = {"schema": LOAN_SCHEMA}

    customer_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_type = db.Column(db.String(20), nullable=False)
    full_name = db.Column(db.String(200), nullable=False)
    birth_or_incorporation_date = db.Column(db.Date, nullable=False)
    pan = db.Column(db.String(10), nullable=False, unique=True)
    mobile = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(150))
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class AppUser(db.Model):
    __tablename__ = "app_user"
    __table_args__ = {"schema": LOAN_SCHEMA}

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("loan.customer.customer_id"),
        nullable=False,
        unique=True,
    )
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True, server_default=text("true"))
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    customer = db.relationship("Customer", backref=db.backref("app_user", uselist=False))

    def set_password(self, raw_password: str) -> None:
        """Hash and store the password using the existing Werkzeug approach."""
        self.password_hash = generate_password_hash(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        if not self.password_hash or not raw_password:
            return False
        return check_password_hash(self.password_hash, raw_password)

    def to_safe_dict(self) -> dict:
        """Return profile fields only; never PAN, password or password_hash."""
        latest_income = (
            CustomerIncome.query.filter_by(customer_id=self.customer_id)
            .order_by(CustomerIncome.income_id.desc())
            .first()
        )
        return {
            "id": self.user_id,
            "user_id": self.user_id,
            "customer_id": self.customer_id,
            "customer_type": self.customer.customer_type if self.customer else None,
            "full_name": self.customer.full_name if self.customer else None,
            "email": self.email,
            "phone_number": self.customer.mobile if self.customer else None,
            "birth_or_incorporation_date": (
                self.customer.birth_or_incorporation_date.isoformat()
                if self.customer and self.customer.birth_or_incorporation_date
                else None
            ),
            "income_profile": (
                {
                    "employment_type": latest_income.employment_type,
                    "employer_name": latest_income.employer_name,
                    "monthly_income": str(latest_income.monthly_income),
                    "existing_emi": str(latest_income.existing_emi),
                }
                if latest_income
                else None
            ),
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Branch(db.Model):
    __tablename__ = "branch"
    __table_args__ = {"schema": LOAN_SCHEMA}

    branch_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    branch_code = db.Column(db.String(20), nullable=False, unique=True)
    name = db.Column(db.String(150), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class LoanProduct(db.Model):
    __tablename__ = "loan_product"
    __table_args__ = {"schema": LOAN_SCHEMA}

    product_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_code = db.Column(db.String(30), nullable=False, unique=True)
    product_type = db.Column(db.String(30), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    is_secured = db.Column(db.Boolean, nullable=False)
    min_amount = db.Column(db.Numeric(15, 2), nullable=False)
    max_amount = db.Column(db.Numeric(15, 2), nullable=False)
    min_tenure_months = db.Column(db.Integer, nullable=False)
    max_tenure_months = db.Column(db.Integer, nullable=False)
    base_interest_rate = db.Column(db.Numeric(6, 3), nullable=False)
    processing_fee_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    max_ltv_pct = db.Column(db.Numeric(5, 2), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_safe_dict(self) -> dict:
        """Serialize product master limits and rates for frontend consumption."""
        return {
            "product_code": self.product_code,
            "product_type": self.product_type,
            "name": self.name,
            "is_secured": self.is_secured,
            "min_amount": float(self.min_amount),
            "max_amount": float(self.max_amount),
            "min_tenure_months": self.min_tenure_months,
            "max_tenure_months": self.max_tenure_months,
            "base_interest_rate": float(self.base_interest_rate),
            "processing_fee_pct": float(self.processing_fee_pct or 0),
            "max_ltv_pct": float(self.max_ltv_pct) if self.max_ltv_pct is not None else None,
        }


class LoanApplication(db.Model):
    __tablename__ = "loan_application"
    __table_args__ = {"schema": LOAN_SCHEMA}

    application_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_no = db.Column(
        db.String(30),
        nullable=False,
        unique=True,
        default=_next_application_no,
    )
    product_id = db.Column(db.Integer, nullable=False)
    product_type = db.Column(db.String(30), nullable=False)
    branch_id = db.Column(db.Integer, nullable=False)
    requested_amount = db.Column(db.Numeric(15, 2), nullable=False)
    requested_tenure_months = db.Column(db.Integer, nullable=False)
    purpose = db.Column(db.String(300))
    status = db.Column(db.String(30), nullable=False, default="DRAFT")
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    def to_safe_dict(
        self,
        product_code: str | None = None,
        product: LoanProduct | None = None,
    ) -> dict:
        return {
            "application_no": self.application_no,
            "product_code": product.product_code if product else product_code,
            "product_name": product.name if product else None,
            "product_type": product.product_type if product else self.product_type,
            "base_interest_rate": (
                float(product.base_interest_rate) if product else None
            ),
            "status": self.status,
            "requested_amount": str(self.requested_amount),
            "requested_tenure_months": self.requested_tenure_months,
            "purpose": self.purpose,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ApplicationParty(db.Model):
    __tablename__ = "application_party"
    __table_args__ = {"schema": LOAN_SCHEMA}

    application_id = db.Column(
        db.Integer, db.ForeignKey("loan.loan_application.application_id"), primary_key=True
    )
    customer_id = db.Column(
        db.Integer, db.ForeignKey("loan.customer.customer_id"), primary_key=True
    )
    role = db.Column(db.String(20), nullable=False)


class CustomerIncome(db.Model):
    __tablename__ = "customer_income"
    __table_args__ = {"schema": LOAN_SCHEMA}

    income_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("loan.customer.customer_id"), nullable=False
    )
    employment_type = db.Column(db.String(30), nullable=False)
    employer_name = db.Column(db.String(200))
    monthly_income = db.Column(db.Numeric(15, 2), nullable=False)
    existing_emi = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    as_of_date = db.Column(db.Date, nullable=False, server_default=func.current_date())


class ApplicationStatusHistory(db.Model):
    __tablename__ = "application_status_history"
    __table_args__ = {"schema": LOAN_SCHEMA}

    history_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("loan.loan_application.application_id"), nullable=False
    )
    old_status = db.Column(db.String(30))
    new_status = db.Column(db.String(30), nullable=False)
    changed_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    changed_by = db.Column(db.String(150))

    def to_safe_dict(self) -> dict:
        return {
            "old_status": self.old_status,
            "new_status": self.new_status,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
            "changed_by": self.changed_by,
        }


class LoanTokenBlocklist(db.Model):
    __tablename__ = "token_blocklist"
    __table_args__ = {"schema": LOAN_SCHEMA}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    jti = db.Column(db.String(64), nullable=False, unique=True, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("loan.app_user.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    revoked_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    expires_at = db.Column(db.DateTime(timezone=True))
