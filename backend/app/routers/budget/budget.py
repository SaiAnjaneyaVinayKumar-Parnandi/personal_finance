"""
PFMS
Budget router

Purpose:
    HTTP endpoints for budget lines under /budgets. Each endpoint calls the
    budget service and turns its exceptions into HTTP errors.

Notes:
    - POST   /                    add a budget line for the next budget month
                                  (BUD-R1, BUD-R4, BUD-R5, BUD-R6, BUD-R9,
                                  BUD-R10)
    - GET    /                    view the lines of one budget month and year,
                                  sent as query values, ordered by category
                                  name; no lines gives an empty list (BUD-R11)
    - Errors: BudgetNotFoundException -> 404 (BUD-R6),
      BudgetConflictException -> 409 (BUD-R4, BUD-R6),
      BudgetValidationException -> 422 (BUD-R5, BUD-R9, BUD-R10, BUD-R11).
    - No view-one or view-all endpoint (BUD-R11).
    - No PATCH or DELETE endpoint, because a budget line is insert-only
      (BUD-R7).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The named exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.budget.budget import (
    BudgetConflictException,
    BudgetException,
    BudgetNotFoundException,
    BudgetValidationException,
)

# The request shape the create endpoint receives, and the response shape the
# endpoints return.
from app.schemas.budget.budget import (
    BudgetCreate,
    BudgetResponse,
)

# The service functions that apply the budget rules; the router only calls them.
from app.services.budget.budget import (
    create_budget,
    get_budget_by_month,
)

# Every endpoint below is registered on this router, under the /budgets address.
router = APIRouter(prefix="/budgets", tags=["Budgets"])


def to_http_error(error: BudgetException) -> HTTPException:
    """Turn a budget exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, BudgetNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, BudgetConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, BudgetValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# Add a budget line for the next budget month.
@router.post("/", response_model=BudgetResponse, status_code=201)
def create_budget_endpoint(budget_details: BudgetCreate, session: SessionDep):
    """Add a budget line for the next budget month and return it with 201.

    Responds 404 when the category does not exist (BUD-R6), 409 when the
    category is inactive or the line already exists (BUD-R4, BUD-R6), and 422
    when the month, amount or remarks break a rule (BUD-R5, BUD-R9, BUD-R10)."""

    try:
        # Ask the service to add the line; a broken rule becomes an HTTP error.
        budget = create_budget(session, budget_details)

    except BudgetException as error:
        raise to_http_error(error) from error

    # Hand the saved budget line back to the caller.
    return budget


# View the budget lines of one budget month and year, ordered by category name.
@router.get("/", response_model=list[BudgetResponse])
def get_budget_by_month_endpoint(
    budget_month: int, budget_year: int, session: SessionDep
):
    """Return the budget lines of one budget month and year.

    The month and year come from the query, like ?budget_month=1&budget_year=2027.
    A month with no lines gives an empty list. Responds 422 when the month is
    not from 1 to 12 (BUD-R11)."""

    try:
        # Ask the service for the lines; a broken rule becomes an HTTP error.
        budget = get_budget_by_month(session, budget_month, budget_year)

    except BudgetException as error:
        raise to_http_error(error) from error

    # Hand the lines back to the caller.
    return budget
