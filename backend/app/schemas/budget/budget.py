"""
Personal Finance Management System (PFMS)
Budget schemas

Purpose:
    Defines the request and response shapes (Pydantic schemas) for the
    budget API: the data accepted to create a budget line (budget month,
    budget year, category, planned amount and optional remarks), and the data
    returned for one. A budget line is insert-only, so there is no update
    shape, and version 1 has no sub-category field.

Notes:
    The schemas only check the shape of the data, such as the field names and
    types. The business rules (BUD-R1 to BUD-R11) are enforced in the service
    layer, including cleaning the remarks (BUD-R9), so every error carries its
    rule id.
"""

# Standard library imports
# Decimal: the Python type for an exact money amount (Numeric returns it).
from decimal import Decimal

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: settings for a model, used to read ORM objects.
from pydantic import BaseModel, ConfigDict


class BudgetCreate(BaseModel):
    """Request body to add a budget line for the next budget month."""

    budget_month: int
    budget_year: int
    category_id: int
    planned_amount: Decimal
    remarks: str | None = None


class BudgetResponse(BaseModel):
    """Budget line returned by the API."""

    model_config = ConfigDict(from_attributes=True)
    budget_id: int
    budget_month: int
    budget_year: int
    category_id: int
    sub_category_id: int | None
    planned_amount: Decimal
    remarks: str | None
