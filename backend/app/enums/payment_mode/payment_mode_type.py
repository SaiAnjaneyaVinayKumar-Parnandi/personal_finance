"""
Purpose:
    Defines PaymentModeType, the fixed list of payment mode names used by the
    payment_mode table.

Notes:
    The seven names match rule PM-R1. Payment modes cannot be created or
    renamed through the application (rule PM-R3), so this list is the only
    place the allowed names are defined.
"""

# Standard library imports
# Base class for fixed lists of text values.
from enum import StrEnum


class PaymentModeType(StrEnum):
    """Allowed payment mode names."""

    UPI = "UPI"
    DEBIT_CARD = "Debit Card"
    CREDIT_CARD = "Credit Card"
    BANK_TRANSACTION = "Bank Transaction"
    BANK_TRANSFER = "Bank Transfer"
    CASH = "Cash"
    CHEQUE = "Cheque"
