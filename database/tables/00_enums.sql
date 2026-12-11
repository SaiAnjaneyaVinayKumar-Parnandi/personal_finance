-- ==========================================================
-- PFMS reference SQL: enum types in the finance schema
-- Generated from the live database after the migrations.
-- For reading only; Alembic migrations are the source of truth.
-- ==========================================================

CREATE TYPE finance.account_type_enum AS ENUM ('Savings', 'Physical Cash');