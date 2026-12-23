-- Migration 003: JWT revocation store for loan.app_user identities.
-- Mirrors public.token_blocklist but references only loan.app_user.
-- Non-destructive; public tables are untouched.
BEGIN;
SET LOCAL search_path TO loan, public;

CREATE TABLE token_blocklist (
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jti        VARCHAR(64) NOT NULL UNIQUE,
  user_id    BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
  revoked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ NULL
);

CREATE INDEX ix_loan_token_blocklist_jti ON token_blocklist (jti);
CREATE INDEX ix_loan_token_blocklist_user_id ON token_blocklist (user_id);

COMMIT;
