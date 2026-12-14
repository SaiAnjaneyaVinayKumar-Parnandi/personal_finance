"""
Personal Finance Management System (PFMS)
Sub-category schemas

Purpose:
    Defines the request and response shapes (Pydantic schemas) for the
    sub-category API: the data accepted to create, activate, deactivate,
    rename and move a sub-category, and the data returned for one.

Notes:
    The schemas only check the shape of the data, such as the field names and
    types. The business rules (SUB-R1 to SUB-R9) are enforced in the service
    layer, including cleaning the name with the shared helper (COM-R1) and
    checking the category (SUB-R3), so every error carries its rule id.
"""

# Third-party imports
# BaseModel: base class for the request and response shapes; it checks every
# field's type. ConfigDict: settings for a model, used to read ORM objects.
from pydantic import BaseModel, ConfigDict


class SubCategoryCreate(BaseModel):
    """Data a client sends to create a sub-category (rules SUB-R3 and SUB-R9)."""

    sub_category_name: str
    category_id: int


class SubCategoryResponse(BaseModel):
    """Data returned for a sub-category, read straight from the ORM object."""

    model_config = ConfigDict(from_attributes=True)
    sub_category_id: int
    sub_category_name: str
    category_id: int
    is_active: bool


class SubCategoryDeactivate(BaseModel):
    """Data a client sends to deactivate a sub-category (rule SUB-R5)."""

    sub_category_id: int


class SubCategoryActivate(BaseModel):
    """Data a client sends to activate a sub-category (rule SUB-R5)."""

    sub_category_id: int


class SubCategoryRename(BaseModel):
    """Data a client sends to rename a sub-category (rule SUB-R6)."""

    sub_category_id: int
    new_sub_category_name: str


class SubCategoryMove(BaseModel):
    """Data a client sends to move a sub-category to a different category (rule SUB-R7)."""

    sub_category_id: int
    new_category_id: int
