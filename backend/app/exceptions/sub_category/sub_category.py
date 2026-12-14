"""
Personal Finance Management System (PFMS)
Sub-category exceptions

Purpose:
    Defines the exceptions raised by the sub-category service, one class per
    error type rather than one per rule. The router turns each one into the
    matching HTTP status: validation 422, conflict 409 and not found 404.

Notes:
    All sub-category exceptions share one base class, so the router can catch
    them together. Every message starts with its rule id (rule COM-R3), for
    example "SUB-R4: Sub-category 'Fuel' already exists in this category".
    A missing category (rule SUB-R3) is also raised as a sub-category
    exception, so the sub-category router can turn it into a 404.
"""


class SubCategoryException(Exception):
    """Base class for every sub-category rule error."""


class SubCategoryNotFoundException(SubCategoryException):
    """Raised when no sub-category exists with the given id, or when the
    category it should belong to does not exist (rule SUB-R3)."""


class SubCategoryConflictException(SubCategoryException):
    """Raised when a request clashes with the current state, such as a duplicate
    name in the category, an inactive category, or a repeated status change."""


class SubCategoryValidationException(SubCategoryException):
    """Raised when a request breaks an input rule, such as an invalid
    sub-category name (rule SUB-R2)."""
