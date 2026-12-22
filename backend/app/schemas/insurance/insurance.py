"""
Personal Finance Management System (PFMS)
Insurance schemas

Purpose:
    Defines the request and response shapes (Pydantic schemas) for the
    insurance API: the data accepted to create a policy, the payment date
    accepted to record a premium payment, the data accepted to change a
    policy (premium amount, grace period and auto debit), and the data
    returned for one policy. The remarks are written by PFMS only, so no
    request shape accepts them.

Notes:
    The schemas only check the shape of the data, such as the field names and
    types. The business rules (INS-R1 to INS-R20) are enforced in the service
    layer, including cleaning the name (INS-R2), so every error carries its
    rule id.
"""

# Standard library imports
# date: the Python type of a calendar date column.
from datetime import date

# Standard library imports
# Decimal: the Python type for an exact money amount (Numeric returns it).
from decimal import Decimal

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: settings for a model, used to read ORM objects.
from pydantic import BaseModel, ConfigDict

# Local imports
# Allowed values for the insurance types (rule INS-R3).
from app.enums.insurance.insurance_type import InsuranceType

# Allowed values for premium frequency types (rule INS-R6).
from app.enums.insurance.premium_frequency import PremiumFrequency


class InsuranceCreate(BaseModel):
    """Request body to add an insurance policy."""

    insurance_name: str
    insurance_type: InsuranceType
    policy_number: str
    premium_amount: Decimal
    premium_frequency: PremiumFrequency
    start_date: date
    premium_end_date: date | None = None
    maturity_date: date | None = None
    grace_period_days: int | None = None
    last_payment_date: date
    next_due_date: date | None = None
    is_auto_debit: bool = False


class InsuranceResponse(BaseModel):
    """Insurance policy returned by the API."""

    model_config = ConfigDict(from_attributes=True)
    insurance_id: int
    insurance_name: str
    insurance_type: InsuranceType
    policy_number: str
    premium_amount: Decimal
    premium_frequency: PremiumFrequency
    start_date: date
    premium_end_date: date | None
    maturity_date: date | None
    grace_period_days: int | None
    last_payment_date: date
    next_due_date: date | None
    is_auto_debit: bool
    remarks: str | None
    is_active: bool


class InsurancePayment(BaseModel):
    """Request body to record a premium payment."""

    insurance_id: int
    payment_date: date
    new_next_due_date: date | None = None


class InsuranceUpdate(BaseModel):
    """Request body to change a policy's premium amount, grace period or auto debit."""

    insurance_id: int
    premium_amount: Decimal | None = None
    grace_period_days: int | None = None
    is_auto_debit: bool | None = None


class InsuranceDeactivate(BaseModel):
    """Request body to deactivate an insurance policy."""

    insurance_id: int


class InsuranceActivate(BaseModel):
    """Request body to reactivate an insurance policy."""

    insurance_id: int
