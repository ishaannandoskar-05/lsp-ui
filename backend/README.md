# LSP Lending Platform — Flask + PostgreSQL Backend

Modular REST API backend for the **LSP** lending website, built with **Python Flask**, **PostgreSQL**, **Flask-SQLAlchemy**, **Flask-JWT-Extended**, **Werkzeug**, and **Flask-CORS**.

---

## Project Structure

```text
backend/
├── app/
│   ├── __init__.py                     # Flask app factory, extensions, middleware & blueprint wiring
│   ├── extensions.py                   # SQLAlchemy, JWTManager, and CORS instances
│   ├── models/
│   │   └── user.py                     # User & TokenBlocklist PostgreSQL models
│   ├── routes/
│   │   └── auth_routes.py              # REST endpoints (/api/auth/* and /api/health)
│   ├── middleware/
│   │   ├── auth_middleware.py          # JWT verification, blocklist checks, 401/403 guards
│   │   ├── error_handler.py            # Global JSON error & PostgreSQL exception handlers
│   │   ├── security_middleware.py      # Security headers, safe logging & login rate limiting
│   │   └── validation_middleware.py    # JSON content-type & payload validation decorators
│   ├── services/
│   │   └── auth_service.py             # Signup, login, and token revocation business logic
│   └── utils/
│       └── validators.py               # Email, Indian phone, PAN, employment & password rules
├── tests/
│   └── test_auth.py                    # Pytest integration suite
├── config.py                           # Environment-driven Flask & PostgreSQL config
├── init_db.py                          # Creates PostgreSQL database `lsp_database` & tables
├── schema.sql                          # Reference PostgreSQL DDL
├── run.py                              # Application entry point
├── requirements.txt                    # Python dependencies
└── .env.example                        # Environment variable template
```

---

## 1. Prerequisites

- **Python 3.11+** (tested on Python 3.13)
- **PostgreSQL 14+** running locally (default port `5432`)

---

## 2. Local Setup & Running the Backend

1. **Navigate to the `backend` folder**:
   ```powershell
   cd backend
   ```

2. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Copy `.env.example` to `.env` and fill in your PostgreSQL credentials and strong secret keys:
   ```powershell
   Copy-Item .env.example .env
   ```
   Example `.env`:
   ```env
   FLASK_ENV=development
   FLASK_DEBUG=false
   FLASK_HOST=127.0.0.1
   FLASK_PORT=5001
   FLASK_SECRET_KEY=replace-with-random-64-char-secret
   DATABASE_URL=postgresql+psycopg2://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/lsp_database
   JWT_SECRET_KEY=replace-with-another-random-64-char-secret
   JWT_ACCESS_TOKEN_EXPIRES_SECONDS=3600
   FRONTEND_URL=http://localhost:5173,http://127.0.0.1:5173
   LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5
   LOGIN_RATE_LIMIT_WINDOW_SECONDS=300
   ```

5. **Create PostgreSQL database `lsp_database` and tables**:
   ```powershell
   python init_db.py
   ```
   *(Alternatively, run `schema.sql` directly inside `psql`.)*

6. **Start the Flask server**:
   ```powershell
   python run.py
   ```
   The API will run at `http://127.0.0.1:5001`. Port 5001 is used because Money Tracker defaults to 5000. The backend runs as a single process with the Flask reloader disabled so it does not stop when a terminal session ends.

7. **Verify health endpoint**:
   ```powershell
   Invoke-RestMethod -Uri http://127.0.0.1:5001/api/health
   ```

---

## 3. REST API Reference

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| `POST` | `/api/auth/signup` | No | Register a new LSP user |
| `POST` | `/api/auth/login` | No | Authenticate user and issue JWT token |
| `GET` | `/api/auth/me` | Yes (`Bearer <token>`) | Return authenticated user profile |
| `POST` | `/api/auth/logout` | Yes (`Bearer <token>`) | Revoke current JWT token in PostgreSQL |
| `GET` | `/api/health` | No | Verify Flask backend & PostgreSQL health |

### Signup Payload (`POST /api/auth/signup`)
```json
{
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@example.com",
  "phone_number": "9876543210",
  "city": "Bengaluru",
  "employment_type": "Salaried",
  "pan_number": "ABCDE1234F",
  "employer_name": "FinTech Corp",
  "year_in_college": null,
  "date_of_birth": "1995-06-15",
  "password": "Strong@Password1",
  "confirm_password": "Strong@Password1"
}
```
Signup accepts the legacy LSP labels `Salaried`, `Self-employed`, `Student`, `Business Owner`, and `Other`. Loan applications currently accept only `Salaried`, `Self-employed`, and `Business Owner`.

---

## 4. React Frontend Integration Examples

Your React app (`loan-website` running on Vite `http://localhost:5173`) can connect directly using `fetch()`.

### Signup Request (`fetch`)
```javascript
const API_BASE_URL = "http://127.0.0.1:5001/api";

export async function signupUser(formData) {
  const response = await fetch(`${API_BASE_URL}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name: formData.full_name,
      email: formData.email,
      phone_number: formData.phone_number,
      city: formData.city,
      employment_type: formData.employment_type,
      pan_number: formData.pan_number,
      employer_name: formData.employer_name,
      year_in_college: formData.year_in_college || null,
      password: formData.password,
      confirm_password: formData.confirm_password,
    }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw data;
  }
  return data;
}
```

### Login, Protected Profile (`/me`), and Logout (`fetch`)
```javascript
export async function loginUser({ email, password }) {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw data;
  }

  localStorage.setItem("lsp_access_token", data.data.access_token);
  return data;
}

export async function fetchCurrentUser() {
  const token = localStorage.getItem("lsp_access_token");
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw data;
  }
  return data;
}

export async function logoutUser() {
  const token = localStorage.getItem("lsp_access_token");
  const response = await fetch(`${API_BASE_URL}/auth/logout`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  localStorage.removeItem("lsp_access_token");
  return response.json();
}
```

---

## 5. Running Tests

```powershell
pytest -v
```
