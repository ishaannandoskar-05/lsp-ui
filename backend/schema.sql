-- PostgreSQL Schema for LSP Lending Platform
-- Run step 1 as superuser if database does not exist yet:
--   CREATE DATABASE lsp_database;
-- Then connect to lsp_database (\c lsp_database) and run the statements below.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone_number VARCHAR(15) NOT NULL,
    city VARCHAR(100) NOT NULL,
    employment_type VARCHAR(50) NOT NULL,
    pan_number VARCHAR(10) NOT NULL UNIQUE,
    employer_name VARCHAR(150) NOT NULL,
    year_in_college VARCHAR(50) NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_users_employment_type CHECK (
        employment_type IN ('Salaried', 'Self-employed', 'Student', 'Business Owner', 'Other')
    )
);

CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);
CREATE INDEX IF NOT EXISTS ix_users_phone_number ON users (phone_number);
CREATE INDEX IF NOT EXISTS ix_users_pan_number ON users (pan_number);
CREATE INDEX IF NOT EXISTS ix_users_created_at ON users (created_at);

CREATE TABLE IF NOT EXISTS token_blocklist (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    jti VARCHAR(64) NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    revoked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS ix_token_blocklist_jti ON token_blocklist (jti);
CREATE INDEX IF NOT EXISTS ix_token_blocklist_user_id ON token_blocklist (user_id);

-- Loan Service Provider schema (PostgreSQL 13+)
-- Products: Home, Vehicle, Loan Against Property (LAP), SME, Personal
BEGIN;

CREATE SCHEMA loan;
SET search_path TO loan, public;

-- ========== TYPES ==========
CREATE TYPE product_type   AS ENUM ('HOME','VEHICLE','LAP','SME','PERSONAL');
CREATE TYPE customer_type  AS ENUM ('INDIVIDUAL','BUSINESS');
CREATE TYPE party_role     AS ENUM ('PRIMARY','CO_APPLICANT','GUARANTOR');
CREATE TYPE app_status     AS ENUM ('DRAFT','SUBMITTED','KYC_PENDING','UNDER_REVIEW',
                                    'APPROVED','REJECTED','WITHDRAWN','DISBURSED');
CREATE TYPE account_status AS ENUM ('ACTIVE','CLOSED','FORECLOSED','NPA','WRITTEN_OFF');
CREATE TYPE rate_type      AS ENUM ('FIXED','FLOATING');
CREATE TYPE emi_status     AS ENUM ('PENDING','PARTIAL','PAID','OVERDUE','WAIVED');
CREATE TYPE pay_status     AS ENUM ('INITIATED','SUCCESS','FAILED','REVERSED');

-- ========== ORGANISATION ==========
CREATE TABLE branch (
  branch_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_code  VARCHAR(20)  NOT NULL UNIQUE,
  name         VARCHAR(150) NOT NULL,
  city         VARCHAR(100) NOT NULL,
  state        VARCHAR(100) NOT NULL,
  is_active    BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE employee (
  employee_id  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id    BIGINT NOT NULL REFERENCES branch,
  full_name    VARCHAR(150) NOT NULL,
  email        VARCHAR(150) NOT NULL UNIQUE,
  role         VARCHAR(30)  NOT NULL
               CHECK (role IN ('SALES','CREDIT','OPERATIONS','COLLECTIONS','ADMIN')),
  is_active    BOOLEAN NOT NULL DEFAULT TRUE
);

-- ========== CUSTOMER ==========
CREATE TABLE customer (
  customer_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_type customer_type NOT NULL,
  full_name     VARCHAR(200) NOT NULL,          -- person or business name
  birth_or_incorporation_date DATE NOT NULL,
  pan           VARCHAR(10) NOT NULL UNIQUE
                CHECK (pan ~ '^[A-Z]{5}[0-9]{4}[A-Z]$'),
  aadhaar_last4 CHAR(4),                        -- never store the full number here
  aadhaar_token VARCHAR(100),                   -- reference from a secure vault
  gstin         VARCHAR(15),
  mobile        VARCHAR(15) NOT NULL,
  email         VARCHAR(150),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE customer_address (
  address_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id  BIGINT NOT NULL REFERENCES customer,
  address_type VARCHAR(20) NOT NULL CHECK (address_type IN ('CURRENT','PERMANENT','OFFICE')),
  line1        VARCHAR(200) NOT NULL,
  line2        VARCHAR(200),
  city         VARCHAR(100) NOT NULL,
  state        VARCHAR(100) NOT NULL,
  pincode      VARCHAR(10)  NOT NULL
);

CREATE TABLE customer_income (
  income_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id     BIGINT NOT NULL REFERENCES customer,
  employment_type VARCHAR(30) NOT NULL
                  CHECK (employment_type IN ('SALARIED','SELF_EMPLOYED','BUSINESS','RETIRED')),
  employer_name   VARCHAR(200),
  monthly_income  NUMERIC(15,2) NOT NULL CHECK (monthly_income >= 0),
  existing_emi    NUMERIC(15,2) NOT NULL DEFAULT 0 CHECK (existing_emi >= 0),
  as_of_date      DATE NOT NULL DEFAULT CURRENT_DATE
);

-- ========== PRODUCT MASTER ==========
CREATE TABLE loan_product (
  product_id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  product_code        VARCHAR(30) NOT NULL UNIQUE,
  product_type        product_type NOT NULL,
  name                VARCHAR(150) NOT NULL,
  is_secured          BOOLEAN NOT NULL,
  min_amount          NUMERIC(15,2) NOT NULL CHECK (min_amount > 0),
  max_amount          NUMERIC(15,2) NOT NULL,
  min_tenure_months   INT NOT NULL CHECK (min_tenure_months > 0),
  max_tenure_months   INT NOT NULL,
  base_interest_rate  NUMERIC(6,3) NOT NULL CHECK (base_interest_rate >= 0),
  processing_fee_pct  NUMERIC(5,2) NOT NULL DEFAULT 0,
  max_ltv_pct         NUMERIC(5,2),             -- secured products only
  is_active           BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (max_amount >= min_amount),
  CHECK (max_tenure_months >= min_tenure_months),
  UNIQUE (product_id, product_type)
);

-- ========== APPLICATION ==========
CREATE TABLE loan_application (
  application_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  application_no   VARCHAR(30) NOT NULL UNIQUE,
  product_id       BIGINT NOT NULL,
  product_type     product_type NOT NULL,
  branch_id        BIGINT NOT NULL REFERENCES branch,
  sales_officer_id BIGINT REFERENCES employee,
  requested_amount NUMERIC(15,2) NOT NULL CHECK (requested_amount > 0),
  requested_tenure_months INT NOT NULL CHECK (requested_tenure_months > 0),
  purpose          VARCHAR(300),
  status           app_status NOT NULL DEFAULT 'DRAFT',
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (product_id, product_type) REFERENCES loan_product (product_id, product_type),
  UNIQUE (application_id, product_type)
);

CREATE TABLE application_party (
  application_id BIGINT NOT NULL REFERENCES loan_application,
  customer_id    BIGINT NOT NULL REFERENCES customer,
  role           party_role NOT NULL,
  PRIMARY KEY (application_id, customer_id)
);
CREATE UNIQUE INDEX uq_one_primary ON application_party (application_id) WHERE role = 'PRIMARY';

-- ========== PRODUCT-SPECIFIC DETAILS ==========
-- The fixed product_type column stops, say, vehicle details on a home loan.
CREATE TABLE home_loan_detail (
  application_id    BIGINT PRIMARY KEY,
  product_type      product_type NOT NULL DEFAULT 'HOME' CHECK (product_type = 'HOME'),
  home_purpose      VARCHAR(30) NOT NULL
                    CHECK (home_purpose IN ('PURCHASE','CONSTRUCTION','RENOVATION','BALANCE_TRANSFER')),
  builder_name      VARCHAR(200),
  project_name      VARCHAR(200),
  rera_number       VARCHAR(50),
  agreement_value   NUMERIC(15,2),
  own_contribution  NUMERIC(15,2),
  FOREIGN KEY (application_id, product_type) REFERENCES loan_application (application_id, product_type)
);

CREATE TABLE vehicle_loan_detail (
  application_id  BIGINT PRIMARY KEY,
  product_type    product_type NOT NULL DEFAULT 'VEHICLE' CHECK (product_type = 'VEHICLE'),
  vehicle_class   VARCHAR(20) NOT NULL CHECK (vehicle_class IN ('TWO_WHEELER','CAR','COMMERCIAL')),
  is_new          BOOLEAN NOT NULL,
  make            VARCHAR(100) NOT NULL,
  model           VARCHAR(100) NOT NULL,
  manufacture_year SMALLINT,
  dealer_name     VARCHAR(200),
  on_road_price   NUMERIC(15,2) NOT NULL,
  down_payment    NUMERIC(15,2) NOT NULL DEFAULT 0,
  FOREIGN KEY (application_id, product_type) REFERENCES loan_application (application_id, product_type)
);

CREATE TABLE lap_loan_detail (
  application_id  BIGINT PRIMARY KEY,
  product_type    product_type NOT NULL DEFAULT 'LAP' CHECK (product_type = 'LAP'),
  end_use         VARCHAR(200) NOT NULL,
  existing_mortgage_amount NUMERIC(15,2) NOT NULL DEFAULT 0,
  FOREIGN KEY (application_id, product_type) REFERENCES loan_application (application_id, product_type)
);

CREATE TABLE sme_loan_detail (
  application_id    BIGINT PRIMARY KEY,
  product_type      product_type NOT NULL DEFAULT 'SME' CHECK (product_type = 'SME'),
  facility_type     VARCHAR(30) NOT NULL
                    CHECK (facility_type IN ('TERM_LOAN','WORKING_CAPITAL','MACHINERY')),
  constitution      VARCHAR(30) NOT NULL
                    CHECK (constitution IN ('PROPRIETORSHIP','PARTNERSHIP','LLP','PRIVATE_LTD')),
  industry          VARCHAR(100) NOT NULL,
  udyam_number      VARCHAR(30),
  years_in_business NUMERIC(4,1) NOT NULL,
  annual_turnover   NUMERIC(17,2) NOT NULL,
  annual_net_profit NUMERIC(17,2),
  FOREIGN KEY (application_id, product_type) REFERENCES loan_application (application_id, product_type)
);

CREATE TABLE personal_loan_detail (
  application_id BIGINT PRIMARY KEY,
  product_type   product_type NOT NULL DEFAULT 'PERSONAL' CHECK (product_type = 'PERSONAL'),
  loan_purpose   VARCHAR(30) NOT NULL
                 CHECK (loan_purpose IN ('MEDICAL','WEDDING','TRAVEL','EDUCATION','DEBT_CONSOLIDATION','OTHER')),
  salary_account_bank VARCHAR(100),
  FOREIGN KEY (application_id, product_type) REFERENCES loan_application (application_id, product_type)
);

-- ========== COLLATERAL (Home, Vehicle, LAP, secured SME) ==========
CREATE TABLE collateral (
  collateral_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  application_id  BIGINT NOT NULL REFERENCES loan_application,
  owner_id        BIGINT NOT NULL REFERENCES customer,
  collateral_type VARCHAR(20) NOT NULL CHECK (collateral_type IN ('PROPERTY','VEHICLE','MACHINERY','OTHER')),
  description     TEXT NOT NULL,
  address         TEXT,                  -- property
  registration_no VARCHAR(50),           -- vehicle / property registration
  chassis_no      VARCHAR(50),
  engine_no       VARCHAR(50),
  market_value    NUMERIC(15,2) CHECK (market_value > 0),
  valuation_date  DATE,
  legal_cleared   BOOLEAN NOT NULL DEFAULT FALSE,
  charge_status   VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                  CHECK (charge_status IN ('PENDING','CREATED','RELEASED'))
);

-- ========== KYC, DOCUMENTS, CREDIT, DECISION ==========
CREATE TABLE document (
  document_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id    BIGINT NOT NULL REFERENCES customer,
  application_id BIGINT REFERENCES loan_application,
  doc_type       VARCHAR(50) NOT NULL,   -- PAN, ITR, SALARY_SLIP, SALE_DEED...
  file_url       TEXT NOT NULL,
  verification_status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                 CHECK (verification_status IN ('PENDING','VERIFIED','REJECTED')),
  verified_by    BIGINT REFERENCES employee,
  uploaded_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE credit_report (
  report_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  application_id BIGINT NOT NULL,
  customer_id    BIGINT NOT NULL,
  bureau         VARCHAR(20) NOT NULL CHECK (bureau IN ('CIBIL','EXPERIAN','EQUIFAX','CRIF')),
  score          INT,
  raw_report     JSONB,
  pulled_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (application_id, customer_id) REFERENCES application_party
);

CREATE TABLE credit_decision (
  decision_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  application_id  BIGINT NOT NULL REFERENCES loan_application,
  decided_by      BIGINT NOT NULL REFERENCES employee,
  decision        VARCHAR(20) NOT NULL CHECK (decision IN ('APPROVED','REJECTED','REFERRED')),
  approved_amount NUMERIC(15,2),
  approved_tenure_months INT,
  approved_rate   NUMERIC(6,3),
  foir_pct        NUMERIC(5,2),
  ltv_pct         NUMERIC(5,2),
  remarks         TEXT,
  decided_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (decision <> 'APPROVED' OR
         (approved_amount IS NOT NULL AND approved_tenure_months IS NOT NULL AND approved_rate IS NOT NULL))
);

CREATE TABLE application_status_history (
  history_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  application_id BIGINT NOT NULL REFERENCES loan_application,
  old_status     app_status,
  new_status     app_status NOT NULL,
  changed_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  db_user        TEXT NOT NULL DEFAULT current_user
);

-- ========== LOAN SERVICING ==========
CREATE TABLE loan_account (
  loan_id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_account_no   VARCHAR(30) NOT NULL UNIQUE,
  application_id    BIGINT NOT NULL UNIQUE REFERENCES loan_application,
  sanctioned_amount NUMERIC(15,2) NOT NULL CHECK (sanctioned_amount > 0),
  interest_type     rate_type NOT NULL,
  interest_rate     NUMERIC(6,3) NOT NULL CHECK (interest_rate >= 0),
  tenure_months     INT NOT NULL CHECK (tenure_months > 0),
  emi_amount        NUMERIC(15,2) NOT NULL CHECK (emi_amount > 0),
  sanction_date     DATE NOT NULL,
  status            account_status NOT NULL DEFAULT 'ACTIVE',
  closed_date       DATE
);

-- Multiple tranches supported (construction-linked home loans)
CREATE TABLE disbursement (
  disbursement_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id         BIGINT NOT NULL REFERENCES loan_account,
  tranche_no      INT NOT NULL,
  amount          NUMERIC(15,2) NOT NULL CHECK (amount > 0),
  payee_name      VARCHAR(200) NOT NULL,   -- borrower, builder or dealer
  utr_no          VARCHAR(50) UNIQUE,
  disbursed_on    DATE NOT NULL,
  UNIQUE (loan_id, tranche_no)
);

CREATE TABLE interest_rate_history (
  loan_id        BIGINT NOT NULL REFERENCES loan_account,
  effective_from DATE NOT NULL,
  interest_rate  NUMERIC(6,3) NOT NULL,
  PRIMARY KEY (loan_id, effective_from)
);

CREATE TABLE repayment_schedule (
  schedule_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id         BIGINT NOT NULL REFERENCES loan_account,
  installment_no  INT NOT NULL,
  due_date        DATE NOT NULL,
  principal_due   NUMERIC(15,2) NOT NULL,
  interest_due    NUMERIC(15,2) NOT NULL,
  principal_paid  NUMERIC(15,2) NOT NULL DEFAULT 0,
  interest_paid   NUMERIC(15,2) NOT NULL DEFAULT 0,
  status          emi_status NOT NULL DEFAULT 'PENDING',
  UNIQUE (loan_id, installment_no)
);

CREATE TABLE mandate (
  mandate_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id       BIGINT NOT NULL REFERENCES loan_account,
  mandate_ref   VARCHAR(50) NOT NULL UNIQUE,     -- NACH / e-mandate
  bank_name     VARCHAR(100) NOT NULL,
  account_token VARCHAR(100) NOT NULL,
  max_amount    NUMERIC(15,2) NOT NULL,
  is_active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE payment (
  payment_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id      BIGINT NOT NULL REFERENCES loan_account,
  amount       NUMERIC(15,2) NOT NULL CHECK (amount > 0),
  mode         VARCHAR(20) NOT NULL CHECK (mode IN ('NACH','UPI','NEFT','RTGS','CHEQUE','CASH')),
  reference_no VARCHAR(60) UNIQUE,
  status       pay_status NOT NULL DEFAULT 'INITIATED',
  paid_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE loan_charge (
  charge_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id     BIGINT NOT NULL REFERENCES loan_account,
  charge_type VARCHAR(30) NOT NULL
              CHECK (charge_type IN ('PROCESSING_FEE','LATE_FEE','BOUNCE','FORECLOSURE','OTHER')),
  amount      NUMERIC(15,2) NOT NULL CHECK (amount > 0),
  gst_amount  NUMERIC(15,2) NOT NULL DEFAULT 0,
  levied_on   DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE payment_allocation (
  allocation_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  payment_id    BIGINT NOT NULL REFERENCES payment,
  schedule_id   BIGINT REFERENCES repayment_schedule,
  charge_id     BIGINT REFERENCES loan_charge,
  component     VARCHAR(20) NOT NULL CHECK (component IN ('PRINCIPAL','INTEREST','CHARGE','PREPAYMENT')),
  amount        NUMERIC(15,2) NOT NULL CHECK (amount > 0)
);

CREATE TABLE collection_activity (
  activity_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  loan_id       BIGINT NOT NULL REFERENCES loan_account,
  agent_id      BIGINT NOT NULL REFERENCES employee,
  activity_type VARCHAR(20) NOT NULL CHECK (activity_type IN ('CALL','VISIT','NOTICE','LEGAL')),
  outcome       TEXT,
  promise_to_pay_date DATE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ========== TRIGGER: status history ==========
CREATE FUNCTION log_app_status() RETURNS trigger
LANGUAGE plpgsql SET search_path = loan, public AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    INSERT INTO application_status_history (application_id, new_status)
    VALUES (NEW.application_id, NEW.status);
  ELSIF NEW.status IS DISTINCT FROM OLD.status THEN
    INSERT INTO application_status_history (application_id, old_status, new_status)
    VALUES (NEW.application_id, OLD.status, NEW.status);
  END IF;
  RETURN NULL;
END $$;

CREATE TRIGGER trg_app_status AFTER INSERT OR UPDATE ON loan_application
FOR EACH ROW EXECUTE FUNCTION log_app_status();

CREATE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END $$;

CREATE TRIGGER trg_app_touch BEFORE UPDATE ON loan_application
FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

-- ========== INDEXES ==========
CREATE INDEX ix_address_customer   ON customer_address (customer_id);
CREATE INDEX ix_income_customer    ON customer_income (customer_id);
CREATE INDEX ix_customer_mobile    ON customer (mobile);
CREATE INDEX ix_app_status         ON loan_application (status, product_type);
CREATE INDEX ix_app_branch         ON loan_application (branch_id);
CREATE INDEX ix_party_customer     ON application_party (customer_id);
CREATE INDEX ix_collateral_app     ON collateral (application_id);
CREATE INDEX ix_document_app       ON document (application_id);
CREATE INDEX ix_credit_app         ON credit_report (application_id);
CREATE INDEX ix_decision_app       ON credit_decision (application_id);
CREATE INDEX ix_history_app        ON application_status_history (application_id);
CREATE INDEX ix_schedule_due       ON repayment_schedule (due_date) WHERE status IN ('PENDING','PARTIAL','OVERDUE');
CREATE INDEX ix_payment_loan       ON payment (loan_id);
CREATE INDEX ix_alloc_payment      ON payment_allocation (payment_id);
CREATE INDEX ix_charge_loan        ON loan_charge (loan_id);
CREATE INDEX ix_collection_loan    ON collection_activity (loan_id);

-- ========== VIEW: overdue loans ==========
CREATE VIEW v_overdue_loans AS
SELECT a.loan_id, a.loan_account_no, l.product_type,
       SUM(s.principal_due - s.principal_paid + s.interest_due - s.interest_paid) AS overdue_amount,
       CURRENT_DATE - MIN(s.due_date) AS days_past_due
FROM loan_account a
JOIN loan_application l USING (application_id)
JOIN repayment_schedule s USING (loan_id)
WHERE s.due_date < CURRENT_DATE AND s.status NOT IN ('PAID','WAIVED')
GROUP BY a.loan_id, a.loan_account_no, l.product_type;

-- ========== SAMPLE PRODUCTS (placeholder values, replace with your policy) ==========
INSERT INTO loan_product
 (product_code, product_type, name, is_secured, min_amount, max_amount,
  min_tenure_months, max_tenure_months, base_interest_rate, max_ltv_pct)
VALUES
 ('HL01','HOME','Home Loan',TRUE,500000,50000000,60,360,8.500,80),
 ('VL01','VEHICLE','Vehicle Loan',TRUE,50000,5000000,12,84,9.500,85),
 ('LAP01','LAP','Loan Against Property',TRUE,500000,30000000,36,180,10.500,65),
 ('SME01','SME','SME Business Loan',FALSE,100000,20000000,12,84,14.000,NULL),
 ('PL01','PERSONAL','Personal Loan',FALSE,50000,4000000,12,60,12.500,NULL);

COMMIT;
