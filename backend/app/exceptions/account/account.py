"""
Personal Finance Management System (PFMS)
Account exceptions

Purpose:
    Defines the exceptions the account service raises when a rule
    (ACC-R1 to ACC-R14) is broken. There is one exception per error type,
    not per rule; each message starts with the rule id it broke, for
    example "ACC-R6: ...".

Error types:
    AccountNotFoundException   -> 404: the id does not exist.
    AccountConflictException   -> 409: the request clashes with current data.
    AccountValidationException -> 422: the input is wrong on its own.

Notes:
    The service raises them; the router turns them into HTTP answers.
"""


class AccountException(Exception):
    """Base class for every account rule error."""


class AccountConflictException(AccountException):
    """Raised when a request clashes with the current data, such as a duplicate name."""


class AccountNotFoundException(AccountException):
    """Raised when no account exists with the given id."""


class AccountValidationException(AccountException):
    """Raised when a request breaks an input rule, such as an invalid account name."""
