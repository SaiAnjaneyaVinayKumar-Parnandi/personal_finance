"""
PFMS
Merchant router

Purpose:
    HTTP endpoints for merchants under /merchants. Each endpoint calls the
    merchant service and turns its exceptions into HTTP errors.

Notes:
    - GET    /                    list every merchant
    - GET    /{merchant_id}       one merchant, or 404 (MER-R6)
    - POST   /                    create a merchant, location optional (MER-R5)
    - PATCH  /deactivate          deactivate by id in the body (MER-R6)
    - PATCH  /activate            reactivate by id in the body (MER-R6)
    - PATCH  /rename              change the name (MER-R7)
    - PATCH  /location            change the location (MER-R8)
    - PATCH  /rename-location     change name and location together (MER-R10)
    - Errors: MerchantNotFoundException -> 404 (MER-R6),
      MerchantConflictException -> 409 (MER-R4, MER-R6, MER-R7, MER-R8,
      MER-R10), MerchantValidationException -> 422 (MER-R2, MER-R3)..
    - No DELETE endpoint (MER-R9).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The named exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.merchant.merchant import (
    MerchantConflictException,
    MerchantException,
    MerchantNotFoundException,
    MerchantValidationException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.merchant.merchant import (
    MerchantActivate,
    MerchantCreate,
    MerchantDeactivate,
    MerchantLocationUpdate,
    MerchantRename,
    MerchantRenameLocation,
    MerchantResponse,
)

# The service functions that apply the merchant rules; the router only calls them.
from app.services.merchant.merchant import (
    activate_merchant,
    change_merchant_location,
    create_merchant,
    deactivate_merchant,
    get_all_merchants,
    get_merchant_by_id,
    rename_merchant,
    update_merchant_name_and_location,
)

# Every endpoint below is registered on this router, under the /merchants address.
router = APIRouter(prefix="/merchants", tags=["Merchants"])


def to_http_error(error: MerchantException) -> HTTPException:
    """Turn a merchant exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, MerchantNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, MerchantConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, MerchantValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List every merchant.
@router.get("/", response_model=list[MerchantResponse])
def get_all_merchants_endpoint(session: SessionDep):
    """Return every merchant."""

    # Ask the service for every merchant; FastAPI shapes each one as a MerchantResponse.
    merchants = get_all_merchants(session)

    # Hand the list back to the caller.
    return merchants


# Return one merchant by its id.
@router.get("/{merchant_id}", response_model=MerchantResponse)
def get_merchant_endpoint(merchant_id: int, session: SessionDep):
    """Return the merchant with the given id."""

    try:
        # Ask the service for the merchant; a missing record becomes an HTTP error.
        merchant = get_merchant_by_id(session, merchant_id)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the merchant back to the caller.
    return merchant


# Create a new merchant.
@router.post("/", response_model=MerchantResponse, status_code=201)
def create_merchant_endpoint(merchant_details: MerchantCreate, session: SessionDep):
    """Create a new merchant."""

    try:
        # Ask the service to create the merchant; a broken rule becomes an HTTP error.
        merchant = create_merchant(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the new merchant to the user.
    return merchant


# Deactivate a merchant which is active.
@router.patch("/deactivate", response_model=MerchantResponse)
def deactivate_merchant_endpoint(
    merchant_details: MerchantDeactivate, session: SessionDep
):
    """Deactivate a merchant."""

    try:
        # Ask the service to deactivate the merchant; a broken rule becomes an HTTP error.
        merchant = deactivate_merchant(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the deactivated merchant back to the caller.
    return merchant


# Activate a merchant which is inactive.
@router.patch("/activate", response_model=MerchantResponse)
def activate_merchant_endpoint(merchant_details: MerchantActivate, session: SessionDep):
    """Activate a merchant."""

    try:
        # Ask the service to activate the merchant; a broken rule becomes an HTTP error.
        merchant = activate_merchant(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the activated merchant back to the caller.
    return merchant


# Rename the merchant
@router.patch("/rename", response_model=MerchantResponse)
def rename_merchant_endpoint(merchant_details: MerchantRename, session: SessionDep):
    """Rename a merchant"""

    try:
        # Ask the service to rename the merchant; a broken rule becomes an HTTP error.
        merchant = rename_merchant(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the renamed merchant to the caller
    return merchant


# Update the location of the merchant
@router.patch("/location", response_model=MerchantResponse)
def change_merchant_location_endpoint(
    merchant_details: MerchantLocationUpdate, session: SessionDep
):
    """Update a merchant location"""

    try:
        # Ask the service to update the merchant location; a broken rule becomes an HTTP error.
        merchant = change_merchant_location(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the updated merchant location to the caller.
    return merchant


# Update both name, location of a merchant
@router.patch("/rename-location", response_model=MerchantResponse)
def update_merchant_name_and_location_endpoint(
    merchant_details: MerchantRenameLocation, session: SessionDep
):
    """Update both merchant name and location"""

    try:
        # Ask the service to update both name & location of merchant;
        # a broken rule becomes an HTTP error.
        merchant = update_merchant_name_and_location(session, merchant_details)

    except MerchantException as error:
        raise to_http_error(error) from error

    # Hand the updated merchant name & location to the caller.
    return merchant
