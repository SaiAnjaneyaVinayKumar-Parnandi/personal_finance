# Personal Finance Management System (PFMS)

![Python](https://img.shields.io/badge/Python-3.14-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-blue)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)

A personal finance application built one feature at a time, where every table is governed by a written set of business rules before any code is written.

---

## Overview

PFMS tracks my own household finances: accounts, budgets, insurance, investments, loans, utilities, day-to-day transactions, physical cash, savings set aside, and a few routine activities such as the daily milk supply, gas cylinder changes, and bike fuel and maintenance.

It is also a learning project. I am building it to strengthen my Python, backend, database, and data skills, and every feature is developed end to end before the next one starts.

---

## How This Project Is Built

Each feature (one table and everything around it) follows the same cycle:

1. **Business rules first.** The rules for the table are written in `documentation/rules/` and numbered (R1, R2, ...).
2. **Backend.** Model, migration, schema, service (where the rules live), and API endpoint.
3. **Tests.** Every rule is covered by at least one test, run against a separate test database. Manual test cases are kept in `documentation/testcases/`.
4. **Frontend.** A React screen for the feature.
5. **Clean-up and real data.** Test data is removed and the real data is entered through the application.
6. **Protection.** Database triggers and revoked permissions so that no row can be deleted or truncated.
7. **Commit and document.** The work is committed to Git, and interview questions and answers are kept in a separate private notes repository.

---

## Tech Stack

**Core (used from the first feature)**

| Area | Technology |
|------|------------|
| Language | Python |
| Environment and packages | venv, pip, requirements.txt |
| Backend framework | FastAPI, Uvicorn |
| Data validation | Pydantic |
| ORM and migrations | SQLAlchemy, Alembic |
| Database | PostgreSQL (psycopg 3) |
| API documentation | Swagger UI / OpenAPI (built into FastAPI) |
| Configuration | pydantic-settings (reads `.env`) |
| Logging | Loguru |
| Testing | Pytest |
| Code quality | Black, Ruff |
| Frontend | React with Vite (REST API calls) |
| Version control | Git, GitHub |

**Added only when a feature needs it**

- Database triggers, trigger functions, and views
- Pandas, NumPy, and statistics for budget variance and spending analysis
- Scikit-learn for analytics where it genuinely fits
- Authentication with OAuth2 and JWT

---

## Repository Structure

```text
personal_finance/
├── .venv/                   # Virtual environment (not committed)
├── .env                     # Local secrets (not committed)
├── .env.example             # Template for .env
├── .gitignore
├── requirements.txt
├── CHANGELOG.md
├── LICENSE
├── README.md
│
├── backend/
│   ├── app/
│   │   ├── core/            # Settings and logging
│   │   ├── database/        # Engine, session, base class
│   │   ├── enums/           # <feature>/
│   │   ├── exceptions/      # <feature>/
│   │   ├── models/          # <feature>/
│   │   ├── schemas/         # <feature>/
│   │   ├── services/        # <feature>/  (business rules live here)
│   │   ├── routers/         # <feature>/
│   │   └── main.py
│   ├── alembic/             # Database migrations
│   └── tests/               # Mirrors the app structure
│
├── database/
│   ├── tables/              # Reference SQL generated from the live database
│   └── views/               # Reference SQL for views
│
├── frontend/                # React application
│
└── documentation/
    ├── rules/               # Business rules per table
    └── *.xlsx               # Project reference and test cases
```

Folders are created only when the first feature that needs them is built.

---

## Data Model

The model has 18 tables in five groups. The detailed columns, constraints, and rules for each table are defined in `documentation/rules/` when the feature is built. A table may be dropped if it turns out not to be needed.

| Group | Tables |
|-------|--------|
| Master | account, category, sub_category, payment_mode, merchant |
| Financial Planning | budget, insurance, investment, loan, utility |
| Core Financial Transaction | financial_transaction, hard_cash_transaction |
| Operational Activity Log | milk_supply_log, gas_cylinder_log, bike_fuel_log, engine_oil_log, bike_maintenance_log |
| Reserve Planning | reserve_transaction |

---

## Feature Status

| # | Group | Feature | Status |
|---|-------|---------|--------|
| 1 | Master | account | Not started |
| 2 | Master | category | Not started |
| 3 | Master | sub_category | Not started |
| 4 | Master | payment_mode | Not started |
| 5 | Master | merchant | Not started |
| 6 | Financial Planning | budget | Not started |
| 7 | Financial Planning | insurance | Not started |
| 8 | Financial Planning | investment | Not started |
| 9 | Financial Planning | loan | Not started |
| 10 | Financial Planning | utility | Not started |
| 11 | Core Financial Transaction | financial_transaction | Not started |
| 12 | Core Financial Transaction | hard_cash_transaction | Not started |
| 13 | Operational Activity Log | milk_supply_log | Not started |
| 14 | Operational Activity Log | gas_cylinder_log | Not started |
| 15 | Operational Activity Log | bike_fuel_log | Not started |
| 16 | Operational Activity Log | engine_oil_log | Not started |
| 17 | Operational Activity Log | bike_maintenance_log | Not started |
| 18 | Reserve Planning | reserve_transaction | Not started |

Status values: Not started, Rules defined, In progress, Done.

---

## Development Principles

- Business rules are written and numbered before implementation.
- Business rules live in the service layer, and the database enforces what it can (uniqueness, constraints, relationships).
- Each rule maps to a named exception and at least one test.
- Tests use a separate database, so real data is never touched.
- No table allows rows to be deleted; master rows are deactivated instead.
- Features are finished completely, backend to frontend, before moving on.
- Each rule raises a typed exception (not found, conflict or validation) whose message names the rule id, and is covered by at least one test.

---

## Getting Started

Setup and run instructions will be added once the first feature (account) is working end to end.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).