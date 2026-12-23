"""Input validation and sanitization helpers for LSP authentication APIs."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.models.user import ALLOWED_EMPLOYMENT_TYPES

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)
INDIAN_PHONE_REGEX = re.compile(r"^(?:\+91[\-\s]?|91[\-\s]?|0)?([6-9]\d{9})$")
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")

EMPLOYMENT_LOOKUP = {item.lower(): item for item in ALLOWED_EMPLOYMENT_TYPES}

SIGNUP_REQUIRED_FIELDS = (
    "full_name",
    "email",
    "phone_number",
    "city",
    "employment_type",
    "pan_number",
    "employer_name",
    "date_of_birth",
    "password",
    "confirm_password",
)

LOGIN_REQUIRED_FIELDS = ("email", "password")

MIN_SIGNUP_AGE = 18


def clean_string(value: Any) -> str:
    """Normalize a string input by trimming surrounding whitespace."""
    if not isinstance(value, str):
        return ""
    return value.strip()


def validate_email(email: str) -> tuple[bool, str, str]:
    """Validate and normalize an email address."""
    normalized = clean_string(email).lower()
    if not normalized:
        return False, "", "Email is required."
    if len(normalized) > 255:
        return False, "", "Email must not exceed 255 characters."
    if not EMAIL_REGEX.match(normalized):
        return False, "", "Please provide a valid email address."
    return True, normalized, ""


def validate_indian_phone(phone_number: str) -> tuple[bool, str, str]:
    """Validate an Indian mobile phone number and normalize it to +91XXXXXXXXXX."""
    raw = clean_string(phone_number)
    if not raw:
        return False, "", "Phone number is required."
    compact = re.sub(r"[\s\-()]+", "", raw)
    match = INDIAN_PHONE_REGEX.match(compact)
    if not match:
        return (
            False,
            "",
            "Please provide a valid 10-digit Indian mobile number (e.g., 9876543210 or +919876543210).",
        )
    normalized = f"+91{match.group(1)}"
    return True, normalized, ""


def validate_pan(pan_number: str) -> tuple[bool, str, str]:
    """Validate an Indian PAN number (5 letters, 4 digits, 1 letter)."""
    normalized = clean_string(pan_number).upper()
    if not normalized:
        return False, "", "PAN number is required."
    if not PAN_REGEX.match(normalized):
        return (
            False,
            "",
            "PAN number must follow the valid 10-character Indian PAN format (e.g., ABCDE1234F).",
        )
    return True, normalized, ""


def calculate_age(birth_date: date, on_date: date | None = None) -> int:
    """Return age in whole years, accounting for whether the birthday has occurred."""
    today = on_date or date.today()
    try:
        anniversary = date(today.year, birth_date.month, birth_date.day)
    except ValueError:
        if birth_date.month != 2 or birth_date.day != 29:
            raise
        # Conservative handling: a 29 February birthday is treated as 1 March
        # in non-leap years, so underage applicants are never admitted early.
        anniversary = date(today.year, 3, 1)

    had_birthday = today >= anniversary
    return today.year - birth_date.year - (0 if had_birthday else 1)


def validate_date_of_birth(value: Any) -> tuple[bool, date | None, str]:
    """Validate an ISO DOB: required, real, not future, and at least 18 years old."""
    raw = clean_string(value)
    if not raw:
        return False, None, "Date of birth is required."
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        return False, None, "Enter a valid date of birth in YYYY-MM-DD format."
    if parsed > date.today():
        return False, None, "Date of birth cannot be in the future."
    if calculate_age(parsed) < MIN_SIGNUP_AGE:
        return False, None, "You must be at least 18 years old to register."
    return True, parsed, ""


def validate_employment_type(employment_type: str) -> tuple[bool, str, str]:
    """Validate employment type against the allowed LSP options."""
    cleaned = clean_string(employment_type)
    if not cleaned:
        return False, "", "Employment type is required."
    canonical = EMPLOYMENT_LOOKUP.get(cleaned.lower())
    if not canonical:
        allowed = ", ".join(ALLOWED_EMPLOYMENT_TYPES)
        return False, "", f"Employment type must be one of: {allowed}."
    return True, canonical, ""


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """Enforce password complexity requirements without mutating the password."""
    errors: list[str] = []
    if not isinstance(password, str) or not password:
        return False, ["Password is required."]

    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if len(password) > 128:
        errors.append("Password must not exceed 128 characters.")
    if not any(ch.isupper() for ch in password):
        errors.append("Password must include at least one uppercase letter.")
    if not any(ch.islower() for ch in password):
        errors.append("Password must include at least one lowercase letter.")
    if not any(ch.isdigit() for ch in password):
        errors.append("Password must include at least one digit.")
    if not any(not ch.isalnum() and not ch.isspace() for ch in password):
        errors.append("Password must include at least one special character.")
    if password.strip() == "":
        errors.append("Password cannot be blank whitespace.")

    return len(errors) == 0, errors


def validate_signup_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate and sanitize all signup fields, returning (cleaned_data, field_errors)."""
    errors: dict[str, Any] = {}
    cleaned: dict[str, Any] = {}

    full_name = clean_string(payload.get("full_name"))
    if not full_name:
        errors["full_name"] = "Full name is required."
    elif len(full_name) < 2 or len(full_name) > 120:
        errors["full_name"] = "Full name must be between 2 and 120 characters."
    else:
        cleaned["full_name"] = full_name

    email_ok, normalized_email, email_err = validate_email(payload.get("email", ""))
    if not email_ok:
        errors["email"] = email_err
    else:
        cleaned["email"] = normalized_email

    phone_ok, normalized_phone, phone_err = validate_indian_phone(
        payload.get("phone_number", "")
    )
    if not phone_ok:
        errors["phone_number"] = phone_err
    else:
        cleaned["phone_number"] = normalized_phone

    city = clean_string(payload.get("city"))
    if not city:
        errors["city"] = "City is required."
    elif len(city) < 2 or len(city) > 100:
        errors["city"] = "City must be between 2 and 100 characters."
    else:
        cleaned["city"] = city

    emp_ok, canonical_emp, emp_err = validate_employment_type(
        payload.get("employment_type", "")
    )
    if not emp_ok:
        errors["employment_type"] = emp_err
    else:
        cleaned["employment_type"] = canonical_emp

    pan_ok, normalized_pan, pan_err = validate_pan(payload.get("pan_number", ""))
    if not pan_ok:
        errors["pan_number"] = pan_err
    else:
        cleaned["pan_number"] = normalized_pan

    dob_ok, dob, dob_err = validate_date_of_birth(payload.get("date_of_birth"))
    if not dob_ok:
        errors["date_of_birth"] = dob_err
    else:
        cleaned["date_of_birth"] = dob

    employer_name = clean_string(payload.get("employer_name"))
    if not employer_name:
        errors["employer_name"] = "Employer name (or institution name for students) is required."
    elif len(employer_name) > 150:
        errors["employer_name"] = "Employer name must not exceed 150 characters."
    else:
        cleaned["employer_name"] = employer_name

    raw_year = payload.get("year_in_college")
    if raw_year is None or (isinstance(raw_year, str) and not raw_year.strip()):
        cleaned["year_in_college"] = None
    elif not isinstance(raw_year, str):
        errors["year_in_college"] = "Year in college must be a string."
    else:
        year_val = raw_year.strip()
        if len(year_val) > 50:
            errors["year_in_college"] = "Year in college must not exceed 50 characters."
        else:
            cleaned["year_in_college"] = year_val

    password = payload.get("password")
    confirm_password = payload.get("confirm_password")

    if not isinstance(password, str) or not password:
        errors["password"] = "Password is required."
    else:
        pwd_ok, pwd_errors = validate_password_strength(password)
        if not pwd_ok:
            errors["password"] = pwd_errors

    if not isinstance(confirm_password, str) or not confirm_password:
        errors["confirm_password"] = "Confirm password is required."
    elif isinstance(password, str) and password != confirm_password:
        errors["confirm_password"] = "Password and confirm password do not match."

    if not errors:
        cleaned["password"] = password

    return cleaned, errors


APPLICATION_REQUIRED_FIELDS = (
    "loan",
    "amount",
    "tenure",
    "income",
    "obligations",
    "employment",
)

PRODUCT_CODES = {
    "personal": "PL01",
    "home": "HL01",
    "education": "EDU01",
    "business": "SME01",
    "vehicle": "VL01",
    "lap": "LAP01",
}

# The wizard submits display labels (e.g. "Personal Loan") while the API's
# canonical keys match the frontend LOANS ids (e.g. "personal") or product_code.
LOAN_INPUT_ALIASES = {
    **{key: key for key in PRODUCT_CODES},
    **{f"{key} loan": key for key in PRODUCT_CODES},
    "loan against property": "lap",
    "sme business loan": "business",
    **{code.lower(): key for key, code in PRODUCT_CODES.items()},
}

EMPLOYMENT_MAP = {
    "salaried": "SALARIED",
    "self-employed": "SELF_EMPLOYED",
    "business owner": "BUSINESS",
    "retired": "RETIRED",
}

SUPPORTED_EMPLOYMENT_LABELS = ("Salaried", "Self-employed", "Business Owner", "Retired")


def _parse_nonnegative_decimal(value: Any, field: str, errors: dict[str, Any]) -> Decimal | None:
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, AttributeError):
        errors[field] = f"{field} must be a number."
        return None
    if not parsed.is_finite() or parsed < 0:
        errors[field] = f"{field} must be zero or more."
        return None
    return parsed


def validate_application_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate shape and types; DB-dependent min/max checks happen in the service."""
    errors: dict[str, Any] = {}
    cleaned: dict[str, Any] = {}

    loan_input = clean_string(payload.get("loan")).lower()
    loan_key = LOAN_INPUT_ALIASES.get(loan_input, "")
    if loan_key not in PRODUCT_CODES:
        errors["loan"] = "Select a supported loan type."
    else:
        cleaned["product_code"] = PRODUCT_CODES[loan_key]
        cleaned["loan_key"] = loan_key

    amount = _parse_nonnegative_decimal(payload.get("amount"), "amount", errors)
    if amount is not None:
        if amount == 0:
            errors["amount"] = "Loan amount must be greater than zero."
        else:
            cleaned["amount"] = amount

    try:
        tenure_years = int(str(payload.get("tenure", "")).strip())
        if tenure_years <= 0:
            raise ValueError
    except (TypeError, ValueError):
        errors["tenure"] = "Tenure must be a positive whole number of years."
    else:
        cleaned["tenure_years"] = tenure_years

    income = _parse_nonnegative_decimal(payload.get("income"), "income", errors)
    if income is not None:
        cleaned["monthly_income"] = income

    obligations = _parse_nonnegative_decimal(payload.get("obligations"), "obligations", errors)
    if obligations is not None:
        cleaned["existing_emi"] = obligations

    employment = clean_string(payload.get("employment")).lower()
    if employment not in EMPLOYMENT_MAP:
        allowed = ", ".join(SUPPORTED_EMPLOYMENT_LABELS)
        errors["employment"] = f"Employment must be one of: {allowed}."
    else:
        cleaned["employment_type"] = EMPLOYMENT_MAP[employment]

    employer = clean_string(payload.get("employer"))
    cleaned["employer_name"] = employer[:200] if employer else None

    purpose = clean_string(payload.get("purpose"))
    cleaned["purpose"] = f"{loan_key} loan submitted via web" if not purpose else purpose[:300]

    return cleaned, errors


def validate_application_update_payload(
    payload: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate partial updates or withdrawal requests for an existing loan application."""
    errors: dict[str, Any] = {}
    cleaned: dict[str, Any] = {}

    allowed_keys = {"amount", "tenure", "purpose", "action", "status"}
    if not any(key in payload for key in allowed_keys):
        errors["form"] = "Provide amount, tenure, purpose, or action to update."
        return cleaned, errors

    action = clean_string(payload.get("action")).lower()
    requested_status = clean_string(payload.get("status")).upper()
    if action == "withdraw" or requested_status == "WITHDRAWN":
        cleaned["withdraw"] = True
        return cleaned, errors
    if action or requested_status:
        errors["status"] = "Only application withdrawal is supported for status updates."

    if "amount" in payload and payload["amount"] is not None:
        amount = _parse_nonnegative_decimal(payload.get("amount"), "amount", errors)
        if amount is not None:
            if amount == 0:
                errors["amount"] = "Loan amount must be greater than zero."
            else:
                cleaned["amount"] = amount

    if "tenure" in payload and payload["tenure"] is not None:
        try:
            tenure_years = int(str(payload.get("tenure", "")).strip())
            if tenure_years <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors["tenure"] = "Tenure must be a positive whole number of years."
        else:
            cleaned["tenure_years"] = tenure_years

    if "purpose" in payload:
        purpose = clean_string(payload.get("purpose"))
        if not purpose:
            errors["purpose"] = "Purpose cannot be blank."
        elif len(purpose) > 300:
            errors["purpose"] = "Purpose must not exceed 300 characters."
        else:
            cleaned["purpose"] = purpose

    return cleaned, errors


def validate_profile_update_payload(
    payload: dict[str, Any],
) -> tuple[dict[str, str], dict[str, str]]:
    """Validate editable profile fields backed by loan.customer."""
    errors: dict[str, str] = {}
    cleaned: dict[str, str] = {}

    if "full_name" not in payload and "phone_number" not in payload:
        errors["form"] = "Provide full_name or phone_number to update."
        return cleaned, errors

    if "full_name" in payload:
        full_name = clean_string(payload.get("full_name"))
        if not full_name:
            errors["full_name"] = "Full name is required."
        elif len(full_name) < 2 or len(full_name) > 120:
            errors["full_name"] = "Full name must be between 2 and 120 characters."
        else:
            cleaned["full_name"] = full_name

    if "phone_number" in payload:
        phone_ok, normalized_phone, phone_err = validate_indian_phone(
            payload.get("phone_number", "")
        )
        if not phone_ok:
            errors["phone_number"] = phone_err
        else:
            cleaned["phone_number"] = normalized_phone

    return cleaned, errors


def validate_login_payload(payload: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate and sanitize login credentials."""
    errors: dict[str, str] = {}
    cleaned: dict[str, str] = {}

    email_ok, normalized_email, email_err = validate_email(payload.get("email", ""))
    if not email_ok:
        errors["email"] = email_err
    else:
        cleaned["email"] = normalized_email

    password = payload.get("password")
    if not isinstance(password, str) or not password:
        errors["password"] = "Password is required."
    else:
        cleaned["password"] = password

    return cleaned, errors
