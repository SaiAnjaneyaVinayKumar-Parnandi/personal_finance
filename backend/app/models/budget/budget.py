"""
Personal Finance Management System (PFMS)
Budget model

Purpose:
    Defines the budget table in the finance schema: the columns, their
    types, and the database-level guarantees: a budget month from 1 to 12, a
    budget year, a required category, an optional sub-category (always empty
    in version 1), a planned amount greater than 0 with at most 2 decimal
    places, optional remarks of at most 200 characters, and a combination of
    budget month, budget year, category and sub-category that is unique (a
    missing sub-category counts as a value, so a category has only one line
    per budget month).

Notes:
    The business rules (BUD-R1 to BUD-R11) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
    A budget line is insert-only (rule BUD-R7 and COM-R2): pf_user is granted
    only SELECT and INSERT, and triggers added in a separate migration block
    UPDATE, DELETE and TRUNCATE for every role.
"""

# Standard library imports
# Decimal: the Python type for an exact money amount (Numeric returns it).
from decimal import Decimal

# Third-party imports
# Column types, the check, foreign key and unique constraints, and the
# identity (auto-increment) setting.
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)

# Mapped gives a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the finance schema.
from app.database.base import Base


class Budget(Base):
    """Budget table in the finance schema."""

    __tablename__ = "budget"
    __table_args__ = (
        # Budget month is from 1 to 12 (rule BUD-R3).
        CheckConstraint(
            "budget_month >=1 and budget_month <= 12",
            name="month_1_to_12",
        ),
        # Planned amount is always greater than 0 (rule BUD-R5).
        CheckConstraint("planned_amount > 0", name="amount_gt_0"),
        # The budget month, budget year, category and sub-category are unique
        # together. A missing sub-category (NULL) counts as a value, so a
        # category has only one line per budget month (rule BUD-R4).
        UniqueConstraint(
            "budget_month",
            "budget_year",
            "category_id",
            "sub_category_id",
            postgresql_nulls_not_distinct=True,
        ),
    )

    # Primary key: a 64-bit integer that the database always generates itself.
    budget_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Budget month: 1 to 12 (rule BUD-R3), named by the CHECK above.
    budget_month: Mapped[int] = mapped_column(
        Integer(),
        nullable=False,
    )

    # Budget year: the year of the budget month (rule BUD-R3); January 2027 is
    # planned in December 2026 (rule BUD-R10).
    budget_year: Mapped[int] = mapped_column(
        Integer(),
        nullable=False,
    )

    # Category column: required and must exist (rule BUD-R6). RESTRICT means a
    # category with budget lines can never be deleted.
    category_id: Mapped[int] = mapped_column(
        BigInteger(),
        ForeignKey("finance.category.category_id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Sub-category column: optional. Always empty in version 1 (rule BUD-R1);
    # NULL counts as a value in the unique constraint (rule BUD-R4).
    sub_category_id: Mapped[int | None] = mapped_column(
        BigInteger(),
        ForeignKey("finance.sub_category.sub_category_id", ondelete="RESTRICT"),
    )

    # Planned amount: required, greater than 0 (rule BUD-R5), at most 2
    # decimal places.
    planned_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Remarks: optional free text of up to 200 characters (rule BUD-R9); a
    # blank remark is stored as NULL.
    remarks: Mapped[str | None] = mapped_column(
        String(length=200),
    )
