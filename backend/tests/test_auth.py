"""Automated integration tests for loan-schema authentication APIs."""

from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models.loan import AppUser, Customer, LoanTokenBlocklist


def dob_years_ago(years: int, extra_days: int = 0) -> str:
    """Return an ISO DOB N years ago; 29 Feb falls back to 1 Mar in non-leap years."""
    today = date.today()
    try:
        birth_date = today.replace(year=today.year - years)
    except ValueError:
        birth_date = date(today.year - years, 3, 1)
    return (birth_date + timedelta(days=extra_days)).isoformat()


def valid_signup_payload(**overrides) -> dict:
    """Return a valid signup JSON payload with optional overrides."""
    payload = {
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@example.com",
        "phone_number": "9876543210",
        "city": "Bengaluru",
        "employment_type": "Salaried",
        "pan_number": "ABCDE1234F",
        "date_of_birth": "1995-06-15",
        "employer_name": "FinTech Corp",
        "year_in_college": None,
        "password": "Strong@Password1",
        "confirm_password": "Strong@Password1",
    }
    payload.update(overrides)
    return payload


def test_health_endpoint(client):
    response = client.get("/api/health")
    data = response.get_json()

    assert response.status_code == 200
    assert data["success"] is True
    assert data["database"] == "connected"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_signup_success_and_security_rules(client, app):
    response = client.post("/api/auth/signup", json=valid_signup_payload())
    data = response.get_json()

    assert response.status_code == 201
    assert data["success"] is True
    user_data = data["data"]["user"]
    assert user_data["email"] == "aarav.sharma@example.com"
    assert user_data["phone_number"] == "+919876543210"
    for forbidden in ("password_hash", "password", "confirm_password", "pan_number"):
        assert forbidden not in user_data

    with app.app_context():
        user = AppUser.query.filter_by(email="aarav.sharma@example.com").first()
        assert user is not None
        assert user.password_hash != "Strong@Password1"
        assert user.verify_password("Strong@Password1") is True
        customer = Customer.query.filter_by(customer_id=user.customer_id).first()
        assert customer.pan == "ABCDE1234F"
        assert not hasattr(AppUser, "confirm_password")


def test_signup_student_with_year_in_college(client, app):
    # TODO: signup employment details are validated but have no loan.customer column.
    response = client.post(
        "/api/auth/signup",
        json=valid_signup_payload(
            email="student@example.com",
            pan_number="BCDEF2345G",
            employment_type="Student",
            employer_name="IIT Delhi",
            year_in_college="3rd Year",
        ),
    )
    data = response.get_json()

    assert response.status_code == 201
    assert data["data"]["user"]["email"] == "student@example.com"
    assert "pan_number" not in data["data"]["user"]
    with app.app_context():
        assert Customer.query.filter_by(email="student@example.com").first() is not None


def test_signup_duplicate_email_and_pan_rejected(client):
    assert client.post("/api/auth/signup", json=valid_signup_payload()).status_code == 201

    dup_email = client.post(
        "/api/auth/signup",
        json=valid_signup_payload(
            email="AARAV.SHARMA@example.com",
            pan_number="XYZAB9876C",
        ),
    )
    assert dup_email.status_code == 409
    assert dup_email.get_json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"

    dup_pan = client.post(
        "/api/auth/signup",
        json=valid_signup_payload(
            email="other@example.com",
            pan_number="abcde1234f",
        ),
    )
    assert dup_pan.status_code == 409
    assert dup_pan.get_json()["error"]["code"] == "PAN_ALREADY_EXISTS"


@pytest.mark.parametrize(
    "overrides,expected_field",
    [
        ({"full_name": ""}, "full_name"),
        ({"email": "not-an-email"}, "email"),
        ({"phone_number": "1234567890"}, "phone_number"),
        ({"pan_number": "INVALID123"}, "pan_number"),
        ({"date_of_birth": ""}, "date_of_birth"),
        ({"date_of_birth": "not-a-date"}, "date_of_birth"),
        ({"date_of_birth": "2099-01-01"}, "date_of_birth"),
        ({"date_of_birth": dob_years_ago(18, 1)}, "date_of_birth"),
        ({"employment_type": "Freelancer"}, "employment_type"),
        ({"password": "weak", "confirm_password": "weak"}, "password"),
        ({"confirm_password": "Different@Password1"}, "confirm_password"),
    ],
)
def test_signup_validation_errors(client, overrides, expected_field):
    response = client.post("/api/auth/signup", json=valid_signup_payload(**overrides))
    data = response.get_json()

    assert response.status_code == 400
    assert data["success"] is False
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert expected_field in data["error"]["details"]


def test_underage_dob_error_message(client):
    response = client.post(
        "/api/auth/signup",
        json=valid_signup_payload(date_of_birth=dob_years_ago(18, 1)),
    )
    details = response.get_json()["error"]["details"]

    assert response.status_code == 400
    assert "at least 18" in details["date_of_birth"]


@pytest.mark.parametrize(
    "years,email,pan_number",
    [
        (18, "exactly18@example.com", "ABCDE1234F"),
        (19, "older18@example.com", "BCDEF2345G"),
    ],
)
def test_signup_accepts_adult_applicants(client, years, email, pan_number):
    response = client.post(
        "/api/auth/signup",
        json=valid_signup_payload(
            email=email,
            pan_number=pan_number,
            date_of_birth=dob_years_ago(years),
        ),
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["user"]["email"] == email


def test_login_me_and_logout_flow(client, app):
    assert client.post("/api/auth/signup", json=valid_signup_payload()).status_code == 201

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "Wrong@Password1"},
    )
    assert bad_login.status_code == 401
    assert bad_login.get_json()["error"]["code"] == "INVALID_CREDENTIALS"

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "Strong@Password1"},
    )
    login_data = login_resp.get_json()
    assert login_resp.status_code == 200
    assert login_data["success"] is True
    token = login_data["data"]["access_token"]
    assert token
    assert "password_hash" not in login_data["data"]["user"]
    assert "pan_number" not in login_data["data"]["user"]

    assert client.get("/api/auth/me").status_code == 401
    bad_auth = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert bad_auth.status_code == 401

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.get_json()["data"]["user"]["email"] == "aarav.sharma@example.com"
    assert "pan_number" not in me_resp.get_json()["data"]["user"]

    patch_resp = client.patch(
        "/api/auth/me",
        json={"full_name": "Aarav K. Sharma", "phone_number": "9123456789"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_resp.status_code == 200
    patched_user = patch_resp.get_json()["data"]["user"]
    assert patched_user["full_name"] == "Aarav K. Sharma"
    assert patched_user["phone_number"] == "+919123456789"

    bad_patch = client.patch(
        "/api/auth/me",
        json={"phone_number": "12345"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_patch.status_code == 400

    logout_resp = client.post(
        "/api/auth/logout", headers={"Authorization": f"Bearer {token}"}
    )
    assert logout_resp.status_code == 200
    with app.app_context():
        assert LoanTokenBlocklist.query.count() == 1

    after_logout = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert after_logout.status_code == 401
    assert after_logout.get_json()["error"]["code"] == "TOKEN_REVOKED"


def test_inactive_user_returns_403(client, app):
    assert client.post("/api/auth/signup", json=valid_signup_payload()).status_code == 201
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "Strong@Password1"},
    )
    token = login_resp.get_json()["data"]["access_token"]

    with app.app_context():
        user = AppUser.query.filter_by(email="aarav.sharma@example.com").first()
        user.is_active = False
        db.session.commit()

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 403
    assert me_resp.get_json()["error"]["code"] == "ACCOUNT_INACTIVE"


def test_expired_token_returns_401(app, client):
    assert client.post("/api/auth/signup", json=valid_signup_payload()).status_code == 201
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(seconds=-1)

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "Strong@Password1"},
    )
    expired_token = login_resp.get_json()["data"]["access_token"]

    me_resp = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert me_resp.status_code == 401
    assert me_resp.get_json()["error"]["code"] == "TOKEN_EXPIRED"


def test_login_rate_limiting(client):
    assert client.post("/api/auth/signup", json=valid_signup_payload()).status_code == 201

    for _ in range(3):
        resp = client.post(
            "/api/auth/login",
            json={"email": "aarav.sharma@example.com", "password": "Wrong@Password1"},
        )
        assert resp.status_code == 401

    limited_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav.sharma@example.com", "password": "Strong@Password1"},
    )
    assert limited_resp.status_code == 429
    assert limited_resp.get_json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert "Retry-After" in limited_resp.headers


def test_cors_and_error_handlers(client):
    preflight = client.options(
        "/api/auth/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type,Authorization",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"

    non_json = client.post("/api/auth/login", data="email=test", content_type="text/plain")
    assert non_json.status_code == 415

    not_found = client.get("/api/unknown-endpoint")
    assert not_found.status_code == 404
    assert not_found.get_json()["error"]["code"] == "NOT_FOUND"
