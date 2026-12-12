"""
Personal Finance Management System (PFMS)
Account service

Purpose:
    Holds the business rules for accounts (ACC-R1 to ACC-R16). Every function
    that changes or reads accounts lives here. A broken rule raises a typed
    exception (not found, conflict or validation) whose message starts with
    the rule id.

Notes:
    The service knows nothing about HTTP. The router calls it and turns its
    exceptions into HTTP answers.
"""

# Standard library imports
# Regular expressions, used to check that an account name has only letters and spaces.
import re

# Third-party imports
# Query builder for reading accounts from the database.
from sqlalchemy import select

# The error the database raises when a constraint is broken, such as a
# duplicate account name.
from sqlalchemy.exc import IntegrityError

# The type of a database session, which every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Exceptions the rules raise: not found, a clash with the current state, and bad input.
from app.exceptions.account.account import (
    AccountConflictException,
    AccountNotFoundException,
    AccountValidationException,
)

# The account table, used to read and change accounts.
from app.models.account.account import Account

# The request and response shapes the service receives and returns, one for each action.
from app.schemas.account.account import (
    AccountActivate,
    AccountCreate,
    AccountDeactivate,
    AccountSalaryActivate,
    AccountSalaryDeactivate,
    AccountTypeUpdate,
)


def get_all_accounts(session: Session) -> list[Account]:
    """Return every account in the database."""

    # Build a query that selects every row of the account table,
    # sorted by id so the order stays the same after updates.
    query = select(Account).order_by(Account.account_id)

    # Run the query and collect the accounts into a plain list.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def get_required_account_details(session: Session, account_id: int) -> Account:
    """Return the account with the given id, or raise AccountNotFoundException."""

    # Build a query that selects the account with the given id.
    query = select(Account).where(Account.account_id == account_id)

    # Run the query and get the one matching account, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # If no account was found, raise an exception.
    if result is None:
        raise AccountNotFoundException(f"Account with ID {account_id} doesn't exist")

    # Hand the account back to the caller.
    return result


def get_valid_replacement(
    session: Session, account: Account, replacement_account_id: int | None
) -> Account:
    """Return the replacement account if it can take the Primary and Salary status.

    Checks rules ACC-R3 and ACC-R11: an id was sent, the account exists, it
    differs from the account giving up the status, it is active, and it does
    not already hold the status. Raises the matching exception otherwise.
    """
    # A replacement account id is required (rule ACC-R3).
    if replacement_account_id is None:
        raise AccountConflictException(
            "ACC-R3: Replacement Account ID cannot be null for a Primary and Salary account"
        )

    # Get the replacement account, or raise AccountNotFoundException (rule ACC-R11).
    replacement_account = get_required_account_details(session, replacement_account_id)

    # The replacement must be a different account (rule ACC-R11).
    if account.account_id == replacement_account.account_id:
        raise AccountConflictException(
            "ACC-R11: Replacement account cannot be the same as the requested account"
        )

    # The replacement must be active (rule ACC-R11).
    if not replacement_account.is_active:
        raise AccountConflictException("ACC-R11: Replacement account must be active")

    # The replacement must not already hold the status (rule ACC-R11).
    if replacement_account.is_primary and replacement_account.is_salary_account:
        raise AccountConflictException(
            "ACC-R11: Replacement account can't be a primary and salary account"
        )

    # Hand the checked replacement back to the caller.
    return replacement_account


def create_account(session: Session, account_details: AccountCreate) -> Account:
    """Create a new account, after checking rules ACC-R5 to ACC-R10."""

    # Clean the name: remove extra spaces and convert it to upper case (rule ACC-R5).
    account_name = " ".join(account_details.account_name.split()).upper()

    # Check that the account name is not empty (rule ACC-R5).
    if not account_name:
        raise AccountValidationException("ACC-R5: Account name cannot be empty")

    # Check that the account name contains only letters and spaces (rule ACC-R5).
    if not re.fullmatch(r"[A-Za-z ]+", account_name):
        raise AccountValidationException(
            "ACC-R5: Account name can only contain letters and spaces"
        )

    # Check that the account name is at most 18 characters (rule ACC-R5).
    if len(account_name) > 18:
        raise AccountValidationException(
            "ACC-R5: Account name cannot be longer than 18 characters"
        )

    # Primary and Salary must be set together, both true or both false (rule ACC-R10).
    if account_details.is_primary != account_details.is_salary_account:
        raise AccountValidationException(
            "ACC-R10: Primary and Salary must be set together"
        )

    # Build a query for an account that already has this name (rule ACC-R6).
    query = select(Account).where(Account.account_name == account_name)

    # Run the query and get the one matching account, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # Refuse a name that is already taken (rule ACC-R6).
    if result is not None:
        raise AccountConflictException(
            f"ACC-R6: Account with name '{account_name}' already exists"
        )

    # Only a request for the Primary and Salary status needs this check (rule ACC-R9).
    if account_details.is_primary:
        # Find the account that already holds the Primary and Salary status (rule ACC-R9).
        dup_query = select(Account).where(Account.is_primary)

        # Run the query and get the one matching account, or None if there is none.
        dup_result = session.execute(dup_query).scalar_one_or_none()

        # Refuse to create an account if one already holds the Primary and Salary status (rule ACC-R9).
        if dup_result is not None:
            raise AccountConflictException(
                "ACC-R9: An account with Primary and Salary status already exists"
            )

    # Build the new account; is_active is always true for a new account (rule ACC-R8).
    new_account = Account(
        account_name=account_name,
        account_type=account_details.account_type,
        is_primary=account_details.is_primary,
        is_salary_account=account_details.is_salary_account,
        is_active=True,
    )

    # Add the new account to the session.
    session.add(new_account)

    # Save the account; if another request took the same name meanwhile,
    # the unique constraint stops it (rule ACC-R6).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise AccountConflictException(
            f"ACC-R6: Account with name '{account_name}' already exists"
        ) from None

    # Refresh the session to get the new account's id and other database-generated fields.
    session.refresh(new_account)

    # Hand the new account back to the caller.
    return new_account


def validate_account_setup(session: Session) -> None:
    """Check that the account setup is complete (rules ACC-R1, ACC-R2, ACC-R13).

    Setup is complete when exactly one account holds the Primary and Salary
    status and that account is active. Raises AccountConflictException
    otherwise.
    """

    # Build a query for the accounts that hold the Primary and Salary status.
    holder_query = select(Account).where(Account.is_primary)

    # Run it and collect every account that holds the status.
    holders = session.execute(holder_query).scalars().all()

    # At least one account must hold the status (rule ACC-R1).
    if len(holders) == 0:
        raise AccountConflictException(
            "ACC-R1: No account holds the Primary and Salary status"
        )

    # At most one account may hold the status (rule ACC-R1).
    if len(holders) > 1:
        raise AccountConflictException(
            "ACC-R1: More than one account holds the Primary and Salary status"
        )

    # The account that holds the status must be active (rule ACC-R2).
    if not holders[0].is_active:
        raise AccountConflictException(
            "ACC-R2: A primary and salary account should be active"
        )


def deactivate_account(session: Session, account_details: AccountDeactivate) -> Account:
    """Deactivate an account after checking rules ACC-R2, ACC-R3, ACC-R11, ACC-R14, ACC-R15."""

    # Get the account to deactivate, or raise AccountNotFoundException.
    account = get_required_account_details(session, account_details.account_id)

    # An account that is already inactive cannot be deactivated again (rule ACC-R15).
    if not account.is_active:
        raise AccountConflictException(
            f"ACC-R15: Account with ID '{account_details.account_id}' is already inactive"
        )

    # The Primary and Salary account needs a replacement (rule ACC-R3).
    if account.is_primary:

        # Get the replacement, after the helper has checked rule ACC-R11 (or raised).
        replacement_account = get_valid_replacement(
            session, account, account_details.replacement_account_id
        )

        # Move the status: the old holder loses it and the replacement gets it (rule ACC-R10).
        account.is_primary = False
        account.is_salary_account = False

        # Flush the session to send the old holder's change to the database now,
        # before the new account is changed.
        session.flush()

        # The replacement account receives the status (rule ACC-R10).
        replacement_account.is_primary = True
        replacement_account.is_salary_account = True

    else:

        # At least one other account must stay active (rule ACC-R14).
        ch_query = (
            select(Account)
            .where(Account.is_active, Account.account_id != account.account_id)
            .limit(1)
        )

        # Execute the active account lookup query
        ch_account = session.execute(ch_query).scalar_one_or_none()

        # Reject the request if no other active account would remain (rule ACC-R14).
        if ch_account is None:
            raise AccountConflictException(
                "ACC-R14: At least one account must always remain active"
            )

    # Deactivate the requested account
    account.is_active = False

    # Commit the account status changes to the database
    session.commit()

    # Refresh the account object with the latest database values
    session.refresh(account)

    # Hand the updated account back to the caller.
    return account


def activate_account(session: Session, account_details: AccountActivate) -> Account:
    """Activate an inactive account, after checking rule ACC-R15."""

    # Get the account to activate, or raise AccountNotFoundException.
    account = get_required_account_details(session, account_details.account_id)

    # An account that is already active cannot be activated again (rule ACC-R15).
    if account.is_active:
        raise AccountConflictException(
            "ACC-R15: Account is already active and cannot be activated again"
        )

    # Activate the requested account
    account.is_active = True

    # Commit the account status changes to the database
    session.commit()

    # Refresh the account object with the latest database values
    session.refresh(account)

    # Hand the updated account back to the caller.
    return account


def deactivate_salary_status(
    session: Session, account_details: AccountSalaryDeactivate
) -> Account:
    """Move the Primary and Salary status to a replacement account.

    Both accounts stay active; only the two flags move (rules ACC-R10,
    ACC-R11 and ACC-R16).
    """

    # Get the account to move the status from, or raise AccountNotFoundException.
    account = get_required_account_details(session, account_details.account_id)

    # Only the account that holds the status can give it up (rule ACC-R16).
    if not account.is_primary:
        raise AccountConflictException(
            f"ACC-R16: The account '{account.account_id}' given does not hold the Primary and Salary status"
        )

    # Get the replacement, after the helper has checked rule ACC-R11 (or raised).
    replacement_account = get_valid_replacement(
        session, account, account_details.replacement_account_id
    )

    # Move the status: the old holder loses it and the replacement gets it (rule ACC-R10).
    account.is_primary = False
    account.is_salary_account = False

    # Flush the session to send the old holder's
    # change to the database now,
    # before the new account is changed.
    session.flush()

    # The replacement account receives the status (rule ACC-R10).
    replacement_account.is_primary = True
    replacement_account.is_salary_account = True

    # Commit the account status changes to the database
    session.commit()

    # Refresh the account object with the latest database values
    session.refresh(account)

    # Hand the updated account back to the caller.
    return account


def activate_salary_status(
    session: Session, account_details: AccountSalaryActivate
) -> Account:
    """Give the Primary and Salary status to an account.

    The current holder, if there is one, gives it up; both accounts stay
    active (rules ACC-R4, ACC-R10, ACC-R12 and ACC-R16).
    """

    # Get the account that will receive the status, or raise AccountNotFoundException.
    account = get_required_account_details(session, account_details.account_id)

    # An account that already holds the status cannot be given it again (rule ACC-R16).
    if account.is_primary:
        raise AccountConflictException(
            f"ACC-R16: The account '{account.account_id}' already holds Primary and Salary status"
        )

    # An inactive account cannot be given the status (rule ACC-R4).
    if not account.is_active:
        raise AccountConflictException(
            "ACC-R4: An inactive account cannot be given the Primary and Salary status"
        )

    # Build a query for the account that holds the status now (rule ACC-R1).
    holder_query = select(Account).where(Account.is_primary)

    # Run it: the current holder, or None during the first setup (rule ACC-R12).
    current_holder = session.execute(holder_query).scalar_one_or_none()

    # The current holder, if any, gives up the status (rule ACC-R10).
    if current_holder is not None:
        # The old holder is no longer Primary.
        current_holder.is_primary = False

        # The old holder is no longer Salary.
        current_holder.is_salary_account = False

    # Send the old holder's change to the database now, before the new account is changed.
    # Without this, both updates go out together in id order
    # and can break the one-salary-holder index.
    session.flush()

    # The account receives the status (rule ACC-R10).
    account.is_primary = True
    account.is_salary_account = True

    # Commit the account status changes to the database
    session.commit()

    # Refresh the account object with the latest database values
    session.refresh(account)

    # Hand the updated account back to the caller.
    return account


def update_account_type(
    session: Session, account_details: AccountTypeUpdate
) -> Account:
    """Change the type of an account (rule ACC-R7)."""

    # Get the account to change, or raise AccountNotFoundException.
    account = get_required_account_details(session, account_details.account_id)

    # Set the new type; the schema has already cleaned and checked it (rule ACC-R7).
    account.account_type = account_details.account_type

    # Commit the type change to the database
    session.commit()

    # Refresh the account object with the latest database values
    session.refresh(account)

    # Hand the updated account back to the caller.
    return account
