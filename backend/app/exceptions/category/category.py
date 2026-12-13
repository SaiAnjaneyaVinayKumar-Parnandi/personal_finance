"""
Personal Finance Management System (PFMS)
Category exceptions

Purpose:
    Defines the exceptions raised by the category service, one class per error
    type rather than one per rule. The router turns each one into the matching
    HTTP status: validation 422, conflict 409 and not found 404.

Notes:
    All category exceptions share one base class, so the router can catch them
    together. Every message starts with its rule id (rule COM-R3), for example
    "CAT-R3: Category with name 'Groceries' already exists", so the type gives
    the HTTP status and the message names the broken rule.
"""


class CategoryException(Exception):
    """Base class for every category rule error."""


class CategoryNotFoundException(CategoryException):
    """Raised when no category exists with the given id."""


class CategoryConflictException(CategoryException):
    """Raised when a request clashes with the current state, such as a duplicate
    name or activating a category that is already active."""


class CategoryValidationException(CategoryException):
    """Raised when a request breaks an input rule, such as an invalid category name."""
