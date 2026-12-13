"""
Personal Finance Management System (PFMS)
Category service

Purpose:
    Holds the business rules for categories (CAT-R1 to CAT-R7). Every function
    that reads or changes categories lives here. A broken rule raises a typed
    exception (not found, conflict or validation) whose message starts with
    the rule id (rule COM-R3).

Notes:
    The service knows nothing about HTTP. The router calls it and turns its
    exceptions into HTTP answers. Names are cleaned by the shared helper
    (rule COM-R1) before any check, so every rule sees the stored form.
"""

# Standard library imports
# Regular expressions, used to check that a category name has only letters, spaces, / and -.
import re

# Third-party imports
# Query builder for reading categories from the database.
from sqlalchemy import select

# The error the database raises when a constraint is broken, such as a
# duplicate category name.
from sqlalchemy.exc import IntegrityError

# The type of a database session, which every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found, a clash with the current state, and bad input.
from app.exceptions.category.category import (
    CategoryConflictException,
    CategoryNotFoundException,
    CategoryValidationException,
)

# Shared name cleaning: trim, single spaces, InitCap, abbreviations (rule COM-R1).
from app.helpers.names import clean_name

# The category table, used to read and change categories.
from app.models.category.category import Category

# The request and response shapes the service receives and returns, one for each action.
from app.schemas.category.category import (
    CategoryActivate,
    CategoryCreate,
    CategoryDeactivate,
    CategoryRename,
)


def get_all_categories(session: Session) -> list[Category]:
    """Return every category in the database."""

    # Build a query that selects every row of the category table,
    # sorted by id so the order stays the same after updates.
    query = select(Category).order_by(Category.category_id)

    # Run the query and collect the categories into a plain list.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def get_required_category(session: Session, category_id: int) -> Category:
    """Return the category with the given id, or raise an exception if it does not exist."""

    # Build a query that selects the row of the category table with the given id.
    query = select(Category).where(Category.category_id == category_id)

    # Run the query and collect the result into a single object.
    result = session.execute(query).scalar_one_or_none()

    # If there was no such category, raise an exception.
    if result is None:
        raise CategoryNotFoundException(f"Category with ID {category_id} doesn't exist")

    # Hand the category back to the caller.
    return result


def validate_category_name(raw_name: str) -> str:
    """Return the cleaned name (rule COM-R1) after checking rule CAT-R2;
    raise CategoryValidationException otherwise."""

    # Clean the name with the shared helper: trim, single spaces, InitCap,
    # abbreviations in capitals (rules COM-R1 and CAT-R1).
    name = clean_name(raw_name)

    # The name must not be empty after cleaning (rule CAT-R2).
    if not name:
        raise CategoryValidationException("CAT-R2: Category name cannot be empty")

    # The name may only contain letters, spaces, "/" and "-" (rule CAT-R2).
    if not re.fullmatch(r"[A-Za-z /-]+", name):
        raise CategoryValidationException(
            "CAT-R2: Category name can only contain letters, spaces, hyphen, and slash"
        )

    # The name must be at most 50 characters (rule CAT-R2).
    if len(name) > 50:
        raise CategoryValidationException(
            "CAT-R2: Category name cannot exceed 50 characters"
        )

    # Hand the cleaned name back, so create and rename store exactly this form.
    return name


def create_category(session: Session, category_details: CategoryCreate) -> Category:
    """Create a new category, after checking rules CAT-R2, CAT-R3 and CAT-R6."""

    # Clean and check the name with the shared rules (COM-R1, CAT-R1, CAT-R2).
    name = validate_category_name(category_details.category_name)

    # Build a query that selects the row of the category table with the given name.
    query = select(Category).where(Category.category_name == name)

    # Run the query and collect the result into a single object.
    result = session.execute(query).scalar_one_or_none()

    # Refuse a name that is already taken (rule CAT-R3).
    if result is not None:
        raise CategoryConflictException(
            f"CAT-R3: Category with name '{name}' already exists"
        )

    # Build the new category; it is always created active (rule CAT-R6).
    new_category = Category(category_name=name, is_active=True)

    # Add the new category to the session.
    session.add(new_category)

    # Save it; if another request saved the same name meanwhile, the unique
    # constraint stops it (rule CAT-R3).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise CategoryConflictException(
            f"CAT-R3: Category with name '{name}' already exists"
        ) from None

    # Reload the category to get its new id from the database.
    session.refresh(new_category)

    # Hand the new category back to the caller.
    return new_category


def deactivate_category(
    session: Session, category_details: CategoryDeactivate
) -> Category:
    """Deactivate a category, after checking rule CAT-R4.

    Raises:
        CategoryNotFoundException: if no category exists with the given id.
        CategoryConflictException: if the category is already inactive.
    """

    # Get the category from the database.
    category = get_required_category(session, category_details.category_id)

    # Refuse if the category is already deactivated (rule CAT-R4).
    if not category.is_active:
        raise CategoryConflictException(
            f"CAT-R4: Category with id '{category_details.category_id}' is already deactivated"
        )

    # Deactivate the category.
    category.is_active = False

    # Commit the session.
    session.commit()

    # Refresh the session to get any database-generated fields.
    session.refresh(category)

    # Hand the deactivated category back to the caller.
    return category


def activate_category(session: Session, category_details: CategoryActivate) -> Category:
    """Activate a category, after checking rule CAT-R4.

    Raises:
        CategoryNotFoundException: if no category exists with the given id.
        CategoryConflictException: if the category is already active.
    """

    # Get the category from the database.
    category = get_required_category(session, category_details.category_id)

    # Refuse if the category is already activated (rule CAT-R4).
    if category.is_active:
        raise CategoryConflictException(
            f"CAT-R4: Category with id '{category_details.category_id}' is already active"
        )

    # Activate the category.
    category.is_active = True

    # Commit the session.
    session.commit()

    # Refresh the session to get any database-generated fields.
    session.refresh(category)

    # Hand the activated category back to the caller.
    return category


def rename_category(session: Session, category_details: CategoryRename) -> Category:
    """Rename a category, active or inactive, after checking rule CAT-R7
    (which applies CAT-R1, CAT-R2 and CAT-R3 to the new name).

    Raises:
        CategoryNotFoundException: if no category exists with the given id.
        CategoryValidationException: if the new name breaks rule CAT-R2.
        CategoryConflictException: if the category already has this name,
            or another category already uses it.
    """

    # Get the category to rename; it may be active or inactive (rule CAT-R7).
    category = get_required_category(session, category_details.category_id)

    # Clean and check the new name with the shared rules (COM-R1, CAT-R1, CAT-R2).
    name = validate_category_name(category_details.new_category_name)

    # Refuse a rename to the name the category already has (rule CAT-R7).
    # This runs before the duplicate check, so the message is about this category.
    if name == category.category_name:
        raise CategoryConflictException(
            f"CAT-R7: Category with id '{category.category_id}' already has the name '{name}'"
        )
    # Look for another category that already has this name (rule CAT-R3).
    query = select(Category).where(Category.category_name == name)
    result = session.execute(query).scalar_one_or_none()

    # Refuse a name that is already taken (rule CAT-R3).
    if result is not None:
        raise CategoryConflictException(
            f"CAT-R3: Category with name '{name}' already exists"
        )

    # Give the category its new name.
    category.category_name = name

    # Save it; if another request took the same name meanwhile, the unique
    # constraint stops it (rule CAT-R3).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise CategoryConflictException(
            f"CAT-R3: Category with name '{name}' already exists"
        ) from None

    # Reload the category with the latest database values.
    session.refresh(category)

    # Hand the renamed category back to the caller.
    return category
