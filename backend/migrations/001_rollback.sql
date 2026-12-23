-- Rollback for migration 001.
-- WARNING: destructive. Do not execute without explicit approval.
-- Drops only the loan schema; public.users and public.token_blocklist are untouched.
DROP SCHEMA loan CASCADE;
