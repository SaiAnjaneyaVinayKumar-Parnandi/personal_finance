"""
Personal Finance Management System (PFMS)
Insurance exceptions

Purpose:
    Defines the exceptions raised by the insurance service, one class per
    error type rather than one per rule. The router turns each one into the
    matching HTTP status: validation 422, conflict 409 and not found 404.

Notes:
    All insurance exceptions share one base class, so the router can catch
    them together. Every message starts with its rule id (rule COM-R3), for
    example "INS-R4: Policy number 'XYZ123' already exists".
"""


class InsuranceException(Exception):
    """Base class for every insurance rule error."""


class InsuranceNotFoundException(InsuranceException):
    """Raised when the insurance policy does not exist."""


class InsuranceConflictException(InsuranceException):
    """Raised when the policy number already exists, nothing would change, or the
    policy is in the wrong state (already active or inactive, inactive, or fully
    paid) for the action."""


class InsuranceValidationException(InsuranceException):
    """Raised when the name, amount, dates, grace period or payment date break
    the insurance rules."""
