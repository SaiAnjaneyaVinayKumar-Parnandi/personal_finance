"""
Personal Finance Management System (PFMS)
Database engine and sessions

Purpose:
    Creates the connection to PostgreSQL and provides a database session
    for each request. The application connects as the restricted runtime
    role, never as the owner role.

Security:
    The connection details come from the settings. The password is read
    only when the connection is created and is never printed or logged.
"""

# Standard library imports
from collections.abc import Iterator

# Attaches extra information (here, how to get a session) to a type.
from typing import Annotated

# Third-party imports
# Depends tells FastAPI to call get_db and pass the session to the endpoint.
from fastapi import Depends

# Creates the connection to PostgreSQL.
from sqlalchemy import create_engine

# Builds the connection address from separate parts, so special characters
# in the password are handled safely.
from sqlalchemy.engine import URL

# Creates sessions (sessionmaker) and names their type (Session).
from sqlalchemy.orm import Session, sessionmaker

# Local imports
# Settings, so the connection details are read from .env and never typed in by hand.
from app.core.config import get_settings

# Load the settings once, so the connection details come from .env.
SETTINGS = get_settings()

# Build the address from separate parts, so special characters in the
# password cannot break it.
CONN_URL = URL.create(
    drivername="postgresql+psycopg",
    username=SETTINGS.db_user,
    password=SETTINGS.db_password.get_secret_value(),
    host=SETTINGS.db_host,
    port=SETTINGS.db_port,
    database=SETTINGS.db_name,
)

# One engine for the whole application. It keeps a pool of connections and
# checks each one before use, so a connection closed while idle is replaced.
ENGINE = create_engine(CONN_URL, pool_pre_ping=True)

# Creates one session per request. Nothing is saved until commit() is called,
# so a rule that fails halfway leaves no partial changes.
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False)


def get_db() -> Iterator[Session]:
    """Give each request its own database session and always close it afterwards."""
    db = SessionLocal()
    try:
        # yield hands the session to the endpoint; finally runs when the request
        # ends, even if an error occurred.
        yield db
    finally:
        db.close()


# A database session for one request: the type is Session, and FastAPI gets
# it from get_db. Declared once here so every router can reuse it.
SessionDep = Annotated[Session, Depends(get_db)]
