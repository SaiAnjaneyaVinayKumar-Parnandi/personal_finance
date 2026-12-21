"""
Personal Finance Management System (PFMS)
Premium frequency enum

Purpose:
    Defines PremiumFrequency, the fixed list of premium frequencies used by
    the insurance table.

Notes:
    The five values match rule INS-R6. One-Time is a premium paid once, for
    example a bike policy that is renewed when it ends. The frequency also
    sets how far the next due date moves after a payment (rule INS-R16). It
    cannot be changed after a policy is created, so this list is the only
    place the allowed values are defined.
"""

# Standard library imports
# Base class for fixed lists of text values.
from enum import StrEnum


class PremiumFrequency(StrEnum):
    """Allowed premium frequency names."""

    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    HALF_YEARLY = "Half-Yearly"
    YEARLY = "Yearly"
    ONE_TIME = "One-Time"
