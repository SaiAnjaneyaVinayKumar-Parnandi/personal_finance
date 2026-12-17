"""
Personal Finance Management System (PFMS)
Merchant model

Purpose:
    Defines the merchant table in the finance schema: the columns, their
    types, and the database-level guarantees: a required name of at most 50
    characters, an optional location of at most 80 characters, a name and
    location pair that is unique (a missing location counts as a value, so
    two merchants with the same name and no location are duplicates), and a
    not-null active flag that defaults to true.

Notes:
    The business rules (MER-R1 to MER-R10) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
    Deleting or truncating merchants is never allowed (rule MER-R9 and
    COM-R2): pf_user is not granted DELETE, and triggers added in a separate
    migration block DELETE and TRUNCATE for every role.
"""

# Third-party imports
# Column types, unique constraint, the identity
# (auto-increment) setting, and the SQL TRUE used as the server default.
from sqlalchemy import (
    BigInteger,
    Boolean,
    Identity,
    String,
    UniqueConstraint,
    true,
)

# Mapped gives a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the finance schema.
from app.database.base import Base


class Merchant(Base):
    """Merchant table in the finance schema."""

    __tablename__ = "merchant"
    __table_args__ = (
        # A name and location pair is unique: the same name may exist with
        # another location. A missing location (NULL) counts as a value, so two
        # merchants with the same name and no location are duplicates
        # (rule MER-R4).
        UniqueConstraint(
            "merchant_name", "location", postgresql_nulls_not_distinct=True
        ),
    )

    # Primary key: a 64-bit integer that the database always generates itself.
    merchant_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Name column: required, up to 50 characters (rule MER-R2); unique together
    # with the location (rule MER-R4).
    merchant_name: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
    )

    # Location column: optional, up to 80 characters (rule MER-R3); a blank
    # location is stored as NULL, and NULL counts as a value in the unique
    # constraint (rule MER-R4).
    location: Mapped[str | None] = mapped_column(
        String(length=80),
    )

    # Active flag: defaults to true, so a new merchant starts active (rule MER-R5).
    is_active: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        server_default=true(),
    )
