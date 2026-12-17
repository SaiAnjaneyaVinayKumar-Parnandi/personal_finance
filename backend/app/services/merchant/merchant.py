"""
Personal Finance Management System (PFMS)
Merchant service

Purpose:
    Holds the business rules for merchants (MER-R1 to MER-R10). Every
    function that reads or changes merchants lives here. A broken rule
    raises a typed exception (not found, conflict or validation) whose message
    starts with the rule id (rule COM-R3).

Notes:
    The service knows nothing about HTTP. The router calls it and turns its
    exceptions into HTTP answers. The name and the location are cleaned by
    the merchant helper (rule MER-R1) before any check. The name and
    location pair must be unique (rule MER-R4): the service checks it first,
    so the error has a clear message, and the database constraint is the
    safety net.
"""

# Standard library imports
# Regular expressions, used to check that a merchant name or location has only
# letters, digits, spaces and the characters - & ' / . ( ) (MER-R2, MER-R3).
import re

# Third-party imports
# Query builder for reading merchants from the database.
from sqlalchemy import select

# The error the database raises when a constraint is broken, such as a
# duplicate merchant name and location.
from sqlalchemy.exc import IntegrityError

# The type of a database session, which every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found, a clash with the current state, and bad input.
from app.exceptions.merchant.merchant import (
    MerchantConflictException,
    MerchantNotFoundException,
    MerchantValidationException,
)

# Merchant-only name cleaning: trim, single spaces, InitCap, abbreviations,
# and a lower-case letter after an apostrophe (rule MER-R1).
from app.helpers.names import clean_merchant_text

# The merchant table, used to read and change merchants.
from app.models.merchant.merchant import Merchant

# The request shapes the service receives, one for each action.
from app.schemas.merchant.merchant import (
    MerchantActivate,
    MerchantCreate,
    MerchantDeactivate,
    MerchantLocationUpdate,
    MerchantRename,
    MerchantRenameLocation,
)


def get_all_merchants(session: Session) -> list[Merchant]:
    """Return every merchant in the database."""

    # Build a query that selects every row of the merchant table,
    # sorted by id so the order stays the same after updates.
    query = select(Merchant).order_by(Merchant.merchant_id)

    # Run the query and collect the merchants into a plain list.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def get_merchant_by_id(session: Session, merchant_id: int) -> Merchant:
    """Return the merchant with the given id, or raise MerchantNotFoundException
    if it does not exist (rule MER-R6)."""

    # Build a query that selects the row of the merchant table with the given id.
    query = select(Merchant).where(Merchant.merchant_id == merchant_id)

    # Run the query and collect the result into a single object.
    result = session.execute(query).scalar_one_or_none()

    # If there was no such merchant, raise an exception.
    if result is None:
        raise MerchantNotFoundException(
            f"MER-R6: Merchant with ID {merchant_id} doesn't exist"
        )

    # Hand the merchant back to the caller.
    return result


def get_valid_merchant_name(raw_name: str) -> str:
    """Return the cleaned merchant name (rule MER-R1) if it is valid (rule MER-R2);
    raise MerchantValidationException otherwise."""

    # Clean the name first: trim, single spaces, InitCap (rule MER-R1).
    name = clean_merchant_text(raw_name)

    # The name is required: a blank name is empty after cleaning (rule MER-R2).
    if name == "":
        raise MerchantValidationException("MER-R2: Merchant name is required")

    # The name has at most 50 characters after cleaning (rule MER-R2).
    if len(name) > 50:
        raise MerchantValidationException(
            "MER-R2: Merchant name must have at most 50 characters"
        )

    # The name may contain only letters, digits, spaces and - & ' / . ( ) (rule MER-R2).
    if not re.fullmatch(r"[A-Za-z0-9 &'/.() \-]+", name):
        raise MerchantValidationException(
            "MER-R2: Merchant name may contain only letters, digits, spaces and - & ' / . ()"
        )

    # Hand the cleaned text back to the caller.
    return name


def get_valid_location(raw_location: str | None) -> str | None:
    """Return the cleaned location (rule MER-R1), or None when it is missing or
    blank (rule MER-R3); raise MerchantValidationException if it is invalid."""

    # No location was sent: keep it empty (stored as NULL, rule MER-R3).
    if raw_location is None:
        return None

    # Clean the location first: trim, single spaces, InitCap (rule MER-R1).
    location = clean_merchant_text(raw_location)

    # A blank location (only spaces) is also stored as NULL (rule MER-R3).
    if not location:
        return None

    # Check that the location contains only letters, digits, spaces
    # and the characters - & ' / . ( ) (rule MER-R3).
    if not re.fullmatch(r"[A-Za-z0-9 &'/.() \-]+", location):
        raise MerchantValidationException(
            "MER-R3: Merchant location can only contain letters, digits, spaces and - & ' / . ()"
        )

    # Check that the location is at most 80 characters long (rule MER-R3).
    if len(location) > 80:
        raise MerchantValidationException(
            "MER-R3: Merchant location cannot exceed 80 characters"
        )

    # Hand the cleaned location back to the caller.
    return location


def check_merchant_is_unique(
    session: Session, name: str, location: str | None, merchant_id: int | None = None
) -> None:
    """Raise MerchantConflictException if another merchant already has this name
    and location (rule MER-R4). A missing location counts as a value. The merchant
    with merchant_id, if given, is ignored, so an edit does not clash with itself."""

    # Build a query that selects the merchants with this name and location. A
    # missing location (NULL) matches another missing location (rule MER-R4).
    query = select(Merchant).where(
        Merchant.merchant_name == name, Merchant.location.is_not_distinct_from(location)
    )

    # An edited merchant must not clash with itself, so leave it out.
    if merchant_id is not None:
        query = query.where(Merchant.merchant_id != merchant_id)

    # Run the query and get the first matching merchant, or None if there is none.
    existing = session.execute(query).scalars().first()

    # Another merchant with the same name and location exists (rule MER-R4).
    if existing is not None:
        raise MerchantConflictException(
            "MER-R4: Merchant with this name and location already exists"
        )


def create_merchant(session: Session, merchant_details: MerchantCreate) -> Merchant:
    """Add a new merchant, always active (rule MER-R5). The name and location are
    cleaned and checked (rules MER-R1 to MER-R3), and the pair must be unique
    (rule MER-R4)."""

    # Clean and check the name (rules MER-R1, MER-R2); a bad name raises a validation error.
    name = get_valid_merchant_name(merchant_details.merchant_name)

    # Clean and check the location (rules MER-R1, MER-R3); a blank location becomes None.
    location = get_valid_location(merchant_details.location)

    # The name and location pair must be unique (rule MER-R4); a clash raises a conflict.
    check_merchant_is_unique(session, name, location)

    # Build the new merchant, always active (rule MER-R5).
    new_merchant = Merchant(merchant_name=name, location=location, is_active=True)

    # Add the new merchant to the session.
    session.add(new_merchant)

    # Save it; if another request saved the same name meanwhile, the unique
    # constraint stops it (rule MER-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise MerchantConflictException(
            f"MER-R4: Merchant with name '{name}' and '{location}' is already exists"
        ) from None

    # Refresh the session to get the new merchant's id and other database-generated fields.
    session.refresh(new_merchant)

    # Hand the new merchant back to the caller.
    return new_merchant


def deactivate_merchant(
    session: Session, merchant_details: MerchantDeactivate
) -> Merchant:
    """Deactivate a merchant (rule MER-R6). A merchant that does not exist is
    not found, and one that is already inactive is a conflict."""

    # Get the merchant from the database.
    merchant = get_merchant_by_id(session, merchant_details.merchant_id)

    # Refuse if the merchant is already deactivated (rule MER-R6).
    if not merchant.is_active:
        raise MerchantConflictException(
            f"MER-R6: Merchant with id '{merchant_details.merchant_id}' is already deactivated"
        )

    # Deactivate merchant
    merchant.is_active = False

    # Commit the session.
    session.commit()

    # Refresh the session to get any database-generated fields.
    session.refresh(merchant)

    # Hand the deactivated merchant back to the caller.
    return merchant


def activate_merchant(session: Session, merchant_details: MerchantActivate) -> Merchant:
    """Reactivate a merchant (rule MER-R6). A merchant that does not exist is
    not found, and one that is already active is a conflict."""

    # Get the merchant from the database.
    merchant = get_merchant_by_id(session, merchant_details.merchant_id)

    # Refuse if the merchant is already active (rule MER-R6).
    if merchant.is_active:
        raise MerchantConflictException(
            f"MER-R6: Merchant with ID '{merchant_details.merchant_id}' is already active"
        )

    # Activate merchant
    merchant.is_active = True

    # Commit the session.
    session.commit()

    # Refresh the session to get any database-generated fields.
    session.refresh(merchant)

    # Hand the activated merchant back to the caller.
    return merchant


def rename_merchant(session: Session, merchant_details: MerchantRename) -> Merchant:
    """Rename a merchant, also when inactive (rule MER-R7). The new name is cleaned
    and checked (rules MER-R1, MER-R2); the location stays. Renaming to the name
    it already has is a conflict, and so is a name and location that another
    merchant already has (rule MER-R4)."""

    # Get the merchant from the database; a missing id raises not found (rule MER-R6).
    merchant = get_merchant_by_id(session, merchant_details.merchant_id)

    # Clean and check the new name (rules MER-R1, MER-R2); a bad name raises a validation error.
    name = get_valid_merchant_name(merchant_details.new_merchant_name)

    # Refuse if the new name is the same as the current one (rule MER-R7).
    if merchant.merchant_name == name:
        raise MerchantConflictException(
            f"MER-R7: Merchant with ID '{merchant.merchant_id}' already has the name '{name}'"
        )

    # The new name with the current location must not belong to another merchant (rule MER-R4).
    check_merchant_is_unique(session, name, merchant.location)

    # Rename the merchant; the location stays as it is.
    merchant.merchant_name = name

    # Save the new name; if another request saved the same name and location
    # meanwhile, the unique constraint stops it (rule MER-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise MerchantConflictException(
            f"MER-R4: Merchant '{name}' with this location already exists"
        ) from None

    # Refresh the session to get any database-generated fields.
    session.refresh(merchant)

    # Hand the renamed merchant back to the caller.
    return merchant


def change_merchant_location(
    session: Session, merchant_details: MerchantLocationUpdate
) -> Merchant:
    """Change or clear a merchant's location, also when inactive (rule MER-R8).
    The new location is cleaned and checked (rules MER-R1, MER-R3); the name stays.
    Setting the location it already has is a conflict, and so is a name and
    location that another merchant already has (rule MER-R4)."""

    # Get the merchant from the database; a missing id raises not found (rule MER-R6).
    merchant = get_merchant_by_id(session, merchant_details.merchant_id)

    # Clean and check the new location (rules MER-R1, MER-R3); a blank location becomes None.
    location = get_valid_location(merchant_details.new_location)

    # Refuse if the new location is the same as the current one, including NULL to NULL (rule MER-R8).
    if merchant.location == location:
        raise MerchantConflictException(
            f"MER-R8: Merchant with ID '{merchant.merchant_id}' already has this location"
        )

    # The current name with the new location must not belong to another merchant (rule MER-R4).
    check_merchant_is_unique(session, merchant.merchant_name, location)

    # Change the location; the name stays as it is.
    merchant.location = location

    # Save the new location; if another request saved the same name and location
    # meanwhile, the unique constraint stops it (rule MER-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise MerchantConflictException(
            f"MER-R4: Merchant '{merchant.merchant_name}' with this location already exists"
        ) from None

    # Refresh the session to get any database-generated fields.
    session.refresh(merchant)

    # Hand the changed merchant back to the caller.
    return merchant


def update_merchant_name_and_location(
    session: Session, merchant_details: MerchantRenameLocation
) -> Merchant:
    """Change a merchant's name and location together, also when inactive
    (rule MER-R10). Both are cleaned and checked (rules MER-R1 to MER-R3). It is
    accepted when at least one of them changes; if neither does, it is a
    conflict. The new pair must not belong to another merchant (rule MER-R4)."""

    # Get the merchant from the database; a missing id raises not found (rule MER-R6).
    merchant = get_merchant_by_id(session, merchant_details.merchant_id)

    # Clean and check the new name (rules MER-R1, MER-R2).
    name = get_valid_merchant_name(merchant_details.new_merchant_name)

    # Clean and check the new location (rules MER-R1, MER-R3); a blank location becomes None.
    location = get_valid_location(merchant_details.new_location)

    # Refuse if neither the name nor the location changes, including NULL to NULL (rule MER-R10).
    if merchant.merchant_name == name and merchant.location == location:
        raise MerchantConflictException(
            f"MER-R10: Merchant with ID '{merchant.merchant_id}' already has this name and location"
        )

    # The new name with the new location must not belong to another merchant (rule MER-R4).
    check_merchant_is_unique(session, name, location, merchant.merchant_id)

    # Change the name and the location together.
    merchant.merchant_name = name
    merchant.location = location

    # Save both; if another request saved the same name and location
    # meanwhile, the unique constraint stops it (rule MER-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise MerchantConflictException(
            f"MER-R4: Merchant '{name}' with this '{location}' already exists"
        ) from None

    # Refresh the session to get any database-generated fields.
    session.refresh(merchant)

    # Hand the updated merchant back to the caller.
    return merchant
