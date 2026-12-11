"""
Personal Finance Management System (PFMS)
Account model

Purpose:
    Defines the account table in the application schema: the columns, their
    types, and the database-level guarantees: not-null columns, unique names,
    two CHECK constraints (Primary equals Salary; a Salary account must be
    active) and a partial unique index allowing only one Primary and Salary
    account.

Notes:
    The business rules (ACC-R1 to ACC-R14) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
"""

# Third-party imports
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Enum,
    Identity,
    Index,
    String,
    text,
    true,
)

# Mapped types a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the application schema.
from app.database.base import Base

# Allowed values for the account type (rule ACC-R7).
from app.enums.account.account_type import AccountType


class Account(Base):
    """Account table in the application schema."""

    __tablename__ = "account"
    __table_args__ = (
        # Primary and Salary are always equal and move together (rule ACC-R10).
        CheckConstraint(
            "is_primary = is_salary_account",
            name="primary_equals_salary",
        ),
        # A Primary and Salary account must always be active (rule ACC-R2).
        CheckConstraint(
            "NOT is_salary_account OR is_active",
            name="salary_account_active",
        ),
        # At most one account can hold the Primary and Salary status
        # (rules ACC-R1 and ACC-R9). The index covers only rows where the flag
        # is true, so any number of accounts can have it false.
        Index(
            "ux_account_one_salary_holder",
            "is_salary_account",
            unique=True,
            postgresql_where=text("is_salary_account = true"),
        ),
    )

    # Primary key column: a 64-bit integer that auto-increments.
    account_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Name column: up to 18 characters, unique after cleaning (rules ACC-R5, ACC-R6).
    account_name: Mapped[str] = mapped_column(
        String(18),
        nullable=False,
        unique=True,
    )

    # Type column: an enum that can only take values defined in AccountType.
    account_type: Mapped[AccountType] = mapped_column(
        Enum(
            AccountType,
            name="account_type_enum",
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
    )

    # Primary flag: set together with is_salary_account on exactly one active account.
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # Salary flag: always set together with is_primary (rule ACC-R10).
    is_salary_account: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # Active flag: a new account is always created as active (rule ACC-R8).
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true(),
    )
