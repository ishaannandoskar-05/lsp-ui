"""Loan application business logic for the loan schema."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.extensions import db
from app.middleware.error_handler import ConflictError, NotFoundError, ValidationAPIError
from app.models.loan import (
    ApplicationParty,
    ApplicationStatusHistory,
    Branch,
    CustomerIncome,
    LoanApplication,
    LoanProduct,
)


class ApplicationService:
    @staticmethod
    def list_products() -> list[dict[str, Any]]:
        """Return active loan products from loan.loan_product."""
        products = (
            LoanProduct.query.filter_by(is_active=True)
            .order_by(LoanProduct.product_id.asc())
            .all()
        )
        return [product.to_safe_dict() for product in products]

    @staticmethod
    def _validate_product_limits(
        product: LoanProduct,
        amount: Decimal | None,
        tenure_years: int | None,
    ) -> int | None:
        details: dict[str, str] = {}
        months: int | None = None
        if amount is not None and (
            amount < Decimal(product.min_amount) or amount > Decimal(product.max_amount)
        ):
            details["amount"] = (
                f"Amount must be between {product.min_amount} and {product.max_amount}."
            )
        if tenure_years is not None:
            months = tenure_years * 12
            if months < product.min_tenure_months or months > product.max_tenure_months:
                details["tenure"] = (
                    f"Tenure must be between {product.min_tenure_months} and "
                    f"{product.max_tenure_months} months."
                )
        if details:
            raise ValidationAPIError("Application validation failed.", details=details)
        return months

    @staticmethod
    def create_application(user: Any, data: dict[str, Any]) -> dict[str, Any]:
        product = LoanProduct.query.filter_by(
            product_code=data["product_code"], is_active=True
        ).first()
        if product is None:
            raise ValidationAPIError(
                "This loan product is not available.",
                details={"loan": "Selected product is unavailable."},
            )

        amount = data["amount"]
        months = ApplicationService._validate_product_limits(
            product, amount, data["tenure_years"]
        )
        if data["monthly_income"] > Decimal("1000000000") or data["existing_emi"] > Decimal("1000000000"):
            raise ValidationAPIError(
                "Application validation failed.",
                details={"income": "Income and obligations must be realistic values."},
            )

        branch = Branch.query.filter_by(branch_code="ONLINE", is_active=True).first()
        if branch is None:
            raise ValidationAPIError("Online branch is not configured.")

        application = LoanApplication(
            product_id=product.product_id,
            product_type=product.product_type,
            branch_id=branch.branch_id,
            requested_amount=amount,
            requested_tenure_months=months,
            purpose=data["purpose"],
            status="SUBMITTED",
        )
        party = ApplicationParty(customer_id=user.customer_id, role="PRIMARY")
        income = CustomerIncome(
            customer_id=user.customer_id,
            employment_type=data["employment_type"],
            employer_name=data["employer_name"],
            monthly_income=data["monthly_income"],
            existing_emi=data["existing_emi"],
        )

        try:
            db.session.add(application)
            db.session.flush()
            party.application_id = application.application_id
            db.session.add(party)
            db.session.add(income)
            if db.session.get_bind().dialect.name != "postgresql":
                db.session.add(
                    ApplicationStatusHistory(
                        application_id=application.application_id,
                        old_status=None,
                        new_status="SUBMITTED",
                    )
                )
            db.session.commit()
            db.session.refresh(application)
        except Exception:
            db.session.rollback()
            raise

        return application.to_safe_dict(product=product)

    @staticmethod
    def _products_by_id() -> dict[int, LoanProduct]:
        return {row.product_id: row for row in LoanProduct.query.all()}

    @staticmethod
    def list_applications(user: Any) -> list[dict[str, Any]]:
        rows = (
            db.session.query(LoanApplication)
            .join(
                ApplicationParty,
                ApplicationParty.application_id == LoanApplication.application_id,
            )
            .filter(ApplicationParty.customer_id == user.customer_id)
            .order_by(LoanApplication.created_at.desc())
            .all()
        )
        products = ApplicationService._products_by_id()
        return [row.to_safe_dict(product=products.get(row.product_id)) for row in rows]

    @staticmethod
    def _find_owned_application(user: Any, application_no: str) -> LoanApplication:
        application = (
            db.session.query(LoanApplication)
            .join(
                ApplicationParty,
                ApplicationParty.application_id == LoanApplication.application_id,
            )
            .filter(
                ApplicationParty.customer_id == user.customer_id,
                LoanApplication.application_no == application_no,
            )
            .first()
        )
        if application is None:
            raise NotFoundError("Application not found.", error_code="APPLICATION_NOT_FOUND")
        return application

    @staticmethod
    def get_application(user: Any, application_no: str) -> dict[str, Any]:
        application = ApplicationService._find_owned_application(user, application_no)
        products = ApplicationService._products_by_id()
        history = (
            ApplicationStatusHistory.query.filter_by(application_id=application.application_id)
            .order_by(ApplicationStatusHistory.changed_at.asc(), ApplicationStatusHistory.history_id.asc())
            .all()
        )
        result = application.to_safe_dict(product=products.get(application.product_id))
        result["status_history"] = [item.to_safe_dict() for item in history]
        return result

    @staticmethod
    def update_application(
        user: Any, application_no: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        application = ApplicationService._find_owned_application(user, application_no)
        product = LoanProduct.query.filter_by(product_id=application.product_id).first()

        if data.get("withdraw"):
            if application.status in {"WITHDRAWN", "APPROVED", "REJECTED", "DISBURSED"}:
                raise ConflictError(
                    f"Applications with status {application.status} cannot be withdrawn.",
                    error_code="INVALID_STATUS_TRANSITION",
                )
            old_status = application.status
            application.status = "WITHDRAWN"
            application.updated_at = datetime.now(timezone.utc)
            if db.session.get_bind().dialect.name != "postgresql":
                db.session.add(
                    ApplicationStatusHistory(
                        application_id=application.application_id,
                        old_status=old_status,
                        new_status="WITHDRAWN",
                    )
                )
        else:
            if application.status not in {"DRAFT", "SUBMITTED"}:
                raise ConflictError(
                    f"Only DRAFT or SUBMITTED applications can be updated (current: {application.status}).",
                    error_code="APPLICATION_LOCKED",
                )
            if product is not None:
                months = ApplicationService._validate_product_limits(
                    product,
                    data.get("amount"),
                    data.get("tenure_years"),
                )
            else:
                months = data["tenure_years"] * 12 if "tenure_years" in data else None

            if "amount" in data:
                application.requested_amount = data["amount"]
            if months is not None:
                application.requested_tenure_months = months
            if "purpose" in data:
                application.purpose = data["purpose"]
            application.updated_at = datetime.now(timezone.utc)

        try:
            db.session.commit()
            db.session.refresh(application)
        except Exception:
            db.session.rollback()
            raise

        history = (
            ApplicationStatusHistory.query.filter_by(application_id=application.application_id)
            .order_by(ApplicationStatusHistory.changed_at.asc(), ApplicationStatusHistory.history_id.asc())
            .all()
        )
        result = application.to_safe_dict(product=product)
        result["status_history"] = [item.to_safe_dict() for item in history]
        return result
