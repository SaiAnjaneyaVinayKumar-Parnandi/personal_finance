"""
Personal Finance Management System (PFMS)
Account type

Purpose:
    Defines the allowed values for an account's type (rule ACC-R7). The model,
    the schemas and the service all use this one list.
"""

# Standard library imports
# Base class for fixed lists of text values.
from enum import StrEnum


class AccountType(StrEnum):
    """Allowed values for an account's type (rule ACC-R7)."""

    SAVINGS = "Savings"
    PHYSICAL_CASH = "Physical Cash"
