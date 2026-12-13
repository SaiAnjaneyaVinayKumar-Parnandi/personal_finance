"""
Personal Finance Management System (PFMS)
Sub-category model

Purpose:
    Defines the sub_category table in the finance schema: the columns, their
    types, and the database-level guarantees: a foreign key to category, a
    name that is unique within its category, and a not-null active flag that
    defaults to true.

Notes:
    The business rules (SUB-R1 to SUB-R9) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
    Deleting or truncating sub-categories is never allowed (rule SUB-R8 and
    COM-R2): pf_user is not granted DELETE, and triggers added in a separate
    migration block DELETE and TRUNCATE for every role.
"""

# Third-party imports
# Column types, the foreign key and unique constraint, the identity
# (auto-increment) setting, and the SQL TRUE used as the server default.
from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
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


class SubCategory(Base):
    """Sub-category table in the finance schema."""

    __tablename__ = "sub_category"
    __table_args__ = (
        # A name is unique within its category; the same name may exist under
        # another category (rule SUB-R4).
        UniqueConstraint(
            "category_id",
            "sub_category_name",
        ),
    )

    # Primary key: a 64-bit integer that the database always generates itself.
    sub_category_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Name column: up to 50 characters (rule SUB-R2); unique per category (SUB-R4).
    sub_category_name: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
    )

    # The category this sub-category belongs to (rule SUB-R3). RESTRICT states
    # that a category with sub-categories can never be deleted.
    category_id: Mapped[int] = mapped_column(
        BigInteger(),
        ForeignKey("finance.category.category_id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Active flag: defaults to true, so a new sub-category starts active (rule SUB-R9).
    is_active: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        server_default=true(),
    )
