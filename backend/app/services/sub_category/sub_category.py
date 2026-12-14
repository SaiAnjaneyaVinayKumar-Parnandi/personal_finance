"""
Personal Finance Management System (PFMS)
Sub-category service

Purpose:
    Holds the business rules for sub-categories (SUB-R1 to SUB-R9). Every
    function that reads or changes sub-categories lives here. A broken rule
    raises a typed exception (not found, conflict or validation) whose message
    starts with the rule id (rule COM-R3).

Notes:
    The service knows nothing about HTTP. The router calls it and turns its
    exceptions into HTTP answers. Names are cleaned by the shared helper
    (rule COM-R1) before any check. The category is read directly from its
    model and checked here (rule SUB-R3), so every error is a sub-category
    exception that the sub-category router can handle.
"""

# Standard library imports
# Regular expressions, used to check that a sub-category name has only letters, spaces, / and -.
import re

# Third-party imports
# Query builder for reading sub-categories and categories from the database.
from sqlalchemy import select

# The error the database raises when a constraint is broken, such as a
# duplicate sub-category name in the same category.
from sqlalchemy.exc import IntegrityError

# The type of a database session, which every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found, a clash with the current state, and bad input.
from app.exceptions.sub_category.sub_category import (
    SubCategoryConflictException,
    SubCategoryNotFoundException,
    SubCategoryValidationException,
)

# Shared name cleaning: trim, single spaces, InitCap, abbreviations (rule COM-R1).
from app.helpers.names import clean_name

# The category table, read directly to check that a category exists and is
# active (rule SUB-R3).
from app.models.category.category import Category

# The sub-category table, used to read and change sub-categories.
from app.models.sub_category.sub_category import SubCategory

# The request shapes the service receives, one for each action.
from app.schemas.sub_category.sub_category import (
    SubCategoryActivate,
    SubCategoryCreate,
    SubCategoryDeactivate,
    SubCategoryMove,
    SubCategoryRename,
)


def get_all_sub_categories(session: Session) -> list[SubCategory]:
    """Return every sub-category in the database."""

    # Build a query that selects every row of the sub-category table,
    # sorted by id so the order stays the same after updates.
    query = select(SubCategory).order_by(SubCategory.sub_category_id)

    # Run the query and collect the sub-categories into a plain list.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def get_required_sub_category(session: Session, sub_category_id: int) -> SubCategory:
    """Return the sub-category with the given id, or raise
    SubCategoryNotFoundException if it does not exist."""

    # Build a query that selects the row of the sub-category table with the given id.
    query = select(SubCategory).where(SubCategory.sub_category_id == sub_category_id)

    # Run the query and collect the result into a single sub-category object.
    result = session.execute(query).scalar_one_or_none()

    # If no sub-category was found, raise an exception.
    if result is None:
        raise SubCategoryNotFoundException(
            f"Sub-category with ID {sub_category_id} doesn't exist"
        )

    # Hand the sub-category back to the caller.
    return result


def get_required_active_category(session: Session, category_id: int) -> Category:
    """Return the category with the given id if it exists and is active (rule SUB-R3);
    raise SubCategoryNotFoundException or SubCategoryConflictException otherwise."""

    # Build a query that selects the row of the category table with the given id.
    query = select(Category).where(Category.category_id == category_id)

    # Run the query and get the one matching category, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # The category must exist (rule SUB-R3).
    if result is None:
        raise SubCategoryNotFoundException(
            f"SUB-R3: Category with ID {category_id} doesn't exist"
        )

    # The category must be active: nothing new may be added to or moved into
    # an inactive category (rule SUB-R3).
    if not result.is_active:
        raise SubCategoryConflictException(
            f"SUB-R3: Category with ID {category_id} is inactive"
        )

    # Hand the category back to the caller.
    return result


def validate_sub_category_name(raw_name: str) -> str:
    """Return the cleaned name (rule COM-R1) after checking rule SUB-R2;
    raise SubCategoryValidationException otherwise."""

    # Clean the name with the shared helper: trim, single spaces, InitCap,
    # abbreviations in capitals (rules COM-R1 and SUB-R1).
    name = clean_name(raw_name)

    # The name must not be empty after cleaning (rule SUB-R2).
    if not name:
        raise SubCategoryValidationException(
            "SUB-R2: Sub-category name cannot be empty"
        )

    # The name may only contain letters, spaces, "/" and "-" (rule SUB-R2).
    if not re.fullmatch(r"[A-Za-z /-]+", name):
        raise SubCategoryValidationException(
            "SUB-R2: Sub-category name can only contain letters, spaces, hyphen, and slash"
        )

    # The name must be at most 50 characters (rule SUB-R2).
    if len(name) > 50:
        raise SubCategoryValidationException(
            "SUB-R2: Sub-category name cannot exceed 50 characters"
        )

    # Hand the cleaned name back, so create and rename store exactly this form.
    return name


def create_sub_category(
    session: Session, sub_category_details: SubCategoryCreate
) -> SubCategory:
    """Create a new sub-category, after checking rules SUB-R2, SUB-R3,
    SUB-R4 and SUB-R9.

    Raises:
        SubCategoryValidationException: if the name breaks rule SUB-R2.
        SubCategoryNotFoundException: if the category does not exist.
        SubCategoryConflictException: if the category is inactive, or the name
            already exists in this category.
    """

    # Clean and check the name with the shared rules (COM-R1, SUB-R1, SUB-R2).
    name = validate_sub_category_name(sub_category_details.sub_category_name)

    # The category must exist and be active (rule SUB-R3).
    get_required_active_category(session, sub_category_details.category_id)

    # Look for a sub-category with this name in the same category (rule SUB-R4).
    query = select(SubCategory).where(
        SubCategory.sub_category_name == name,
        SubCategory.category_id == sub_category_details.category_id,
    )

    # Run the query and get the one matching sub-category, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # Refuse a name that is already taken in this category (rule SUB-R4).
    if result is not None:
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{name}' already exists in this category"
        )

    # Build the new sub-category; it is always created active (rule SUB-R9).
    new_sub_category = SubCategory(
        sub_category_name=name,
        category_id=sub_category_details.category_id,
        is_active=True,
    )

    # Add the new sub-category to the session.
    session.add(new_sub_category)

    # Save it; if another request saved the same name in this category meanwhile,
    # the unique constraint stops it (rule SUB-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{name}' already exists in this category"
        ) from None

    # Reload the sub-category to get its new id from the database.
    session.refresh(new_sub_category)

    # Hand the new sub-category back to the caller.
    return new_sub_category


def deactivate_sub_category(
    session: Session, sub_category_details: SubCategoryDeactivate
) -> SubCategory:
    """Deactivate a sub-category, after checking rule SUB-R5.

    Its category's status does not matter: an inactive category's
    sub-categories can still be deactivated, to tidy up.

    Raises:
        SubCategoryNotFoundException: if no sub-category exists with the given id.
        SubCategoryConflictException: if the sub-category is already inactive.
    """

    # Get the sub-category to deactivate, or raise SubCategoryNotFoundException.
    sub_category = get_required_sub_category(
        session, sub_category_details.sub_category_id
    )

    # Refuse if the sub-category is already inactive (rule SUB-R5).
    if not sub_category.is_active:
        raise SubCategoryConflictException(
            f"SUB-R5: Sub-category with id '{sub_category_details.sub_category_id}' is already deactivated"
        )

    # Deactivate the sub-category.
    sub_category.is_active = False

    # Save the change.
    session.commit()

    # Reload the sub-category with the latest database values.
    session.refresh(sub_category)

    # Hand the deactivated sub-category back to the caller.
    return sub_category


def activate_sub_category(
    session: Session, sub_category_details: SubCategoryActivate
) -> SubCategory:
    """Activate a sub-category, after checking rules SUB-R5 and SUB-R3.

    A sub-category cannot be activated while its category is inactive.

    Raises:
        SubCategoryNotFoundException: if no sub-category exists with the given id.
        SubCategoryConflictException: if the sub-category is already active,
            or its category is inactive.
    """

    # Get the sub-category to activate, or raise SubCategoryNotFoundException.
    sub_category = get_required_sub_category(
        session, sub_category_details.sub_category_id
    )

    # Refuse if the sub-category is already active (rule SUB-R5).
    if sub_category.is_active:
        raise SubCategoryConflictException(
            f"SUB-R5: Sub-category with id '{sub_category_details.sub_category_id}' is already active"
        )

    # Its category must be active too (rule SUB-R3).
    get_required_active_category(session, sub_category.category_id)

    # Activate the sub-category.
    sub_category.is_active = True

    # Save the change.
    session.commit()

    # Reload the sub-category with the latest database values.
    session.refresh(sub_category)

    # Hand the activated sub-category back to the caller.
    return sub_category


def rename_sub_category(
    session: Session, sub_category_details: SubCategoryRename
) -> SubCategory:
    """Rename a sub-category, active or inactive, after checking rule SUB-R6
    (which applies SUB-R1, SUB-R2 and SUB-R4 to the new name)."""

    # Get the sub-category to rename, or raise SubCategoryNotFoundException.
    sub_category = get_required_sub_category(
        session, sub_category_details.sub_category_id
    )

    # Clean and check the new name with the shared rules (COM-R1, SUB-R1, SUB-R2).
    name = validate_sub_category_name(sub_category_details.new_sub_category_name)

    # Refuse a rename to the name it already has (rule SUB-R6).
    if name == sub_category.sub_category_name:
        raise SubCategoryConflictException(
            f"SUB-R6: Sub-category with ID {sub_category.sub_category_id} already has the name '{name}'"
        )

    # Look for another sub-category with this name in the same category (rule SUB-R4).
    query = select(SubCategory).where(
        SubCategory.sub_category_name == name,
        SubCategory.category_id == sub_category.category_id,
        SubCategory.sub_category_id != sub_category.sub_category_id,
    )
    result = session.execute(query).scalar_one_or_none()

    # Refuse a name that is already taken in this category (rule SUB-R4).
    if result is not None:
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{name}' already exists in this category"
        )

    # Give the sub-category its new name.
    sub_category.sub_category_name = name

    # Save it; the unique constraint stops a race (rule SUB-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{name}' already exists in this category"
        ) from None

    # Reload, then hand it back.
    session.refresh(sub_category)
    return sub_category


def move_sub_category(
    session: Session, sub_category_details: SubCategoryMove
) -> SubCategory:
    """Move a sub-category to another category, after checking rule SUB-R7
    (the target must exist and be active, differ from the current category,
    and not already have a sub-category with this name).

    Raises:
        SubCategoryNotFoundException: if the sub-category or the target
            category does not exist.
        SubCategoryConflictException: if the target is the current category,
            is inactive, or already has a sub-category with this name.
    """

    # Get the sub-category to move, or raise SubCategoryNotFoundException.
    sub_category = get_required_sub_category(
        session, sub_category_details.sub_category_id
    )

    # Refuse a move to the category it is already in (rule SUB-R7).
    if sub_category_details.new_category_id == sub_category.category_id:
        raise SubCategoryConflictException(
            f"SUB-R7: Sub-category with ID {sub_category.sub_category_id} is already in category {sub_category.category_id}"
        )

    # The target category must exist and be active (rule SUB-R3).
    get_required_active_category(session, sub_category_details.new_category_id)

    # Look for a sub-category with this name in the target category (rule SUB-R4).
    query = select(SubCategory).where(
        SubCategory.sub_category_name == sub_category.sub_category_name,
        SubCategory.category_id == sub_category_details.new_category_id,
    )
    result = session.execute(query).scalar_one_or_none()

    # Refuse if the name is already taken there (rule SUB-R4).
    if result is not None:
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{sub_category.sub_category_name}' already exists in the target category"
        )

    # Move the sub-category to the target category.
    sub_category.category_id = sub_category_details.new_category_id

    # Save it; if another request took the same name there meanwhile, the
    # unique constraint stops it (rule SUB-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise SubCategoryConflictException(
            f"SUB-R4: Sub-category with name '{sub_category.sub_category_name}' already exists in the target category"
        ) from None

    # Reload the sub-category with the latest database values.
    session.refresh(sub_category)

    # Hand the moved sub-category back to the caller.
    return sub_category
