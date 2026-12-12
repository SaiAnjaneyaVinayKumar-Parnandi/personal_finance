# Changelog

All notable changes to the Personal Finance Management System (PFMS) are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Project setup: Python `.gitignore` with PFMS rules (`.env`, `backup/`, `data/`, `*.dump`).
- `requirements.txt` with pinned package versions.
- `.env.example` configuration template (no real values).
- MIT License and README.
- README with project overview, build cycle, tech stack, structure and the 18-table data model.
- `backend/scripts/setup_database.py`: creates the roles (`pf_admin`, `pf_user`) and the dev and test databases from `.env` settings (psycopg 3).
- `backend/scripts/setup_schema.py`: creates the `finance` schema in both databases and default privileges for `pf_user` (SELECT, INSERT, UPDATE only; DELETE is never granted).
- `backend/app/core/config.py`: application settings read from `.env` (pydantic-settings, passwords as `SecretStr`).
- `backend/app/database/base.py`: declarative base with the application schema and constraint naming rules.
- `backend/app/database/session.py`: engine (psycopg 3, runtime role `pf_user`) and per-request session.
- `pyproject.toml`: Ruff settings (`backend` as first-party source, import sorting).
- Alembic set up: migrations run as the owner role (`pf_admin`) with the URL built from `.env`; an `include_name` filter limits autogenerate to the application schema and skips `alembic_version`.
- Account rules (`documentation/rules/01_account_rules.md`, ACC-R1 to ACC-R14).
- `AccountType` enum and the `Account` model, with two CHECK constraints and a partial unique index.
- Migration `53422a095225`: account table and `account_type_enum` (downgrade also drops the type).
- Reference SQL: `database/tables/00_enums.sql`, `database/tables/01_account.sql`.
- Ruff: `alembic` marked as third-party for import sorting.
- Account rules ACC-R15 (no double activate/deactivate) and ACC-R16 (only the holder gives up the status; the holder cannot receive it again).
- Account schemas with a reusable `CleanAccountType` (Annotated + BeforeValidator).
- Account exceptions by error type; every message starts with its rule id.
- Account service (ACC-R1 to ACC-R16), with duplicate-name protection on commit (IntegrityError becomes a 409).
- Account router with a shared `SessionDep`, and `main.py` with CORS.
- Settings: application name, version and CORS origins now read from `.env`.