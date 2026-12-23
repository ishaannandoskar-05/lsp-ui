"""Integration tests for authenticated loan-application endpoints."""

import re

import pytest

from app.extensions import db
from app.models.loan import Branch, CustomerIncome, LoanProduct


@pytest.fixture()
def seeded_client(client, app):
    """Seed the minimal product master needed by the application service."""
    with app.app_context():
        db.session.add(Branch(branch_code="ONLINE", name="Online", is_active=True))
        db.session.add(
            LoanProduct(
                product_code="PL01",
                product_type="PERSONAL",
                name="Personal Loan",
                is_secured=False,
                min_amount=50000,
                max_amount=4000000,
                min_tenure_months=12,
                max_tenure_months=60,
                base_interest_rate=12.5,
                is_active=True,
            )
        )
        db.session.add(
            LoanProduct(
                product_code="EDU01",
                product_type="EDUCATION",
                name="Education Loan",
                is_secured=False,
                min_amount=50000,
                max_amount=5000000,
                min_tenure_months=12,
                max_tenure_months=84,
                base_interest_rate=9.0,
                is_active=True,
            )
        )
        db.session.commit()
    return client


def create_account(client, email: str, pan_number: str) -> str:
    signup = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test Applicant",
            "email": email,
            "phone_number": "9876543210",
            "city": "Test City",
            "employment_type": "Salaried",
            "pan_number": pan_number,
            "date_of_birth": "1992-01-01",
            "employer_name": "Test Employer",
            "password": "Strong@Password1",
            "confirm_password": "Strong@Password1",
        },
    )
    assert signup.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Strong@Password1"},
    )
    assert login.status_code == 200
    return login.get_json()["data"]["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def application_payload(**overrides) -> dict:
    payload = {
        "loan": "Personal Loan",
        "amount": 100000,
        "tenure": 2,
        "income": 50000,
        "obligations": 5000,
        "employment": "Salaried",
        "employer": "Test Employer",
    }
    payload.update(overrides)
    return payload


def test_apply_track_and_detail(seeded_client):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    created = client.post(
        "/api/applications", json=application_payload(), headers=auth(token)
    )
    assert created.status_code == 201
    data = created.get_json()["data"]
    assert re.fullmatch(r"LE-\d{6}", data["application_no"])
    assert data["product_code"] == "PL01"
    assert data["status"] == "SUBMITTED"
    assert data["requested_tenure_months"] == 24

    listed = client.get("/api/applications", headers=auth(token))
    assert listed.status_code == 200
    applications = listed.get_json()["data"]["applications"]
    assert len(applications) == 1

    detail = client.get(
        f"/api/applications/{data['application_no']}", headers=auth(token)
    )
    assert detail.status_code == 200
    assert "status_history" in detail.get_json()["data"]["application"]


def test_application_validation(seeded_client):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    below_min = client.post(
        "/api/applications",
        json=application_payload(amount=1),
        headers=auth(token),
    )
    assert below_min.status_code == 400
    assert "amount" in below_min.get_json()["error"]["details"]

    excess_tenure = client.post(
        "/api/applications",
        json=application_payload(tenure=100),
        headers=auth(token),
    )
    assert excess_tenure.status_code == 400
    assert "tenure" in excess_tenure.get_json()["error"]["details"]

    unsupported = client.post(
        "/api/applications",
        json=application_payload(loan="Gold Loan"),
        headers=auth(token),
    )
    assert unsupported.status_code == 400
    assert "loan" in unsupported.get_json()["error"]["details"]

    unauthenticated = client.post("/api/applications", json=application_payload())
    assert unauthenticated.status_code == 401


def test_application_isolation(seeded_client):
    client = seeded_client
    token_a = create_account(client, "owner@example.com", "ABCDE1234F")
    created = client.post(
        "/api/applications", json=application_payload(), headers=auth(token_a)
    )
    application_no = created.get_json()["data"]["application_no"]

    token_b = create_account(client, "other@example.com", "BCDEF2345G")
    other_detail = client.get(
        f"/api/applications/{application_no}", headers=auth(token_b)
    )
    assert other_detail.status_code == 404
    other_list = client.get("/api/applications", headers=auth(token_b))
    assert other_list.get_json()["data"]["applications"] == []


def test_education_product_mapping(seeded_client):
    client = seeded_client
    token = create_account(client, "student@example.com", "ABCDE1234F")

    response = client.post(
        "/api/applications",
        json=application_payload(loan="Education Loan", employment="Salaried"),
        headers=auth(token),
    )
    assert response.status_code == 201
    assert response.get_json()["data"]["product_code"] == "EDU01"


@pytest.mark.parametrize(
    "employment,expected_enum",
    [
        ("Salaried", "SALARIED"),
        ("Self-employed", "SELF_EMPLOYED"),
        ("Business Owner", "BUSINESS"),
    ],
)
def test_supported_employment_values_are_stored(
    seeded_client, app, employment, expected_enum
):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    response = client.post(
        "/api/applications",
        json=application_payload(employment=employment),
        headers=auth(token),
    )
    assert response.status_code == 201

    with app.app_context():
        assert CustomerIncome.query.filter_by(employment_type=expected_enum).first() is not None


@pytest.mark.parametrize("employment", ["Student", "Other", "Freelancer"])
def test_unsupported_employment_values_are_rejected(seeded_client, app, employment):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    response = client.post(
        "/api/applications",
        json=application_payload(employment=employment),
        headers=auth(token),
    )
    assert response.status_code == 400
    assert "employment" in response.get_json()["error"]["details"]

    with app.app_context():
        assert CustomerIncome.query.count() == 0


def test_list_products_endpoint(seeded_client):
    response = seeded_client.get("/api/products")
    assert response.status_code == 200
    products = response.get_json()["data"]["products"]
    codes = [item["product_code"] for item in products]
    assert "PL01" in codes
    assert "EDU01" in codes
    pl = next(item for item in products if item["product_code"] == "PL01")
    assert pl["name"] == "Personal Loan"
    assert pl["min_amount"] == 50000.0
    assert pl["base_interest_rate"] == 12.5


def test_update_and_withdraw_application(seeded_client):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    created = client.post(
        "/api/applications", json=application_payload(), headers=auth(token)
    )
    assert created.status_code == 201
    app_no = created.get_json()["data"]["application_no"]
    assert created.get_json()["data"]["product_name"] == "Personal Loan"

    # Update amount, tenure, and purpose
    updated = client.patch(
        f"/api/applications/{app_no}",
        json={"amount": 250000, "tenure": 3, "purpose": "Home renovation"},
        headers=auth(token),
    )
    assert updated.status_code == 200
    app_data = updated.get_json()["data"]["application"]
    assert app_data["requested_amount"].startswith("250000")
    assert app_data["requested_tenure_months"] == 36
    assert app_data["purpose"] == "Home renovation"

    # Withdraw application
    withdrawn = client.patch(
        f"/api/applications/{app_no}",
        json={"action": "withdraw"},
        headers=auth(token),
    )
    assert withdrawn.status_code == 200
    withdrawn_data = withdrawn.get_json()["data"]["application"]
    assert withdrawn_data["status"] == "WITHDRAWN"
    statuses = [h["new_status"] for h in withdrawn_data["status_history"]]
    assert statuses == ["SUBMITTED", "WITHDRAWN"]

    # Editing or withdrawing again should return 409 Conflict
    edit_locked = client.patch(
        f"/api/applications/{app_no}",
        json={"purpose": "Too late"},
        headers=auth(token),
    )
    assert edit_locked.status_code == 409

    # Isolation: another user gets 404
    other_token = create_account(client, "other@example.com", "BCDEF2345G")
    other_patch = client.patch(
        f"/api/applications/{app_no}",
        json={"purpose": "Hack"},
        headers=auth(other_token),
    )
    assert other_patch.status_code == 404


def test_retired_employment_is_accepted(seeded_client, app):
    client = seeded_client
    token = create_account(client, "retired@example.com", "ABCDE1234F")
    response = client.post(
        "/api/applications",
        json=application_payload(employment="Retired", employer="Pension"),
        headers=auth(token),
    )
    assert response.status_code == 201
    with app.app_context():
        assert CustomerIncome.query.filter_by(employment_type="RETIRED").first() is not None


def test_missing_employment_is_rejected(seeded_client, app):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")
    payload = application_payload()
    payload.pop("employment")

    response = client.post("/api/applications", json=payload, headers=auth(token))
    assert response.status_code == 400
    assert "employment" in response.get_json()["error"]["details"]

    with app.app_context():
        assert CustomerIncome.query.count() == 0


def test_list_products_endpoint(seeded_client):
    response = seeded_client.get("/api/products")
    assert response.status_code == 200
    products = response.get_json()["data"]["products"]
    codes = [item["product_code"] for item in products]
    assert "PL01" in codes
    assert "EDU01" in codes
    pl = next(item for item in products if item["product_code"] == "PL01")
    assert pl["name"] == "Personal Loan"
    assert pl["min_amount"] == 50000.0
    assert pl["base_interest_rate"] == 12.5


def test_update_and_withdraw_application(seeded_client):
    client = seeded_client
    token = create_account(client, "applicant@example.com", "ABCDE1234F")

    created = client.post(
        "/api/applications", json=application_payload(), headers=auth(token)
    )
    assert created.status_code == 201
    app_no = created.get_json()["data"]["application_no"]
    assert created.get_json()["data"]["product_name"] == "Personal Loan"

    # Update amount, tenure, and purpose
    updated = client.patch(
        f"/api/applications/{app_no}",
        json={"amount": 250000, "tenure": 3, "purpose": "Home renovation"},
        headers=auth(token),
    )
    assert updated.status_code == 200
    app_data = updated.get_json()["data"]["application"]
    assert app_data["requested_amount"].startswith("250000")
    assert app_data["requested_tenure_months"] == 36
    assert app_data["purpose"] == "Home renovation"

    # Withdraw application
    withdrawn = client.patch(
        f"/api/applications/{app_no}",
        json={"action": "withdraw"},
        headers=auth(token),
    )
    assert withdrawn.status_code == 200
    withdrawn_data = withdrawn.get_json()["data"]["application"]
    assert withdrawn_data["status"] == "WITHDRAWN"
    statuses = [h["new_status"] for h in withdrawn_data["status_history"]]
    assert statuses == ["SUBMITTED", "WITHDRAWN"]

    # Editing or withdrawing again should return 409 Conflict
    edit_locked = client.patch(
        f"/api/applications/{app_no}",
        json={"purpose": "Too late"},
        headers=auth(token),
    )
    assert edit_locked.status_code == 409

    # Isolation: another user gets 404
    other_token = create_account(client, "other@example.com", "BCDEF2345G")
    other_patch = client.patch(
        f"/api/applications/{app_no}",
        json={"purpose": "Hack"},
        headers=auth(other_token),
    )
    assert other_patch.status_code == 404


def test_retired_employment_is_accepted(seeded_client, app):
    client = seeded_client
    token = create_account(client, "retired@example.com", "ABCDE1234F")
    response = client.post(
        "/api/applications",
        json=application_payload(employment="Retired", employer="Pension"),
        headers=auth(token),
    )
    assert response.status_code == 201
    with app.app_context():
        assert CustomerIncome.query.filter_by(employment_type="RETIRED").first() is not None
