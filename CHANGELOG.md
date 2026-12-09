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