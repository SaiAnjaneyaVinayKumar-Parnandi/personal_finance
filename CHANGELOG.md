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
- Manual account test sheet (`documentation/testcases/Account_Test_Cases.xlsx`): ACC-TC-001 to ACC-TC-040, all pass (ACC-TC-038 covered in Pytest).
- Pytest setup: `conftest.py` with the test database (`personal_finance_test`, built by Alembic), each test isolated in a rolled-back transaction (savepoints, so no DELETE is needed), and smoke tests for the isolation.
- Account Pytest suite: 41 tests named after their ACC-TC ids, including ACC-R14 (reachable on an empty database) and a check that the database itself refuses an inactive holder.
- Frontend (`frontend/`, Node.js + Express + EJS): its own `.env`, a home page, and the Accounts pages: menu, view all, view one, create, and update (activate, deactivate, salary status, type). Routes and the FastAPI service calls are split into `routes/` and `services/`, like the backend.
- Real account data: the 5 accounts from the old system loaded into `personal_finance`, keeping their original ids.
- Migration `264b2d023b91`: triggers block DELETE and TRUNCATE on `finance.account` for every role, including the owner (ACC-TC-039 and ACC-TC-040 pass).
- Reference SQL: `database/triggers/01_account.sql` (generated from the migration) and `database/grants/01_account.sql` (from the live database).
- Common rules (`documentation/rules/00_common_rules.md`): COM-R1 name cleaning, COM-R2 no delete or truncate, COM-R3 rule id in every message.
- Shared name helper `backend/app/helpers/names.py` (`clean_name`): trim, single spaces, InitCap (also after `-` and `/`), known abbreviations in capitals (EMI, LIC, SIP, HDFC, SBI, IPPB); 17 unit tests.
- Category rules (`documentation/rules/02_category_rules.md`, CAT-R1 to CAT-R7).
- Category module (backend): model, migration `c6ad8148ec9d`, schemas, exceptions, service with shared name validation, and router (list, view, create, activate, deactivate, rename).
- Category tests: manual sheet (`Category_Test_Cases.xlsx`, CAT-TC-001 to CAT-TC-030, all pass) and a Pytest suite (31 tests).
- Categories frontend (Node.js + Express + EJS): menu, view all, view one, create, and update (activate, deactivate, rename).
- Real category data: the 37 categories from the old system loaded in InitCap, keeping their original ids.
- Migration `b03eb8e4d16f`: triggers block DELETE and TRUNCATE on `finance.category` (reusing the shared trigger function).
- Reference SQL: `database/tables/02_category.sql`, `database/triggers/02_category.sql`, `database/grants/02_category.sql`.
- Project reference sheet (`documentation/requirement_documents/PFMS_Project_Reference.xlsx`): all 18 tables in V1, Node.js frontend.
- Sub-category rules (`documentation/rules/03_sub_category_rules.md`, SUB-R1 to SUB-R9).
- Sub-category module (backend): model, migration `331decd10a96`, schemas, exceptions, service (activate, deactivate, rename, move) and router. A sub-category can only be created, activated or moved under an active category (SUB-R3).
- Sub-category tests: manual sheet (`Sub_Category_Test_Cases.xlsx`, SUB-TC-001 to SUB-TC-041, all pass) and a Pytest suite (40 tests).
- Sub-categories frontend (Node.js + Express + EJS): menu, view all (with category names), view one, create, and update (activate, deactivate, rename, move). Views are grouped in per-module folders.
- Real sub-category data: 106 sub-categories from the old system loaded in InitCap, numbered 1 to 106, keeping their category links (old ARREARS and BONUS not loaded).
- Migration `f876fde54cfb`: triggers block DELETE and TRUNCATE on `finance.sub_category` (reusing the shared trigger function; SUB-TC-040 and SUB-TC-041 pass).
- Reference SQL: `database/tables/03_sub_category.sql`, `database/triggers/03_sub_category.sql`, `database/grants/03_sub_category.sql`.
- Payment mode rules (`documentation/rules/04_payment_mode_rules.md`, PM-R1 to PM-R6): seven fixed modes (UPI, Debit Card, Credit Card, Bank Transaction, Bank Transfer, Cash, Cheque); no create or rename; activate and deactivate only.
- `PaymentModeType` enum and the `PaymentMode` model (native enum name, unique constraint).
- Migration `643020e18946`: payment_mode table and `payment_mode_name_enum` (downgrade also drops the type).
- Payment mode module (backend): schemas, exceptions, service (list, get, activate, deactivate) and router; every message starts with its rule id.
- Payment mode tests: manual sheet (`Payment_Mode_Test_Cases.xlsx`, PM-TC-001 to PM-TC-022, all pass) and a Pytest suite (22 tests; the seven modes are loaded inside each rolled-back test, because payment modes cannot be created through the API).
- Payment modes frontend (Node.js + Express + EJS): menu, view all, view one, and update (activate, deactivate). There is no create page.
- Real payment mode data: the seven fixed modes loaded with SQL, numbered 1 to 7 (the five modes of the old system plus Debit Card and Credit Card).
- Migration `f5bbbe3dd9e4`: triggers block DELETE and TRUNCATE on `finance.payment_mode` (reusing the shared trigger function; PM-TC-021 and PM-TC-022 pass).
- Reference SQL: `database/tables/04_payment_mode.sql`, `database/triggers/04_payment_mode.sql`, `database/grants/04_payment_mode.sql`; `payment_mode_name_enum` added to `database/tables/00_enums.sql`.
- Real sub-category added through the new create page: Dental (id 107) under Medical.
- Merchant rules (`documentation/rules/05_merchant_rules.md`, MER-R1 to MER-R10): name required, location optional (blank becomes NULL), name and location unique together (NULL counts as a value), activate, deactivate, rename, change location, change both, and no delete or truncate.
- Merchant text cleaner `clean_merchant_text` in `backend/app/helpers/names.py`: a letter after an apostrophe stays in lower case (`Domino's`), and a word with an apostrophe is never an abbreviation; unit tests added.
- Migration `a6b2be1b4aae`: merchant table with a unique constraint on name and location that treats NULLs as equal.
- Merchant module (backend): model, schemas, exceptions, service and router (list, view, create, activate, deactivate, rename, change location, change both); every message starts with its rule id.
- Merchant tests: manual sheet (`Merchant_Test_Cases.xlsx`, MER-TC-001 to MER-TC-067, all pass) and a Pytest suite (65 tests; MER-TC-066 and MER-TC-067 run as `pf_user`, and the trigger message for the owner is checked by hand).
- Merchants frontend (Node.js + Express + EJS): menu, view all, view one, create, and update (activate, deactivate, rename, change location, change both; a blank location clears it).
- Real merchant data: the 22 merchants from the old system loaded with SQL in cleaned form, numbered 1 to 22 (the manual-test rows were removed first).
- Migration `5ceccb4d2fa2`: triggers block DELETE and TRUNCATE on `finance.merchant` (reusing the shared trigger function; MER-TC-066 and MER-TC-067 pass).
- Reference SQL: `database/tables/05_merchant.sql`, `database/triggers/05_merchant.sql`, `database/grants/05_merchant.sql`.
- Budget rules (`documentation/rules/06_budget_rules.md`, BUD-R1 to BUD-R11): one planned amount per category per month, a line can only be created for the next calendar month, remarks cleaned, the month must be 1 to 12, and a budget line is never updated, deleted or truncated (insert only).
- Migration `ec143976910c`: budget table with a unique line per month, year, category and sub-category (NULL counts as a value), and checks for month 1 to 12 and an amount above 0.
- Budget module (backend): model, schemas, exceptions, service (create a line, view a month) and router; every message starts with its rule id. Create checks the next month, the amount (above 0, at most 2 decimals, at most 9999999999.99), the remarks length and an active category, and refuses a duplicate line.
- Budget tests: manual sheet (`Budget_Test_Cases.xlsx`, BUD-TC-001 to BUD-TC-045, all pass; two defects found and fixed: an amount above the column size gave a 500 error, and one message ended with a full stop) and a Pytest suite (47 tests; BUD-TC-043 to BUD-TC-045 run as `pf_user`, and the trigger messages for the owner are checked by hand).
- Budgets frontend (Node.js + Express + EJS): menu, create (category picked by name from a drop-down of active categories) and view by month (category names, total and an empty-month message). The home page now has a Financial Planning Data section.
- Budget starts empty: no old data is loaded, and the test lines were truncated before the protection migration.
- Migration `dd612a52d902`: triggers block UPDATE, DELETE and TRUNCATE on `finance.budget` for every role, including the owner; UPDATE is revoked from `pf_user`; new trigger function `finance.block_update()` (BUD-TC-043 to BUD-TC-045 pass).
- Reference SQL: `database/tables/06_budget.sql`, `database/triggers/06_budget.sql`, `database/grants/06_budget.sql`.

### Changed
- Test client dependency switched from `httpx` to `httpx2` (Starlette deprecated `httpx` for TestClient); unused `httpcore` removed.
- `SessionDep` moved from the Account router to `backend/app/database/session.py`, so every router shares it.
- Alembic `env.py`: migrations use `public` as the default schema, so tables in `finance` are detected by name (autogenerate had reported existing tables as missing).
- Known abbreviations in `clean_name` extended to DTH, SMS, IT, FD, MF, RD, OTT and ATM (whole words only); 8 new unit tests, and the common rules updated.
- Sub-category create and update pages: the category is now picked by name from a drop-down of active categories (the form still sends the category id), instead of typing a Category ID.
- Known abbreviations in `clean_name` extended with HP, TGSPDCL and HMWSSB (used by merchant names such as HP Petrol Pump, TGSPDCL (Electricity) and HMWSSB (Water)); 3 new unit tests, and the common rules updated.
- Project reference sheet: Merchant marked V1 - Done with the `location` column added, Budget marked V1 - In progress, and Merchant added to the module lists.
- Project reference sheet: Budget marked V1 - Done and Insurance marked V1 - In progress; Budget added to the module lists.