# LoanEase

LoanEase is a loan application and tracking platform built as a React + Vite frontend with a Flask REST API and a PostgreSQL database.

It helps an applicant create an account, sign in, submit a loan application, and track application status through the web UI. LoanEase acts as an application intake/tracking layer; it does not make lending decisions.

## Project overview

- **Frontend:** React 19, Vite 8, React Router, Motion
- **Backend:** Python Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, Werkzeug
- **Database:** PostgreSQL (`lsp_database`, `loan` schema for LoanEase application data)
- **API style:** JSON REST endpoints under `/api`

### Main workflow

1. A user registers and logs in.
2. The frontend stores the access token in memory for the current session and sends it as a `Bearer` token for protected API calls.
3. The authenticated user completes the multi-step loan application form.
4. The backend validates the request and writes the application transactionally to PostgreSQL.
5. The user can view submitted applications and status history from the Track page.

## Work completed

The following describes the current implementation in this repository.

### Backend/frontend server configuration

- Flask runs on **port 5001** by default (`FLASK_PORT=5001`) to avoid conflicts with other local projects that may use port 5000.
- The backend is started as a single process with the Flask reloader disabled (`use_reloader=False`) for stable local startup.
- Vite proxies `/api` requests to `http://127.0.0.1:5001` during development (`vite.config.js`).
- Frontend API calls use `VITE_API_URL` when provided, otherwise they default to `/api` (`src/lib/api.js`).
- CORS origins are configured from `FRONTEND_URL`.

### Authentication

- Signup endpoint: `POST /api/auth/signup`
- Login endpoint: `POST /api/auth/login`
- Current-user endpoint: `GET /api/auth/me` (JWT required)
- Logout endpoint: `POST /api/auth/logout` (JWT required, token is revoked)
- Health endpoint: `GET /api/health`
- Passwords are hashed with Werkzeug before storage.
- JWT access tokens are issued on login and checked by protected routes.
- Logout stores the token JTI in `loan.token_blocklist` so revoked tokens are rejected.
- The frontend provides login/register/logout UI, auth state via `AuthProvider`, and protected application/track flows.

### Signup validation

Signup validation is implemented in both the frontend (`src/pages/Login.jsx`) and backend (`backend/app/utils/validators.py`).

- Required signup fields include full name, email, phone number, city, employment type, PAN, date of birth, employer/college name, password, and confirm password.
- Date of birth is required and must be a valid past date.
- **Minimum signup age is 18.** Missing, invalid, future, and under-18 DOB values are rejected.
- Email, Indian mobile number, PAN format, and password strength are validated.
- Signup employment type accepts these legacy LSP labels: `Salaried`, `Self-employed`, `Student`, `Business Owner`, `Other`.
- Frontend normalizes PAN to uppercase before submit; backend validates/normalizes request data.
- Note: the current loan-schema signup service persists the customer/app-user identity fields needed for authentication (`loan.customer` + `loan.app_user`). Some signup fields are validated but not stored as separate loan-schema columns.

### Loan application workflow

- Authenticated application endpoints:
  - `POST /api/applications` - create application
  - `GET /api/applications` - list current user's applications
  - `GET /api/applications/<application_no>` - get application details/history
- The Apply page submits applications through the backend API (not browser localStorage).
- The backend validates loan type, amount, tenure, income, obligations, employment, and employer fields.
- Loan product mapping is handled server-side (for example Personal Loan -> `PL01`).
- Tenure is submitted in years by the UI and converted/validated as months for the loan product constraints.
- Application employment type currently accepts only: `Salaried`, `Self-employed`, `Business Owner`.
- These values are mapped to loan-schema values: `SALARIED`, `SELF_EMPLOYED`, `BUSINESS`.
- Successful submission creates records transactionally in PostgreSQL:
  - `loan.loan_application`
  - `loan.application_party` (links the application to the authenticated customer as `PRIMARY`)
  - `loan.customer_income`
  - initial status history entry (`SUBMITTED`)
- Application numbers are generated in the `LE-000123` format.
- The Track page loads applications and status history from the API.

### Database audit (read-only)

A read-only PostgreSQL audit was performed against the configured local database.

- Confirmed relationships:
  - `loan.loan_application` connects to customers through `loan.application_party`.
  - `loan.customer_income` connects to `loan.customer` through `customer_id`.
- Six loan application records were observed during that read-only audit.
- This was an audit of existing records only. No database migration, schema change, or data modification was performed as part of the audit.
- No personal customer information or sensitive database values are included in this README.

## Project structure

```text
.
├── .env.example                 # Frontend/Vite env example
├── README.md                    # Project documentation
├── package.json                 # Frontend scripts and dependencies
├── vite.config.js               # Vite config including /api proxy to Flask
├── src/
│   ├── components/              # UI components (Navbar, AuthProvider, shared UI)
│   ├── lib/                     # API client, auth context, finance/data helpers
│   ├── pages/                   # Route pages (Login, Apply, Track, etc.)
│   └── styles/                  # CSS
├── backend/
│   ├── .env.example             # Backend env example (placeholders only)
│   ├── README.md                # Backend-specific notes
│   ├── requirements.txt         # Python dependencies
│   ├── run.py                   # Flask entry point (port 5001, reloader disabled)
│   ├── config.py                # Environment-driven Flask config
│   ├── init_db.py               # Creates DB/tables for the legacy/public model setup
│   ├── schema.sql               # Reference SQL (legacy/public schema)
│   ├── app/
│   │   ├── routes/              # Auth and application endpoints
│   │   ├── services/            # Auth/application business logic
│   │   ├── models/              # SQLAlchemy models (loan + legacy user models)
│   │   ├── middleware/          # Auth, validation, security, error handling
│   │   └── utils/               # Validators/sanitizers
│   ├── migrations/              # Loan-schema SQL/Python migration files
│   └── tests/                   # Pytest integration tests
└── public/                      # Static assets
```

## Setup

### Prerequisites

- Node.js and npm
- Python 3.11+
- PostgreSQL 14+

### 1. Frontend dependencies

From the project root:

```powershell
npm install
```

### 2. Backend virtual environment and dependencies

From the project root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If you use Command Prompt instead of PowerShell, activate with:

```bat
.\.venv\Scripts\activate.bat
```

### 3. Environment variables

Create local env files from the examples and fill in your own local values. Do not commit real credentials.

Backend:

```powershell
Copy-Item backend\.env.example backend\.env
```

Frontend (optional; default `/api` works with the Vite proxy):

```powershell
Copy-Item .env.example .env
```

Important backend variables:

- `FLASK_HOST=127.0.0.1`
- `FLASK_PORT=5001`
- `FLASK_DEBUG=false`
- `DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@HOST:PORT/lsp_database`
- `JWT_SECRET_KEY=...`
- `FLASK_SECRET_KEY=...`
- `FRONTEND_URL=http://localhost:5173,http://127.0.0.1:5173`

## Running locally

Start the backend and frontend in separate terminals.

### Terminal 1: Flask backend (port 5001)

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe .\backend\run.py
```

Alternative (from `backend/`):

```powershell
cd backend
.\.venv\Scripts\python.exe run.py
```

Backend health check:

```powershell
Invoke-RestMethod http://127.0.0.1:5001/api/health
```

### Terminal 2: Vite frontend

From the project root:

```powershell
npm run dev
```

Open:

```text
http://localhost:5173
```

The Vite dev server proxies `/api` to the Flask backend on port 5001.

## Tests and checks

Backend tests (from `backend/`):

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Frontend lint (from project root):

```powershell
npm run lint
```

Frontend production build (from project root):

```powershell
npm run build
```

## Security and data notes

- Do not commit `.env` files or real credentials.
- Do not commit database dumps, backups, local virtual environments, or personal customer data.
- The root and backend `.gitignore` files ignore common local artifacts such as `.env`, `.venv`, `__pycache__`, backups, and `dob.csv`.
- Document uploads/consent are not persisted by the current schema; the UI notes this limitation.

## Current limitations / TODO

- Auth token is stored in memory only (page refresh signs the user out).
- Document upload and consent persistence are not implemented in the current database schema.
- Some signup fields are validated but not persisted in the loan-schema customer/app-user tables.
- Existing-user migration tooling exists under `backend/migrations/` but requires real DOB data and explicit flags; do not run it blindly.
