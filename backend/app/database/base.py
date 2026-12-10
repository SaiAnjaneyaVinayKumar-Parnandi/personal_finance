"""
Personal Finance Management System (PFMS)
Database base class

Purpose:
    Defines the base class that every table inherits from. It places all
    tables in the application schema (DB_SCHEMA in .env) and gives every
    constraint and index a predictable name, so migrations are stable and
    readable.

Notes:
    The schema name comes from the settings, never from a hard-coded value.
"""

# Holds the schema name and the naming rules for constraints and indexes.
from sqlalchemy import MetaData

# Parent class for the project's base class, which every table inherits from.
from sqlalchemy.orm import DeclarativeBase

# Local imports
# Settings, so the schema name is read from .env and never typed in by hand.
from app.core.config import get_settings

# Naming rules for constraints and indexes, so Alembic generates
# the same readable names every time.
CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Metadata shared by every table. The schema name is read from the settings,
# and the naming rules come from CONVENTION.
METADATA = MetaData(
    schema=get_settings().db_schema,
    naming_convention=CONVENTION,
)


class Base(DeclarativeBase):
    """Base class for all tables in the application schema."""

    # Use our metadata, so every table lands in the application schema with named constraints.
    metadata = METADATA
