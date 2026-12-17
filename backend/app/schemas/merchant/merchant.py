"""
Personal Finance Management System (PFMS)
Merchant schemas

Purpose:
    Defines the request and response shapes (Pydantic schemas) for the
    merchant API: the data accepted to create, activate, deactivate, rename
    and change the location of a merchant (or change both together), and the
    data returned for one.

Notes:
    The schemas only check the shape of the data, such as the field names and
    types. The business rules (MER-R1 to MER-R10) are enforced in the service
    layer, including cleaning the name and location (MER-R1), so every error
    carries its rule id.
"""

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: settings for a model, used to read ORM objects.
from pydantic import BaseModel, ConfigDict


class MerchantCreate(BaseModel):
    """Request body to add a merchant."""

    merchant_name: str
    location: str | None = None


class MerchantResponse(BaseModel):
    """Merchant returned by the API."""

    model_config = ConfigDict(from_attributes=True)
    merchant_id: int
    merchant_name: str
    location: str | None
    is_active: bool


class MerchantDeactivate(BaseModel):
    """Request body to deactivate a merchant."""

    merchant_id: int


class MerchantActivate(BaseModel):
    """Request body to reactivate a merchant."""

    merchant_id: int


class MerchantRename(BaseModel):
    """Request body to rename a merchant; the location is not changed."""

    merchant_id: int
    new_merchant_name: str


class MerchantLocationUpdate(BaseModel):
    """Request body to change or clear a merchant's location; the name is not changed."""

    merchant_id: int
    new_location: str | None


class MerchantRenameLocation(BaseModel):
    """Request body to change the name and the location together; the location may be cleared."""

    merchant_id: int
    new_merchant_name: str
    new_location: str | None
