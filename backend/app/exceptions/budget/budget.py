"""
Personal Finance Management System (PFMS)
Budget exceptions

Purpose:
    Defines the exceptions raised by the budget service, one class per
    error type rather than one per rule. The router turns each one into the
    matching HTTP status: validation 422, conflict 409 and not found 404.

Notes:
    All budget exceptions share one base class, so the router can catch
    them together. Every message starts with its rule id (rule COM-R3), for
    example "BUD-R10: Budget can only be created for the next month,
    1/2027".
"""


class BudgetException(Exception):
    """Base class for every budget rule error."""


class BudgetNotFoundException(BudgetException):
    """Raised when the category of the budget line does not exist."""


class BudgetConflictException(BudgetException):
    """Raised when the budget line already exists or its category is inactive."""


class BudgetValidationException(BudgetException):
    """Raised when the month, year, amount or remarks break the budget rules."""
