"""
Personal Finance Management System (PFMS)
Shared Pytest fixtures

Purpose:
    Gives every test a database session and an API client that both use the
    test database (DB_TEST_NAME), never the dev database.

Isolation:
    pf_user has no DELETE privilege, so tests cannot clean up after themselves.
    Instead, each test runs inside one outer transaction that is rolled back
    when the test ends. The service's commit() and rollback() calls become
    savepoints inside that transaction, so nothing a test writes is kept.

Notes:
    Identity values (account_id) still advance on rollback, so tests must
    never assume a particular id; use the id returned by the API.
"""

# Third-party imports
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

# Local imports
from app.core.config import get_settings
from app.database.session import get_db
from app.main import app

SETTINGS = get_settings()

# Same runtime role as the API (pf_user), but pointed at the test database.
TEST_URL = URL.create(
    drivername="postgresql+psycopg",
    username=SETTINGS.db_user,
    password=SETTINGS.db_password.get_secret_value(),
    host=SETTINGS.db_host,
    port=SETTINGS.db_port,
    database=SETTINGS.db_test_name,
)


@pytest.fixture(scope="session")
def engine():
    """One engine for the whole test run, connected to the test database."""
    # Guard: stop at once if the test database name matches the dev database.
    if SETTINGS.db_test_name == SETTINGS.db_name:
        raise RuntimeError("DB_TEST_NAME must differ from DB_NAME")

    test_engine = create_engine(TEST_URL, pool_pre_ping=True)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db_session(engine):
    """A session inside an outer transaction that is rolled back after the test."""
    connection = engine.connect()
    outer_transaction = connection.begin()

    # create_savepoint: the service's commit()/rollback() work on a savepoint,
    # so the outer transaction stays open until the test ends.
    session = Session(
        bind=connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    """API client whose routes use the test session instead of get_db."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
