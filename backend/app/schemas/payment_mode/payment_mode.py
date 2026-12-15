"""
PFMS
Payment mode schemas

Purpose:
    Request and response shapes for the payment mode API. Pydantic checks
    every field's type before the router calls the service.

Notes:
    - PaymentModeResponse: a payment mode returned by the API, built from the
      database model.
    - PaymentModeActivate / PaymentModeDeactivate: the id sent in the body of
      PATCH /activate and PATCH /deactivate (PM-R4).
    - No create or rename schema exists: payment modes are fixed (PM-R3).
"""

# Third-party imports
# BaseModel is the base class for the request and response shapes; it checks
# every field's type. ConfigDict holds the model settings.
from pydantic import BaseModel, ConfigDict

# Local imports
# Allowed values for the payment mode name (rule PM-R1).
from app.enums.payment_mode.payment_mode_type import PaymentModeType


class PaymentModeResponse(BaseModel):
    """Payment mode returned by the API."""

    # from_attributes lets this schema be built from the database model object.
    model_config = ConfigDict(from_attributes=True)
    payment_mode_id: int
    payment_mode_name: PaymentModeType
    is_active: bool


class PaymentModeDeactivate(BaseModel):
    """Request body to deactivate a payment mode."""

    payment_mode_id: int


class PaymentModeActivate(BaseModel):
    """Request body to reactivate a payment mode."""

    payment_mode_id: int
