"""
Personal Finance Management System (PFMS)
Sub-category router

Purpose:
    The HTTP endpoints for the sub-category module (prefix /sub-categories).
    Each endpoint passes the request to the service layer and returns the
    result as a SubCategoryResponse (or a list of them).

Notes:
    The router holds no business rules. Sub-category exceptions are converted
    to HTTP errors here: not found 404, conflict 409 and validation 422.
    There is no delete endpoint (rules SUB-R8 and COM-R2).
"""

# Third-party imports
# APIRouter groups the endpoints; HTTPException is the HTTP error each failure becomes.
from fastapi import APIRouter, HTTPException

# Local imports
# A database session for each endpoint, shared by every router.
from app.database.session import SessionDep

# The named exceptions the service raises; each one becomes an HTTP error below.
from app.exceptions.sub_category.sub_category import (
    SubCategoryConflictException,
    SubCategoryException,
    SubCategoryNotFoundException,
    SubCategoryValidationException,
)

# The request shapes the endpoints receive, and the response shape they return.
from app.schemas.sub_category.sub_category import (
    SubCategoryActivate,
    SubCategoryCreate,
    SubCategoryDeactivate,
    SubCategoryMove,
    SubCategoryRename,
    SubCategoryResponse,
)

# The service functions that apply the sub-category rules; the router only calls them.
from app.services.sub_category.sub_category import (
    activate_sub_category,
    create_sub_category,
    deactivate_sub_category,
    get_all_sub_categories,
    get_required_sub_category,
    move_sub_category,
    rename_sub_category,
)

# Every endpoint below is registered on this router, under the /sub-categories address.
router = APIRouter(prefix="/sub-categories", tags=["Sub-categories"])


def to_http_error(error: SubCategoryException) -> HTTPException:
    """Turn a sub-category exception into the matching HTTP error."""

    # A missing record becomes a 404.
    if isinstance(error, SubCategoryNotFoundException):
        return HTTPException(status_code=404, detail=str(error))

    # A clash with the current state becomes a 409.
    if isinstance(error, SubCategoryConflictException):
        return HTTPException(status_code=409, detail=str(error))

    # Input that breaks a rule becomes a 422.
    if isinstance(error, SubCategoryValidationException):
        return HTTPException(status_code=422, detail=str(error))

    # Anything else is unexpected, so it keeps travelling up and becomes a 500.
    raise error


# List every sub-category.
@router.get("/", response_model=list[SubCategoryResponse])
def get_all_sub_categories_endpoint(session: SessionDep):
    """Return every sub-category."""

    # Ask the service for every sub-category; FastAPI shapes each one as a SubCategoryResponse.
    sub_categories = get_all_sub_categories(session)

    # Hand the list back to the caller.
    return sub_categories


# Return one sub-category by its id.
@router.get("/{sub_category_id}", response_model=SubCategoryResponse)
def get_sub_category_endpoint(sub_category_id: int, session: SessionDep):
    """Return the sub-category with the given id."""

    try:
        # Ask the service for the sub-category; a missing record becomes an HTTP error.
        sub_category = get_required_sub_category(session, sub_category_id)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the sub-category back to the caller.
    return sub_category


# Create a new sub-category.
@router.post("/", response_model=SubCategoryResponse, status_code=201)
def create_sub_category_endpoint(
    sub_category_details: SubCategoryCreate, session: SessionDep
):
    """Create a new sub-category."""

    try:
        # Ask the service to create the sub-category; a broken rule becomes an HTTP error.
        sub_category = create_sub_category(session, sub_category_details)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the new sub-category back to the caller.
    return sub_category


# Deactivate a sub-category which is active.
@router.patch("/deactivate", response_model=SubCategoryResponse)
def deactivate_sub_category_endpoint(
    sub_category_details: SubCategoryDeactivate, session: SessionDep
):
    """Deactivate a sub-category."""

    try:
        # Ask the service to deactivate the sub-category; a broken rule becomes an HTTP error.
        sub_category = deactivate_sub_category(session, sub_category_details)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the deactivated sub-category back to the caller.
    return sub_category


# Activate a sub-category which is inactive.
@router.patch("/activate", response_model=SubCategoryResponse)
def activate_sub_category_endpoint(
    sub_category_details: SubCategoryActivate, session: SessionDep
):
    """Activate a sub-category."""

    try:
        # Ask the service to activate the sub-category; a broken rule becomes an HTTP error.
        sub_category = activate_sub_category(session, sub_category_details)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the activated sub-category back to the caller.
    return sub_category


# Rename a sub-category.
@router.patch("/rename", response_model=SubCategoryResponse)
def rename_sub_category_endpoint(
    sub_category_details: SubCategoryRename, session: SessionDep
):
    """Rename a sub-category."""

    try:
        # Ask the service to rename the sub-category; a broken rule becomes an HTTP error.
        sub_category = rename_sub_category(session, sub_category_details)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the renamed sub-category back to the caller.
    return sub_category


# Move a sub-category to a different category.
@router.patch("/move", response_model=SubCategoryResponse)
def move_sub_category_endpoint(
    sub_category_details: SubCategoryMove, session: SessionDep
):
    """Move a sub-category to a different category."""

    try:
        # Ask the service to move the sub-category; a broken rule becomes an HTTP error.
        sub_category = move_sub_category(session, sub_category_details)
    except SubCategoryException as error:
        raise to_http_error(error) from error

    # Hand the moved sub-category back to the caller.
    return sub_category
