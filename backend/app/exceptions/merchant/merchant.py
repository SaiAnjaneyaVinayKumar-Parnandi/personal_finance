"""
Personal Finance Management System (PFMS)
Merchant exceptions

Purpose:
    Defines the exceptions raised by the merchant service, one class per
    error type rather than one per rule. The router turns each one into the
    matching HTTP status: validation 422, conflict 409 and not found 404.

Notes:
    All merchant exceptions share one base class, so the router can catch
    them together. Every message starts with its rule id (rule COM-R3), for
    example "MER-R4: Merchant 'D-Mart' with location 'Bandlaguda Jagir'
    already exists".
"""


class MerchantException(Exception):
    """Base class for every merchant rule error."""


class MerchantNotFoundException(MerchantException):
    """Raised when no merchant exists with the given id."""


class MerchantConflictException(MerchantException):
    """Raised when a request clashes with the current state, such as a
    duplicate name and location (rule MER-R4), a repeated status change, or a
    change that leaves the name and location as they already are."""


class MerchantValidationException(MerchantException):
    """Raised when the name or location breaks the merchant rules."""
