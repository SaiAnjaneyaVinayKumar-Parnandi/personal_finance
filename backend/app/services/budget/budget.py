"""
Personal Finance Management System (PFMS)
Budget service

Purpose:
    Holds the business rules for budget lines: adding a line for the next
    budget month and viewing the lines of one budget month. Each function
    checks the rules, talks to the database and raises a budget exception
    with its rule id when a rule is broken.

Notes:
    A budget line is insert-only, so there is no update, deactivate or
    delete function. A line can only be added for the next calendar month
    (BUD-R10), for an active category (BUD-R6), with a planned amount above
    0 and at most 2 decimals (BUD-R5). The same month, year and category
    cannot be added twice (BUD-R4); the service checks this first and the
    database constraint is the safety net. Remarks are cleaned before
    saving (BUD-R9). Viewing needs a budget month from 1 to 12 and a
    year, and returns the lines ordered by category name (BUD-R11).
"""

# Standard library imports
# date: today's date, to work out the next budget month (BUD-R10).
from datetime import date

# Decimal: the exact money type, to check the amount's decimal places (BUD-R5).
from decimal import Decimal

# Third-party imports
# select: query builder for reading budget lines and categories.
from sqlalchemy import select

# IntegrityError: the error the database raises when a constraint is broken,
# such as a duplicate budget line (BUD-R4).
from sqlalchemy.exc import IntegrityError

# Session: the type of the database session every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found (404), conflict (409) and
# validation (422).
from app.exceptions.budget.budget import (
    BudgetConflictException,
    BudgetNotFoundException,
    BudgetValidationException,
)

# Budget: the budget table, used to read and add budget lines.
from app.models.budget.budget import Budget

# Category: the category table, used to check the category exists and is
# active (BUD-R6).
from app.models.category.category import Category

# BudgetCreate: the request shape the service receives to add a budget line.
from app.schemas.budget.budget import BudgetCreate


def get_required_active_category(session: Session, category_id: int) -> Category:
    """Return the category with the given id if it exists and is active (rule BUD-R6);
    raise BudgetNotFoundException or BudgetConflictException otherwise."""

    # Build a query that selects the row of the category table with the given id.
    query = select(Category).where(Category.category_id == category_id)

    # Run the query and get the one matching category, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # The category must exist (rule BUD-R6).
    if result is None:
        raise BudgetNotFoundException(
            f"BUD-R6: Category with ID {category_id} doesn't exist"
        )

    # The category must be active: a new budget line cannot be added for an
    # inactive category (rule BUD-R6).
    if not result.is_active:
        raise BudgetConflictException(
            f"BUD-R6: Category with ID {category_id} is inactive"
        )

    # Hand the category back to the caller.
    return result


def create_budget(session: Session, budget_details: BudgetCreate) -> Budget:
    """Add a budget line for the next budget month and return it.

    Rules checked: the month is 1 to 12 and it is the next calendar month
    (BUD-R10), the amount is above 0 with at most 2 decimals (BUD-R5), the
    remarks are cleaned and at most 200 characters (BUD-R9), the category
    exists and is active (BUD-R6) and the line is not a duplicate (BUD-R4).
    Raises BudgetValidationException, BudgetNotFoundException or
    BudgetConflictException when a rule is broken."""

    # Today's date, used to work out the next budget month (rule BUD-R10).
    today_date = date.today()

    # The next budget month is the month after today. December rolls into
    # January of the next year (rule BUD-R10).
    if today_date.month == 12:
        next_year = today_date.year + 1
        next_month = 1
    else:
        next_month = today_date.month + 1
        next_year = today_date.year

    # The budget month and year must be the next budget month and year worked
    # out above; any other month or year is refused (rule BUD-R10).
    if (
        budget_details.budget_month != next_month
        or budget_details.budget_year != next_year
    ):
        raise BudgetValidationException(
            f"BUD-R10: Budget can only be created for the next month, {next_month}/{next_year}"
        )

    # The planned amount must be above 0 (rule BUD-R5).
    if budget_details.planned_amount <= 0:
        raise BudgetValidationException("BUD-R5: Planned amount must be above 0")

    # The planned amount can have at most 2 decimal places (rule BUD-R5).
    if budget_details.planned_amount != budget_details.planned_amount.quantize(
        Decimal("0.01")
    ):
        raise BudgetValidationException(
            "BUD-R5: Planned amount can have at most 2 decimal places"
        )

    # Remarks are optional. When given, trim the ends and collapse repeated
    # spaces (rule BUD-R9).
    remarks = budget_details.remarks

    if remarks is not None:
        remarks = " ".join(remarks.split())
        # The cleaned remarks can have at most 200 characters (rule BUD-R9).
        if len(remarks) > 200:
            raise BudgetValidationException(
                "BUD-R9: Remarks can have at most 200 characters"
            )

    # A blank remark is saved as None, not as empty text (rule BUD-R9).
    if remarks == "":
        remarks = None

    # The category must exist and be active (rule BUD-R6).
    get_required_active_category(session, budget_details.category_id)

    # The same budget month, year and category cannot be added twice
    # (rule BUD-R4).
    query = select(Budget).where(
        Budget.budget_month == budget_details.budget_month,
        Budget.budget_year == budget_details.budget_year,
        Budget.category_id == budget_details.category_id,
        Budget.sub_category_id.is_(None),
    )

    # Run the query and get the existing line, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # A line for the same month, year and category already exists (rule BUD-R4).
    if result is not None:
        raise BudgetConflictException(
            f"BUD-R4: Budget for category ID {budget_details.category_id} already exists for {budget_details.budget_month}/{budget_details.budget_year}"
        )

    # The planned amount can be at most 9999999999.99, the most the column
    # holds (rule BUD-R5).
    if budget_details.planned_amount > Decimal("9999999999.99"):
        raise BudgetValidationException(
            "BUD-R5: Planned amount can be at most 9999999999.99"
        )

    # Build the new budget line from the checked values. The remarks are the
    # cleaned ones, and the sub-category stays empty in version 1 (rule BUD-R1).
    new_budget = Budget(
        budget_month=next_month,
        budget_year=next_year,
        category_id=budget_details.category_id,
        planned_amount=budget_details.planned_amount,
        remarks=remarks,
    )

    # Add the new line to the session; nothing is saved until the commit below.
    session.add(new_budget)

    # Save the line. If two requests get past the duplicate check above at the
    # same time, the database's unique constraint raises IntegrityError; undo
    # the failed save and report the same conflict (rule BUD-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise BudgetConflictException(
            f"BUD-R4: Budget for category ID {budget_details.category_id} already exists for {budget_details.budget_month}/{budget_details.budget_year}"
        )

    # Reload the saved line so the generated budget id is filled in.
    session.refresh(new_budget)

    # Hand the new budget back to the caller.
    return new_budget


def get_budget_by_month(
    session: Session, budget_month: int, budget_year: int
) -> list[Budget]:
    """Return the budget lines of one budget month, ordered by category name.

    Rules checked: the budget month is 1 to 12 (BUD-R11). A month with no
    lines gives an empty list, not an error.
    Raises BudgetValidationException when the month is not between 1 and 12."""

    # The budget month must be from 1 to 12 (rule BUD-R11).
    if budget_month < 1 or budget_month > 12:
        raise BudgetValidationException("BUD-R11: Budget month must be from 1 to 12")

    # Read the lines of this budget month and year, ordered by category name
    # (rule BUD-R11).
    query = (
        select(Budget)
        .join(Category, Budget.category_id == Category.category_id)
        .where(Budget.budget_month == budget_month, Budget.budget_year == budget_year)
        .order_by(Category.category_name)
    )

    # Run the query and return every line found; a month with no lines gives
    # an empty list (rule BUD-R11).
    result = list(session.execute(query).scalars().all())

    # Hand the budget lines back to the caller.
    return result
