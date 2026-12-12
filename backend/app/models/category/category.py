"""
Personal Finance Management System (PFMS)
Category model

Purpose:
    Defines the category table in the finance schema: the columns, their types,
    and the database-level guarantees: a not-null unique name and a not-null
    active flag that defaults to true.

Notes:
    The business rules (CAT-R1 to CAT-R7) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
    Deleting or truncating categories is never allowed (rule CAT-R5): pf_user
    is not granted DELETE, and triggers added in a separate migration block
    DELETE and TRUNCATE for every role.
"""

# Third-party imports
# Column types, the identity (auto-increment) setting, and the SQL TRUE
# used as the server default.
from sqlalchemy import (
    BigInteger,
    Boolean,
    Identity,
    String,
    true,
)

# Mapped gives a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the finance schema.
from app.database.base import Base


class Category(Base):
    """Category table in the finance schema."""

    __tablename__ = "category"

    # Primary key: a 64-bit integer that the database always generates itself.
    category_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Name column: up to 50 characters (rule CAT-R2), unique (rule CAT-R3).
    category_name: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        unique=True,
    )

    # Active flag: defaults to true, so a new category starts active (rule CAT-R6).
    is_active: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        server_default=true(),
    )
