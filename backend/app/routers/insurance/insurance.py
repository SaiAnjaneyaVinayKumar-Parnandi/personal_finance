"""
PFMS
Insurance router

Purpose:
    HTTP endpoints for insurance policies under /insurances. Each endpoint
    calls the insurance service and turns its exceptions into HTTP errors.

Notes:
    - GET    /                    list the policies, active ones by default;
                                  include_inactive=true adds the inactive ones;
                                  ordered by next due date, blanks last
                                  (INS-R20)
    - GET    /{insurance_id}      view one policy, active or inactive (INS-R21)
    - POST   /                    add a policy (INS-R1 to INS-R15)
    - PATCH  /payment             record a premium payment and move the next
                                  due date (INS-R16, INS-R18)
    - PATCH  /update              change the premium amount, grace period or
                                  auto debit (INS-R17, INS-R18)
    - PATCH  /deactivate          deactivate a policy (INS-R18)
    - PATCH  /activate            reactivate a policy (INS-R18)
    - The id is sent in the request body for every PATCH endpoint.
    - Errors: InsuranceNotFoundException -> 404 (INS-R16, INS-R17, INS-R18,
      INS-R21), InsuranceConflictException -> 409 (INS-R4, INS-R16, INS-R17,
      INS-R18), InsuranceValidationException -> 422 (INS-R2 to INS-R17).
    - No DELETE endpoint, because a policy is never deleted (INS-R19).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The typed exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.insurance.insurance import (
    InsuranceConflictException,
    InsuranceException,
    InsuranceNotFoundException,
    InsuranceValidationException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.insurance.insurance import (
    InsuranceActivate,
    InsuranceCreate,
    InsuranceDeactivate,
    InsurancePayment,
    InsuranceResponse,
    InsuranceUpdate,
)

# The service functions that apply the insurance rules; the router only calls them.
from app.services.insurance.insurance import (
    activate_insurance,
    create_insurance,
    deactivate_insurance,
    get_all_insurances,
    get_insurance_by_id,
    record_insurance_payment,
    update_insurance,
)

# Every endpoint below is registered on this router, under the /insurances address.
router = APIRouter(prefix="/insurances", tags=["Insurances"])


def to_http_error(error: InsuranceException) -> HTTPException:
    """Turn an insurance exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, InsuranceNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, InsuranceConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, InsuranceValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List the policies, active ones by default, ordered by next due date.
@router.get("/", response_model=list[InsuranceResponse])
def get_all_insurances_endpoint(session: SessionDep, include_inactive: bool = False):
    """Return the policies, ordered by next due date with blanks last.

    Inactive policies are left out unless ?include_inactive=true is sent
    (INS-R20)."""

    # Ask the service for every insurance; FastAPI shapes each one as an InsuranceResponse.
    insurances = get_all_insurances(session, include_inactive)

    # Hand the list back to the caller.
    return insurances


# View one policy by its id, active or inactive.
@router.get("/{insurance_id}", response_model=InsuranceResponse)
def get_insurance_by_id_endpoint(insurance_id: int, session: SessionDep):
    """Return one policy by its id, active or inactive.

    Responds 404 when the policy does not exist (INS-R21)."""
    try:
        # Ask the service for the insurance; a missing record becomes an HTTP error.
        insurance = get_insurance_by_id(session, insurance_id)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the insurance back to the caller.
    return insurance


# Add a policy.
@router.post("/", response_model=InsuranceResponse, status_code=201)
def create_insurance_endpoint(insurance_details: InsuranceCreate, session: SessionDep):
    """Add a policy and return it with 201.

    Responds 409 when the policy number already exists (INS-R4), and 422 when
    the name, amount, dates, frequency rules or grace period break a rule
    (INS-R2, INS-R5 to INS-R12)."""
    try:
        # Ask the service to create the insurance; a broken rule becomes an HTTP error.
        insurance = create_insurance(session, insurance_details)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the new insurance back to the caller.
    return insurance


# Record a premium payment and move the next due date.
@router.patch("/payment", response_model=InsuranceResponse)
def record_insurance_payment_endpoint(
    payment_details: InsurancePayment, session: SessionDep
):
    """Record a premium payment, move the next due date and return the policy.

    Responds 404 when the policy does not exist (INS-R16), 409 when the policy
    is inactive, has no premium left or has probably lapsed (INS-R16,
    INS-R18), and 422 when the payment date or the renewal date breaks a rule
    (INS-R16)."""

    try:
        # Ask the service to record the payment; a broken rule becomes an HTTP error.
        insurance = record_insurance_payment(session, payment_details)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the updated insurance back to the caller.
    return insurance


# Change the premium amount, grace period or auto debit of a policy.
@router.patch("/update", response_model=InsuranceResponse)
def update_insurance_endpoint(insurance_details: InsuranceUpdate, session: SessionDep):
    """Change the premium amount, grace period or auto debit and return the policy.

    Responds 404 when the policy does not exist (INS-R17), 409 when the
    policy is inactive, nothing is sent or nothing changes (INS-R17,
    INS-R18), and 422 when the amount or grace period breaks a rule
    (INS-R5, INS-R12)."""

    try:
        # Ask the service to apply the changes; a broken rule becomes an HTTP error.
        insurance = update_insurance(session, insurance_details)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the updated insurance back to the caller.
    return insurance


# Deactivate a policy.
@router.patch("/deactivate", response_model=InsuranceResponse)
def deactivate_insurance_endpoint(
    insurance_details: InsuranceDeactivate, session: SessionDep
):
    """Deactivate a policy and return it.

    Responds 404 when the policy does not exist and 409 when it is already
    inactive (INS-R18)."""

    try:
        # Ask the service to deactivate the policy; a broken rule becomes an HTTP error.
        insurance = deactivate_insurance(session, insurance_details)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the deactivated insurance back to the caller.
    return insurance


# Reactivate a policy.
@router.patch("/activate", response_model=InsuranceResponse)
def activate_insurance_endpoint(
    insurance_details: InsuranceActivate, session: SessionDep
):
    """Reactivate a policy and return it.

    Responds 404 when the policy does not exist and 409 when it is already
    active (INS-R18)."""

    try:
        # Ask the service to reactivate the policy; a broken rule becomes an HTTP error.
        insurance = activate_insurance(session, insurance_details)
    except InsuranceException as error:
        raise to_http_error(error) from error

    # Hand the reactivated insurance back to the caller.
    return insurance
