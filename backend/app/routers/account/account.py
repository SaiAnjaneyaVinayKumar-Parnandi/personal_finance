"""
Personal Finance Management System (PFMS)
Account router

Purpose:
    Defines the HTTP endpoints for accounts. Each endpoint receives a request,
    calls a service function, and returns the result as an AccountResponse
    (or a list of them).

Notes:
    The router holds no business rules. It turns the typed exceptions raised
    by the service into HTTP answers: not found becomes 404, a conflict
    becomes 409, and bad input becomes 422.
"""

# Standard library imports
# Attaches extra information (here, how to get a session) to a type.
from typing import Annotated

# Third-party imports
# APIRouter groups the endpoints; Depends hands each one a session;
# HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, Depends, HTTPException

# The type of a database session, which each endpoint receives from get_db.
from sqlalchemy.orm import Session

# Local imports
# Gives each endpoint its own database session and closes it afterwards.
from app.database.session import get_db

# The typed exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.account.account import (
    AccountConflictException,
    AccountException,
    AccountNotFoundException,
    AccountValidationException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.account.account import (
    AccountActivate,
    AccountCreate,
    AccountDeactivate,
    AccountResponse,
    AccountSalaryActivate,
    AccountSalaryDeactivate,
    AccountTypeUpdate,
)

# The service functions that apply the account rules; the router only calls them.
from app.services.account.account import (
    activate_account,
    activate_salary_status,
    create_account,
    deactivate_account,
    deactivate_salary_status,
    get_all_accounts,
    get_required_account_details,
    update_account_type,
    validate_account_setup,
)

# Every endpoint below is registered on this router, under the /accounts address.
router = APIRouter(prefix="/accounts", tags=["Accounts"])

# A database session for one request: the type is Session, and FastAPI gets
# it from get_db. Declared once so every endpoint can reuse it.
SessionDep = Annotated[Session, Depends(get_db)]


def to_http_error(error: AccountException) -> HTTPException:
    """Turn an account exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, AccountNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, AccountConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, AccountValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List every account.
@router.get("/", response_model=list[AccountResponse])
def get_all_accounts_endpoint(session: SessionDep):
    """Return every account."""

    # Ask the service for every account; FastAPI shapes each one as an AccountResponse.
    accounts = get_all_accounts(session)

    # Hand the list back to the caller.
    return accounts


# Check that the account setup is complete (rule ACC-R13).
@router.get("/setup-status")
def validate_account_setup_endpoint(session: SessionDep):
    """Report whether the Primary and Salary account setup is valid."""
    try:
        # Ask the service to check the setup; a broken rule becomes an HTTP error.
        validate_account_setup(session)
    except AccountException as error:
        raise to_http_error(error) from error

    # No exception was raised, so the setup is valid.
    return {"status": "valid"}


# Return one account by its id.
@router.get("/{account_id}", response_model=AccountResponse)
def get_account_endpoint(account_id: int, session: SessionDep):
    """Return the account with the given id."""
    try:
        # Ask the service for the account; a missing record becomes an HTTP error.
        account = get_required_account_details(session, account_id)
    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the account back to the caller.
    return account


# Create a new account.
@router.post("/", response_model=AccountResponse, status_code=201)
def create_account_endpoint(account_details: AccountCreate, session: SessionDep):
    """Create a new account."""

    try:

        # Ask the service to create the account; a broken rule becomes an HTTP error.
        account = create_account(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the new account back to the caller.
    return account


# Deactivate an account; the Primary and Salary account needs a replacement.
@router.patch("/deactivate", response_model=AccountResponse)
def deactivate_account_endpoint(
    account_details: AccountDeactivate, session: SessionDep
):
    """Deactivate an account."""

    try:

        # Ask the service to deactivate the account; a broken rule becomes an HTTP error.
        account = deactivate_account(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the deactivated account back to the caller.
    return account


# Activate an account that is currently inactive.
@router.patch("/activate", response_model=AccountResponse)
def activate_account_endpoint(account_details: AccountActivate, session: SessionDep):
    """Activate an account."""

    try:

        # Ask the service to activate the account; a broken rule becomes an HTTP error.
        account = activate_account(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the activated account back to the caller.
    return account


# Move the Primary and Salary status from the holder to a replacement.
@router.patch("/salary/deactivate", response_model=AccountResponse)
def deactivate_salary_status_endpoint(
    account_details: AccountSalaryDeactivate, session: SessionDep
):
    """Move the Primary and Salary status from the holder to a replacement."""

    try:

        # Ask the service to move the status; a broken rule becomes an HTTP error.
        account = deactivate_salary_status(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the updated account back to the caller.
    return account


# Give the Primary and Salary status to an account, taking it from the current holder.
@router.patch("/salary/activate", response_model=AccountResponse)
def activate_salary_status_endpoint(
    account_details: AccountSalaryActivate, session: SessionDep
):
    """Give the Primary and Salary status to an account."""

    try:

        # Ask the service to give the status; the current holder, if any, gives it up.
        # A broken rule becomes an HTTP error.
        account = activate_salary_status(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the updated account back to the caller.
    return account


# Change the type of an account.
@router.patch("/type", response_model=AccountResponse)
def update_account_type_endpoint(
    account_details: AccountTypeUpdate, session: SessionDep
):
    """Change the type of an account."""

    try:

        # Ask the service to change the type; the schema has already cleaned and checked it.
        # A broken rule becomes an HTTP error.
        account = update_account_type(session, account_details)

    except AccountException as error:
        raise to_http_error(error) from error

    # Hand the updated account back to the caller.
    return account
