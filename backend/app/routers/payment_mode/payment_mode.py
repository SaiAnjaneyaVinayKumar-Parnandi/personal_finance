"""
PFMS
Payment mode router

Purpose:
    HTTP endpoints for payment modes under /payment-modes. Each endpoint
    calls the payment mode service and turns its exceptions into HTTP
    errors.

Notes:
    - GET    /                    list every payment mode
    - GET    /{payment_mode_id}   one payment mode, or 404 (PM-R5)
    - PATCH  /deactivate          deactivate by id in the body (PM-R4)
    - PATCH  /activate            reactivate by id in the body (PM-R4)
    - Errors: PaymentModeNotFoundException -> 404 (PM-R5),
      PaymentModeConflictException -> 409 (PM-R4).
    - No POST or rename endpoint (PM-R3), and no DELETE endpoint (PM-R6).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The named exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.payment_mode.payment_mode import (
    PaymentModeConflictException,
    PaymentModeException,
    PaymentModeNotFoundException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.payment_mode.payment_mode import (
    PaymentModeActivate,
    PaymentModeDeactivate,
    PaymentModeResponse,
)

# The service functions that apply the payment_mode rules; the router only calls them.
from app.services.payment_mode.payment_mode import (
    activate_payment_mode,
    deactivate_payment_mode,
    get_all_payment_modes,
    get_payment_mode_by_id,
)

# Every endpoint below is registered on this router, under the /payment-modes address.
router = APIRouter(prefix="/payment-modes", tags=["PaymentModes"])


def to_http_error(error: PaymentModeException) -> HTTPException:
    """Turn a payment_mode exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, PaymentModeNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, PaymentModeConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List every payment_mode.
@router.get("/", response_model=list[PaymentModeResponse])
def get_all_payment_modes_endpoint(session: SessionDep):
    """Return every payment_mode."""

    # Ask the service for every payment mode; FastAPI shapes each one as a PaymentModeResponse.
    payment_modes = get_all_payment_modes(session)

    # Hand the list back to the caller.
    return payment_modes


# Return one payment_mode by its id.
@router.get("/{payment_mode_id}", response_model=PaymentModeResponse)
def get_payment_mode_endpoint(payment_mode_id: int, session: SessionDep):
    """Return the payment_mode with the given id."""

    try:
        # Ask the service for the payment_mode; a missing record becomes an HTTP error.
        payment_mode = get_payment_mode_by_id(session, payment_mode_id)

    except PaymentModeException as error:
        raise to_http_error(error) from error

    # Hand the payment_mode back to the caller.
    return payment_mode


# Deactivate a payment_mode which is active.
@router.patch("/deactivate", response_model=PaymentModeResponse)
def deactivate_payment_mode_endpoint(
    payment_mode_details: PaymentModeDeactivate, session: SessionDep
):
    """Deactivate a payment_mode."""

    try:
        # Ask the service to deactivate the payment_mode; a broken rule becomes an HTTP error.
        payment_mode = deactivate_payment_mode(session, payment_mode_details)

    except PaymentModeException as error:
        raise to_http_error(error) from error

    # Hand the deactivated payment_mode back to the caller.
    return payment_mode


# Activate a payment_mode which is inactive.
@router.patch("/activate", response_model=PaymentModeResponse)
def activate_payment_mode_endpoint(
    payment_mode_details: PaymentModeActivate, session: SessionDep
):
    """Activate a payment_mode."""

    try:
        # Ask the service to activate the payment_mode; a broken rule becomes an HTTP error.
        payment_mode = activate_payment_mode(session, payment_mode_details)

    except PaymentModeException as error:
        raise to_http_error(error) from error

    # Hand the activated payment_mode back to the caller.
    return payment_mode
