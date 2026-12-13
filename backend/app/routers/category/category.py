"""
Personal Finance Management System (PFMS)
Category router

Purpose:
    The HTTP endpoints for the category module (prefix /categories). Each
    endpoint passes the request to the service layer and returns the result
    as a CategoryResponse (or a list of them).

Notes:
    The router holds no business rules. Category exceptions are converted to
    HTTP errors here: not found 404, conflict 409 and validation 422.
    There is no delete endpoint (rules CAT-R5 and COM-R2).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The named exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.category.category import (
    CategoryConflictException,
    CategoryException,
    CategoryNotFoundException,
    CategoryValidationException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.category.category import (
    CategoryActivate,
    CategoryCreate,
    CategoryDeactivate,
    CategoryRename,
    CategoryResponse,
)

# The service functions that apply the category rules; the router only calls them.
from app.services.category.category import (
    activate_category,
    create_category,
    deactivate_category,
    get_all_categories,
    get_required_category,
    rename_category,
)

# Every endpoint below is registered on this router, under the /categories address.
router = APIRouter(prefix="/categories", tags=["Categories"])


def to_http_error(error: CategoryException) -> HTTPException:
    """Turn a category exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, CategoryNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, CategoryConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, CategoryValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List every category.
@router.get("/", response_model=list[CategoryResponse])
def get_all_categories_endpoint(session: SessionDep):
    """Return every category."""

    # Ask the service for every category; FastAPI shapes each one as a CategoryResponse.
    categories = get_all_categories(session)

    # Hand the list back to the caller.
    return categories


# Return one category by its id.
@router.get("/{category_id}", response_model=CategoryResponse)
def get_category_endpoint(category_id: int, session: SessionDep):
    """Return the category with the given id."""

    try:
        # Ask the service for the category; a missing record becomes an HTTP error.
        category = get_required_category(session, category_id)

    except CategoryException as error:
        raise to_http_error(error) from error

    # Hand the category back to the caller.
    return category


# Create a new category.
@router.post("/", response_model=CategoryResponse, status_code=201)
def create_category_endpoint(category_details: CategoryCreate, session: SessionDep):
    """Create a new category."""
    try:
        # Ask the service to create the category; a broken rule becomes an HTTP error.
        category = create_category(session, category_details)

    except CategoryException as error:
        raise to_http_error(error) from error

    # Hand the new category back to the caller.
    return category


# Deactivate a category that is active (rule CAT-R4).
@router.patch("/deactivate", response_model=CategoryResponse)
def deactivate_category_endpoint(
    category_details: CategoryDeactivate, session: SessionDep
):
    """Deactivate a category."""
    try:
        # Ask the service to deactivate the category; a broken rule becomes an HTTP error.
        category = deactivate_category(session, category_details)

    except CategoryException as error:
        raise to_http_error(error) from error

    # Hand the deactivated category back to the caller.
    return category


# Activate a category that is inactive (rule CAT-R4).
@router.patch("/activate", response_model=CategoryResponse)
def activate_category_endpoint(category_details: CategoryActivate, session: SessionDep):
    """Activate a category."""
    try:
        # Ask the service to activate the category; a broken rule becomes an HTTP error.
        category = activate_category(session, category_details)

    except CategoryException as error:
        raise to_http_error(error) from error

    # Hand the activated category back to the caller.
    return category


# Rename a category, active or inactive (rule CAT-R7).
@router.patch("/rename", response_model=CategoryResponse)
def rename_category_endpoint(category_details: CategoryRename, session: SessionDep):
    """Rename a category (rule CAT-R7)."""
    try:
        # Ask the service to rename the category; a broken rule becomes an HTTP error.
        category = rename_category(session, category_details)

    except CategoryException as error:
        raise to_http_error(error) from error

    # Hand the renamed category back to the caller.
    return category
