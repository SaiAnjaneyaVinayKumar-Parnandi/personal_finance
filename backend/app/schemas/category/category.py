"""
Personal Finance Management System (PFMS)
Category schemas

Purpose:
    Defines the request and response shapes (Pydantic schemas) for the
    category API: the data accepted to create, activate, deactivate and rename
    a category, and the data returned for a category.

Notes:
    The schemas only check the shape of the data, such as the field names and
    types. The business rules (CAT-R1 to CAT-R7) are enforced in the service
    layer, including cleaning the name with the shared helper (COM-R1) and
    validating it (CAT-R2), so every error carries its rule id.
"""

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: settings for a model, used to read ORM objects.
from pydantic import BaseModel, ConfigDict


class CategoryCreate(BaseModel):
    """Data a client sends to create a category."""

    category_name: str


class CategoryResponse(BaseModel):
    """Data returned for a category."""

    model_config = ConfigDict(from_attributes=True)
    category_id: int
    category_name: str
    is_active: bool


class CategoryDeactivate(BaseModel):
    """Data a client sends to deactivate a category."""

    category_id: int


class CategoryActivate(BaseModel):
    """Data a client sends to activate a category."""

    category_id: int


class CategoryRename(BaseModel):
    """Data a client sends to rename a category (rule CAT-R7)."""

    category_id: int
    new_category_name: str
