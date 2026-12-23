"""REST endpoints for loan products and authenticated loan applications."""

from flask import Blueprint, g, jsonify

from app.middleware.auth_middleware import jwt_auth_required
from app.middleware.validation_middleware import validate_json_request
from app.services.application_service import ApplicationService
from app.utils.validators import (
    APPLICATION_REQUIRED_FIELDS,
    validate_application_payload,
    validate_application_update_payload,
)

application_bp = Blueprint("applications", __name__, url_prefix="/api")


@application_bp.route("/products", methods=["GET"])
def list_products():
    """Return active loan products and their limits/rates from PostgreSQL."""
    products = ApplicationService.list_products()
    return (
        jsonify(
            {
                "success": True,
                "message": "Loan products retrieved successfully.",
                "data": {"products": products},
            }
        ),
        200,
    )


@application_bp.route("/applications", methods=["POST"])
@jwt_auth_required
@validate_json_request(
    required_fields=APPLICATION_REQUIRED_FIELDS,
    validator_fn=validate_application_payload,
)
def create_application():
    result = ApplicationService.create_application(g.current_user, g.validated_data)
    return (
        jsonify(
            {
                "success": True,
                "message": "Application submitted successfully.",
                "data": result,
            }
        ),
        201,
    )


@application_bp.route("/applications", methods=["GET"])
@jwt_auth_required
def list_applications():
    applications = ApplicationService.list_applications(g.current_user)
    return (
        jsonify(
            {
                "success": True,
                "message": "Applications retrieved successfully.",
                "data": {"applications": applications},
            }
        ),
        200,
    )


@application_bp.route("/applications/<application_no>", methods=["GET"])
@jwt_auth_required
def get_application(application_no: str):
    result = ApplicationService.get_application(g.current_user, application_no)
    return (
        jsonify(
            {
                "success": True,
                "message": "Application retrieved successfully.",
                "data": {"application": result},
            }
        ),
        200,
    )


@application_bp.route("/applications/<application_no>", methods=["PATCH"])
@jwt_auth_required
@validate_json_request(validator_fn=validate_application_update_payload)
def update_application(application_no: str):
    """Update an editable application or withdraw it."""
    result = ApplicationService.update_application(
        g.current_user, application_no, g.validated_data
    )
    return (
        jsonify(
            {
                "success": True,
                "message": "Application updated successfully.",
                "data": {"application": result},
            }
        ),
        200,
    )
