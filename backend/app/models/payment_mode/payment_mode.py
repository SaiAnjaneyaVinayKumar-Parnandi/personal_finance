"""
Purpose:
    Defines the payment_mode table in the finance schema: the columns, their
    types, and the database-level guarantees: a not-null unique name taken from
    the PaymentModeType list, and a not-null active flag that defaults to true.

Notes:
    The seven payment modes are loaded once with SQL (rule PM-R1). The
    database guarantees a unique, not-null name from the PaymentModeType list
    (rule PM-R2). The service layer enforces the activate and deactivate
    conflict (rule PM-R4) and the not-found check (rule PM-R5). Deleting or
    truncating payment modes will be blocked by a trigger and a revoked DELETE
    permission (rule PM-R6), added in a separate migration.
"""

# Third-party imports

from sqlalchemy import (
    BigInteger,
    Boolean,
    Enum,
    Identity,
    true,
)

# Mapped types a column's Python type; mapped_column sets its database details.
from sqlalchemy.orm import Mapped, mapped_column

# Local imports
# Parent class of every table; it puts the table in the finance schema.
from app.database.base import Base

# Allowed values for the payment mode name (rule PM-R1)
from app.enums.payment_mode.payment_mode_type import PaymentModeType


class PaymentMode(Base):
    """Payment-Mode table in the finance schema."""

    __tablename__ = "payment_mode"

    # Primary key column: a 64-bit integer that auto-increments.
    payment_mode_id: Mapped[int] = mapped_column(
        BigInteger(),
        Identity(always=True),
        primary_key=True,
    )

    # Name column: a database enum that can only take the values listed in
    # PaymentModeType, and must be unique (rule PM-R2).
    # values_callable stores the values ("Debit Card"), not the member names
    # (DEBIT_CARD).
    payment_mode_name: Mapped[PaymentModeType] = mapped_column(
        Enum(
            PaymentModeType,
            name="payment_mode_name_enum",
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
        unique=True,
    )

    # Active flag: a new payment-mode is always created as active
    is_active: Mapped[bool] = mapped_column(
        Boolean(),
        nullable=False,
        server_default=true(),
    )
