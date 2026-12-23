-- Migration 004: make the already-applied sequence match migration 001.
-- Application numbers start at LE-000123 on fresh installs and on this database.
-- Non-destructive; no table data is modified.
BEGIN;

ALTER SEQUENCE loan.application_no_seq START WITH 123 RESTART WITH 123;

COMMIT;
