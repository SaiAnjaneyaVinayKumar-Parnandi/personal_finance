"""
Personal Finance Management System (PFMS)
Insurance model

Purpose:
    Defines the insurance table in the finance schema: the columns, their
    types, and the database-level guarantees: a required policy name, a fixed
    insurance type and premium frequency (enums), a unique policy number, a
    premium amount greater than 0 with at most 2 decimal places, a required
    start date and last payment date, optional premium end date, maturity
    date and next due date, dates that stay in order (last payment not before
    the start date, next due date after the last payment, premium end date not
    before the next due date, maturity date not before the premium end date),
    an optional grace period from 0 to 90 days, an auto debit flag,
    system-written remarks of at most 200 characters, and an active flag.

Notes:
    The business rules (INS-R1 to INS-R20) are enforced in the service layer.
    The database repeats the ones it can guarantee on its own, as a safety net.
    A policy keeps only its current status: the history of each payment comes
    later from the Transactions module (rule INS-R1). The remarks are written
    by the application only (rule INS-R14). A policy is never deleted or
    truncated (rules INS-R19 and COM-R2): it is deactivated instead, and
    triggers added in a separate migration block DELETE and TRUNCATE for every
    role. Unlike Budget, UPDATE stays allowed, because the payment dates and
    some columns change.
"""

# Standard library imports
# date: the Python type of a calendar date column.
from datetime import date

# Decimal: the Python type for an exact money amount (Numeric returns it).
from decimal import Decimal

# Third-party imports
# Column types, the check constraint, the identity (auto-increment) setting,
# and true() and false() for the boolean defaults.
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    Enum,
    Identity,
    Integer,
    Numeric,
    String,
    false,
    true,
)

# Mapped gives a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the finance schema.
from app.database.base import Base

# Allowed values for the insurance types (rule INS-R3).
from app.enums.insurance.insurance_type import InsuranceType

# Allowed values for premium frequency types (rule INS-R6).
from app.enums.insurance.premium_frequency import PremiumFrequency


class Insurance(Base):
    """Insurance table in the finance schema."""

    __tablename__ = "insurance"
    __table_args__ = (
        # Premium amount is always greater than 0 (rule INS-R5).
        CheckConstraint("premium_amount > 0", name="amount_gt_0"),
        # Grace period is optional; when given, it is from 0 to 90 days (rule INS-R12).
        CheckConstraint(
            "grace_period_days is null or "
            "(grace_period_days >=0 and grace_period_days <=90)",
            name="grace_0_to_90",
        ),
        # The last payment is never before the start date (rule INS-R8).
        CheckConstraint("last_payment_date >= start_date", name="payment_after_start"),
        # The next due date is optional; when given, it is later than the last
        # payment (rule INS-R9).
        CheckConstraint(
            "next_due_date is null or " "(next_due_date > last_payment_date)",
            name="due_after_payment",
        ),
        # The premium end date, when given with a next due date, is not earlier than it:
        # the last premium is due on the end date itself (rule INS-R10).
        CheckConstraint(
            "premium_end_date is null or "
            "(next_due_date is null or premium_end_date >= next_due_date)",
            name="end_not_before_due",
        ),
        # The maturity date, when given with a premium end date, is not earlier than
        # it (rule INS-R11).
        CheckConstraint(
            "maturity_date is null or premium_end_date is null "
            "or maturity_date >= premium_end_date",
            name="maturity_not_before_end",
        ),
        # The next due date can be blank only when the premium end date is filled,
        # because blank means no more premiums are due (rule INS-R9).
        CheckConstraint(
            "next_due_date is not null or premium_end_date is not null",
            name="due_blank_needs_end",
        ),
    )

    # Primary key: a 64-bit integer that the database always generates itself.
    insurance_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Insurance name: required, cleaned as in COM-R1, 1 to 100 characters
    # (rule INS-R2). It is not unique; the policy number tells policies apart.
    insurance_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Insurance type: a database enum that can only take the values listed in
    # InsuranceType (rule INS-R3). values_callable stores the values ("Life"),
    # not the member names (LIFE). It cannot be changed after creation.
    insurance_type: Mapped[InsuranceType] = mapped_column(
        Enum(
            InsuranceType,
            name="insurance_type_enum",
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
    )

    # Policy number: the number printed on the real policy. Required, unique,
    # at most 30 characters (rule INS-R4). It cannot be changed after creation.
    policy_number: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)

    # Premium amount: required, greater than 0 (rule INS-R5), at most 2 decimal
    # places. It can be changed later, because an insurer may change the premium.
    premium_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Premium frequency: a database enum that can only take the values listed in
    # PremiumFrequency (rule INS-R6). values_callable stores the values
    # ("Half-Yearly"), not the member names (HALF_YEARLY). It cannot be changed
    # after creation.
    premium_frequency: Mapped[PremiumFrequency] = mapped_column(
        Enum(
            PremiumFrequency,
            name="premium_frequency_enum",
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
    )

    # Start date: required, the date the policy began (rule INS-R7). It cannot be
    # changed after creation.
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Premium end date: optional, the date of the last premium that is ever due
    # (rule INS-R10). It is empty for a One-Time policy.
    premium_end_date: Mapped[date | None] = mapped_column(
        Date,
    )

    # Maturity date: optional, the date the policy pays out (rule INS-R11). It is
    # empty for a One-Time policy.
    maturity_date: Mapped[date | None] = mapped_column(
        Date,
    )

    # Grace period: optional, the days allowed after the due date before the
    # policy lapses (rule INS-R12). Entered by the user; when given, it is from 0
    # to 90 (see the CHECK above).
    grace_period_days: Mapped[int | None] = mapped_column(Integer)

    # Last payment date: required, the date the premium was last paid
    # (rule INS-R8). After creation it changes only when a payment is recorded
    # (rule INS-R16).
    last_payment_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Next due date: optional, the fixed date by which the next premium must be
    # paid (rule INS-R9). Blank means no more premiums are due. PFMS moves it
    # forward after each payment (rule INS-R16).
    next_due_date: Mapped[date | None] = mapped_column(Date)

    # Auto debit flag: defaults to false, so a new policy is not auto debited
    # unless the user says so (rule INS-R13).
    is_auto_debit: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=false(),
    )

    # Remarks: optional text of up to 200 characters, written by PFMS only
    # (rule INS-R14). The user never types it.
    remarks: Mapped[str | None] = mapped_column(
        String(200),
    )

    # Active flag: a new policy is always created as active (rule INS-R15).
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=true(),
    )
