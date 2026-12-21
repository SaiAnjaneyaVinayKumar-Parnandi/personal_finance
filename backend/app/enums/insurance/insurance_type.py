"""
Personal Finance Management System (PFMS)
Insurance type enum

Purpose:
    Defines InsuranceType, the fixed list of insurance types used by the
    insurance table.

Notes:
    The six values match rule INS-R3. Term is pure term cover (also when the
    premium is returned at maturity); Life is every other life policy. The
    type cannot be changed after a policy is created, so this list is the
    only place the allowed values are defined.
"""

# Standard library imports
# Base class for fixed lists of text values.
from enum import StrEnum


class InsuranceType(StrEnum):
    """Allowed insurance type names."""

    LIFE = "Life"
    TERM = "Term"
    HOME = "Home"
    VEHICLE = "Vehicle"
    HEALTH = "Health"
    OTHER = "Other"
