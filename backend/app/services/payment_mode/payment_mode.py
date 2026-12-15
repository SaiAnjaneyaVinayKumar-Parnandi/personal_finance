"""
PFMS
Payment mode service

Purpose:
    Business logic for payment modes: list, get by id, deactivate and
    activate. The router calls these functions; they read and change the
    database through the session and raise payment mode exceptions when a
    rule is broken.

Notes:
    - PM-R5: a missing id raises PaymentModeNotFoundException.
    - PM-R4: repeating the same status change raises
      PaymentModeConflictException.
    - PM-R3: no create or rename; the seven payment modes are loaded once
      with SQL (PM-R1).
    - PM-R6: nothing here deletes a payment mode; deactivate instead.
"""

# Third-party imports
# Query builder for reading payment_mode from the database.
from sqlalchemy import select

# The type of a database session, which every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found and a clash with the current state.
from app.exceptions.payment_mode.payment_mode import (
    PaymentModeConflictException,
    PaymentModeNotFoundException,
)

# The payment-mode table, used to read and change payment modes.
from app.models.payment_mode.payment_mode import PaymentMode

# The request shapes the service receives: the id to activate or deactivate.
from app.schemas.payment_mode.payment_mode import (
    PaymentModeActivate,
    PaymentModeDeactivate,
)


def get_all_payment_modes(session: Session) -> list[PaymentMode]:
    """Return every payment_mode in the database."""

    # Build a query that selects every row of the payment_mode table,
    # sorted by id so the order stays the same after updates.
    query = select(PaymentMode).order_by(PaymentMode.payment_mode_id)

    # Run the query and collect the payment_modes into a plain list.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def get_payment_mode_by_id(session: Session, payment_mode_id: int) -> PaymentMode:
    """Return the payment_mode with the given id, or raise an exception if it does not exist."""

    # Build a query that selects the row of the payment_mode table with the given id.
    query = select(PaymentMode).where(PaymentMode.payment_mode_id == payment_mode_id)

    # Run the query and collect the result into a single payment_mode object.
    result = session.execute(query).scalar_one_or_none()

    # If no payment_mode was found, raise an exception (rule PM-R5).
    if result is None:
        raise PaymentModeNotFoundException(
            f"PM-R5: Payment Mode with ID {payment_mode_id} doesn't exist"
        )

    # Hand the payment_mode back to the caller.
    return result


def deactivate_payment_mode(
    session: Session, payment_mode_details: PaymentModeDeactivate
) -> PaymentMode:
    """Deactivate a payment_mode.
    Raises PaymentModeNotFoundException if it does not exist (rule PM-R5), and
    PaymentModeConflictException if it is already deactivated (rule PM-R4).
    """
    # Get the payment_mode from the database.
    payment_mode = get_payment_mode_by_id(session, payment_mode_details.payment_mode_id)

    # Refuse if the payment_mode is already deactivated (rule PM-R4).
    if not payment_mode.is_active:
        raise PaymentModeConflictException(
            f"PM-R4: Payment Mode with id '{payment_mode.payment_mode_id}' is already deactivated"
        )

    # Deactivate the payment mode.
    payment_mode.is_active = False

    # Save the change to the database.
    session.commit()

    # Reload the payment_mode from the database after the commit.
    session.refresh(payment_mode)

    # Hand the deactivated payment mode back to the caller.
    return payment_mode


def activate_payment_mode(
    session: Session, payment_mode_details: PaymentModeActivate
) -> PaymentMode:
    """
    Activate a payment_mode.

    Raises PaymentModeNotFoundException if it does not exist (rule PM-R5), and
    PaymentModeConflictException if it is already activated (rule PM-R4).
    """

    # Get the payment_mode details from the database.
    payment_mode = get_payment_mode_by_id(session, payment_mode_details.payment_mode_id)

    # Refuse if the payment_mode is already activated (rule PM-R4).
    if payment_mode.is_active:
        raise PaymentModeConflictException(
            f"PM-R4: Payment Mode with ID '{payment_mode.payment_mode_id}' is already active"
        )

    # Activate the payment_mode.
    payment_mode.is_active = True

    # Save the change to the database.
    session.commit()

    # Reload the payment_mode from the database after the commit.
    session.refresh(payment_mode)

    # Hand the activated payment_mode back to the caller.
    return payment_mode
