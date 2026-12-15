"""
PFMS
Payment mode exceptions

Purpose:
    Business errors raised by the payment mode service. The router maps
    them to HTTP responses.

Notes:
    - PaymentModeNotFoundException: the payment mode id does not exist
      (PM-R5, 404).
    - PaymentModeConflictException: the payment mode is already in the
      requested state, for example deactivating an inactive mode (PM-R4, 409).
    - There is no validation exception: the user never sends a payment mode
      name, and the allowed names are fixed by the enum type (PM-R1).
"""


class PaymentModeException(Exception):
    """Base class for every payment-mode rule error."""


class PaymentModeNotFoundException(PaymentModeException):
    """Raised when the payment mode id does not exist."""


class PaymentModeConflictException(PaymentModeException):
    """Raised when the payment mode is already in the requested state."""
