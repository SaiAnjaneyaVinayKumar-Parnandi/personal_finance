"""
Personal Finance Management System (PFMS)
Account schemas

Purpose:
    Defines the shape of the data that enters and leaves the API for accounts,
    and cleans the account type (rule ACC-R7) before it is checked.

Notes:
    Rules about the state of the data (which account is primary, when an account
    may be deactivated) are enforced in the service, not here.
"""

# Standard library imports
# Attaches extra behaviour (here, cleaning) to a type.
from typing import Annotated

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: model settings. BeforeValidator: cleans a value
# before Pydantic checks it.
from pydantic import BaseModel, BeforeValidator, ConfigDict

# Local imports
# Allowed values for the account type (rule ACC-R7).
from app.enums.account.account_type import AccountType


def clean_account_type(value: object) -> object:
    """Tidy an account type before Pydantic checks it (rule ACC-R7).
    Trims the ends, collapses repeated spaces and applies title case, so
    "  physical   CASH " becomes "Physical Cash". Non-text values are
    returned unchanged for Pydantic to reject.
    """
    # Leave anything that is not text alone; Pydantic rejects it with its own message.
    if not isinstance(value, str):
        return value

    # Trim the ends and collapse repeated spaces into one.
    value = " ".join(value.split())

    # Title case, so "physical CASH" matches "Physical Cash".
    value = value.title()

    # Return the cleaned-up value to Pydantic,
    # which will check that it is one of the allowed values.
    return value


# The account type with its cleaning attached: any schema field declared as
# CleanAccountType is tidied by clean_account_type, then checked against
# AccountType (rule ACC-R7).
CleanAccountType = Annotated[AccountType, BeforeValidator(clean_account_type)]


class AccountCreate(BaseModel):
    """Data a client sends to create an account."""

    account_name: str
    account_type: CleanAccountType
    is_primary: bool
    is_salary_account: bool


class AccountResponse(BaseModel):
    """Data the API sends back to the client about an account."""

    model_config = ConfigDict(from_attributes=True)
    account_id: int
    account_name: str
    account_type: AccountType
    is_primary: bool
    is_salary_account: bool
    is_active: bool


class AccountDeactivate(BaseModel):
    """Data a client sends to deactivate an account, with a replacement when needed."""

    account_id: int
    replacement_account_id: int | None = None


class AccountActivate(BaseModel):
    """Data a client sends to activate an account that is currently inactive."""

    account_id: int


class AccountSalaryDeactivate(BaseModel):
    """Data a client sends to move the Primary and Salary status to another account.

    The old holder keeps its Active status; only the two flags move.
    """

    account_id: int
    replacement_account_id: int | None = None


class AccountSalaryActivate(BaseModel):
    """Data a client sends to give the Primary and Salary status to an account."""

    account_id: int


class AccountTypeUpdate(BaseModel):
    """Data a client sends to change the type of an existing account."""

    account_id: int
    account_type: CleanAccountType
