"""
Personal Finance Management System (PFMS)
Sub-category tests

Purpose:
    Automates the manual sub-category test sheet
    (documentation/testcases/Sub_Category_Test_Cases.xlsx). Each test is named
    after its SUB-TC id, so a failing test points straight at the sheet row
    and the rule it covers.

Notes:
    Every test builds the categories and sub-categories it needs, so tests do
    not depend on each other or on run order. conftest rolls everything back
    after each test. Ids are taken from the API responses, never assumed.

    The expected messages are the exact texts raised by the sub-category
    service. If a message changes there, change it here and in the test sheet.

    Not automated here:
        SUB-TC-013  Setup row for SUB-TC-014 (create under an active category);
                    the create itself is covered by SUB-TC-001.
        SUB-TC-039  Manual clean-up row (reactivate category 37). Every test
                    here is rolled back, so there is nothing to clean up.
        SUB-TC-040 and SUB-TC-041 (DELETE and TRUNCATE blocked) are added after
        the sub-category protection migration.
"""

# Third-party imports
import pytest

# Local imports
from app.models.sub_category.sub_category import SubCategory

CATEGORIES = "/categories/"
SUB_CATEGORIES = "/sub-categories/"

# Messages that more than one test checks.
NOT_FOUND_999 = "Sub-category with ID 999 doesn't exist"
CATEGORY_NOT_FOUND_999 = "SUB-R3: Category with ID 999 doesn't exist"
EMPTY_NAME = "SUB-R2: Sub-category name cannot be empty"
BAD_CHARACTERS = (
    "SUB-R2: Sub-category name can only contain letters, spaces, hyphen, and slash"
)
TOO_LONG = "SUB-R2: Sub-category name cannot exceed 50 characters"

# Boundary names: letters and spaces, exactly 50 and 51 characters.
NAME_50 = "Abcdefghij Abcdefghij Abcdefghij Abcdefghij Abcdef"
NAME_51 = NAME_50 + "m"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def create_category(client, name):
    """Create a category through the API and return its id."""
    response = client.post(CATEGORIES, json={"category_name": name})
    assert response.status_code == 201, response.text
    return response.json()["category_id"]


def deactivate_category(client, category_id):
    """Deactivate a category through the API."""
    response = client.patch(
        CATEGORIES + "deactivate", json={"category_id": category_id}
    )
    assert response.status_code == 200, response.text


def create(client, name, category_id):
    """Create a sub-category through the API and return the response body."""
    response = client.post(
        SUB_CATEGORIES, json={"sub_category_name": name, "category_id": category_id}
    )
    assert response.status_code == 201, response.text
    return response.json()


def db_row(db_session, sub_category_id):
    """Read the sub-category again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(SubCategory, sub_category_id)


def db_count(db_session):
    """Number of sub-category rows in the database."""
    db_session.expire_all()
    return db_session.query(SubCategory).count()


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


def set_status(client, action, sub_category_id):
    """Send a deactivate or activate request and return the response."""
    return client.patch(
        SUB_CATEGORIES + action, json={"sub_category_id": sub_category_id}
    )


def rename(client, sub_category_id, new_name):
    """Send a rename request and return the response."""
    return client.patch(
        SUB_CATEGORIES + "rename",
        json={"sub_category_id": sub_category_id, "new_sub_category_name": new_name},
    )


def move(client, sub_category_id, new_category_id):
    """Send a move request and return the response."""
    return client.patch(
        SUB_CATEGORIES + "move",
        json={"sub_category_id": sub_category_id, "new_category_id": new_category_id},
    )


@pytest.fixture
def categories(client):
    """The parent categories the sheet uses. Returns name -> id."""
    return {
        "Groceries": create_category(client, "Groceries"),
        "Food": create_category(client, "Food"),
        "Home Loan EMI": create_category(client, "Home Loan EMI"),
        "Utilities": create_category(client, "Utilities"),
        "Bank Charges": create_category(client, "Bank Charges"),
        "Miscellaneous": create_category(client, "Miscellaneous"),
    }


# ---------------------------------------------------------------------------
# Create and cleaning (SUB-R1, SUB-R2, SUB-R3, SUB-R4, SUB-R9)
# ---------------------------------------------------------------------------


def test_sub_tc_001_create_sub_category_is_active(client, db_session, categories):
    """SUB-R9: a new sub-category is Active; the name is cleaned (COM-R1)."""
    category_id = categories["Groceries"]

    body = create(client, "  vegetables ", category_id)

    assert body["sub_category_name"] == "Vegetables"
    assert body["category_id"] == category_id
    assert body["is_active"] is True
    row = db_row(db_session, body["sub_category_id"])
    assert row.sub_category_name == "Vegetables"
    assert row.category_id == category_id
    assert row.is_active is True


@pytest.mark.parametrize(
    ("case_id", "raw", "parent", "stored"),
    [
        ("SUB-TC-002", "home loan emi", "Home Loan EMI", "Home Loan EMI"),
        ("SUB-TC-003", "e-bill/online", "Utilities", "E-Bill/Online"),
    ],
)
def test_sub_tc_002_003_name_is_cleaned(
    client, db_session, categories, case_id, raw, parent, stored
):
    """SUB-R1: abbreviations in capitals, capitals after - and /."""
    body = create(client, raw, categories[parent])

    assert body["sub_category_name"] == stored, case_id
    row = db_row(db_session, body["sub_category_id"])
    assert row.sub_category_name == stored, case_id


def test_sub_tc_004_same_name_allowed_in_different_category(
    client, db_session, categories
):
    """SUB-R4: the same name is allowed under a different category."""
    first = create(client, "vegetables", categories["Groceries"])
    second = create(client, "vegetables", categories["Food"])

    assert first["sub_category_id"] != second["sub_category_id"]
    assert second["sub_category_name"] == "Vegetables"
    assert second["category_id"] == categories["Food"]
    assert db_count(db_session) == 2


def test_sub_tc_005_reject_duplicate_in_same_category(client, db_session, categories):
    """SUB-R4: a duplicate is found after cleaning, within the same category."""
    create(client, "vegetables", categories["Groceries"])
    create(client, "vegetables", categories["Food"])

    response = client.post(
        SUB_CATEGORIES,
        json={
            "sub_category_name": "  VEGETABLES ",
            "category_id": categories["Groceries"],
        },
    )

    assert response.status_code == 409
    assert detail(response) == (
        "SUB-R4: Sub-category with name 'Vegetables' already exists in this category"
    )
    assert db_count(db_session) == 2


@pytest.mark.parametrize(
    ("case_id", "name", "message"),
    [
        ("SUB-TC-006", "", EMPTY_NAME),
        ("SUB-TC-007", "   ", EMPTY_NAME),
        ("SUB-TC-008", "Veg1", BAD_CHARACTERS),
        ("SUB-TC-009", "Veg & Fruits", BAD_CHARACTERS),
        ("SUB-TC-010", NAME_51, TOO_LONG),
    ],
)
def test_sub_tc_006_to_010_reject_bad_names(
    client, db_session, categories, case_id, name, message
):
    """SUB-R2: blank, wrong characters and too long are rejected."""
    response = client.post(
        SUB_CATEGORIES,
        json={"sub_category_name": name, "category_id": categories["Groceries"]},
    )

    assert response.status_code == 422, case_id
    assert detail(response) == message, case_id
    assert db_count(db_session) == 0, case_id


def test_sub_tc_011_name_of_exactly_50_characters_is_accepted(client, categories):
    """SUB-R2 boundary: 50 characters is the limit, so it is allowed."""
    assert len(NAME_50) == 50

    body = create(client, NAME_50, categories["Groceries"])

    assert len(body["sub_category_name"]) == 50


def test_sub_tc_012_reject_missing_category(client, db_session):
    """SUB-R3: the category must exist."""
    response = client.post(
        SUB_CATEGORIES, json={"sub_category_name": "Anything", "category_id": 999}
    )

    assert response.status_code == 404
    assert detail(response) == CATEGORY_NOT_FOUND_999
    assert db_count(db_session) == 0


def test_sub_tc_014_reject_create_under_inactive_category(
    client, db_session, categories
):
    """SUB-R3: a sub-category cannot be created under an inactive category."""
    category_id = categories["Miscellaneous"]
    deactivate_category(client, category_id)

    response = client.post(
        SUB_CATEGORIES,
        json={"sub_category_name": "Another", "category_id": category_id},
    )

    assert response.status_code == 409
    assert detail(response) == f"SUB-R3: Category with ID {category_id} is inactive"
    assert db_count(db_session) == 0


def test_sub_tc_038_reject_create_without_fields(client, db_session):
    """A body with no fields is rejected by Pydantic (detail is a list)."""
    response = client.post(SUB_CATEGORIES, json={})

    assert response.status_code == 422
    errors = detail(response)
    assert {error["type"] for error in errors} == {"missing"}
    assert {tuple(error["loc"]) for error in errors} == {
        ("body", "sub_category_name"),
        ("body", "category_id"),
    }
    assert db_count(db_session) == 0


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def test_sub_tc_015_list_sub_categories_in_id_order(client, categories):
    """All sub-categories are listed in id order, whatever their status."""
    first = create(client, "vegetables", categories["Groceries"])
    second = create(client, "home loan emi", categories["Home Loan EMI"])
    third = create(client, "temporary", categories["Miscellaneous"])
    deactivate_category(client, categories["Miscellaneous"])

    response = client.get(SUB_CATEGORIES)

    assert response.status_code == 200
    rows = response.json()
    expected_ids = [
        first["sub_category_id"],
        second["sub_category_id"],
        third["sub_category_id"],
    ]
    assert [row["sub_category_id"] for row in rows] == expected_ids
    # SUB-R5: deactivating the category did not change the sub-category.
    assert rows[2]["is_active"] is True


def test_sub_tc_016_get_one_sub_category(client, categories):
    """One sub-category is returned by id."""
    created = create(client, "vegetables", categories["Groceries"])

    response = client.get(SUB_CATEGORIES + str(created["sub_category_id"]))

    assert response.status_code == 200
    assert response.json()["sub_category_name"] == "Vegetables"
    assert response.json()["category_id"] == categories["Groceries"]
    assert response.json()["is_active"] is True


def test_sub_tc_017_get_missing_sub_category(client):
    """A missing id returns 404 with the generic message."""
    response = client.get(SUB_CATEGORIES + "999")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_sub_tc_018_reject_non_integer_id(client):
    """FastAPI rejects a non-integer id before the router runs."""
    response = client.get(SUB_CATEGORIES + "abc")

    assert response.status_code == 422
    assert detail(response)[0]["type"] == "int_parsing"


# ---------------------------------------------------------------------------
# Deactivate and activate (SUB-R5, SUB-R3)
# ---------------------------------------------------------------------------


def test_sub_tc_019_deactivate_active_sub_category(client, db_session, categories):
    """SUB-R5: an active sub-category can be deactivated."""
    created = create(client, "e-bill/online", categories["Utilities"])
    sub_category_id = created["sub_category_id"]

    response = set_status(client, "deactivate", sub_category_id)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert db_row(db_session, sub_category_id).is_active is False


def test_sub_tc_020_reject_deactivating_inactive_sub_category(client, categories):
    """SUB-R5: an inactive sub-category cannot be deactivated again."""
    created = create(client, "e-bill/online", categories["Utilities"])
    sub_category_id = created["sub_category_id"]
    set_status(client, "deactivate", sub_category_id)

    response = set_status(client, "deactivate", sub_category_id)

    assert response.status_code == 409
    assert detail(response) == (
        f"SUB-R5: Sub-category with id '{sub_category_id}' is already deactivated"
    )


def test_sub_tc_021_activate_inactive_sub_category(client, db_session, categories):
    """SUB-R5: an inactive sub-category can be activated again."""
    created = create(client, "e-bill/online", categories["Utilities"])
    sub_category_id = created["sub_category_id"]
    set_status(client, "deactivate", sub_category_id)

    response = set_status(client, "activate", sub_category_id)

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert db_row(db_session, sub_category_id).is_active is True


def test_sub_tc_022_reject_activating_active_sub_category(client, categories):
    """SUB-R5: an active sub-category cannot be activated again."""
    created = create(client, "vegetables", categories["Groceries"])
    sub_category_id = created["sub_category_id"]

    response = set_status(client, "activate", sub_category_id)

    assert response.status_code == 409
    assert detail(response) == (
        f"SUB-R5: Sub-category with id '{sub_category_id}' is already active"
    )


def test_sub_tc_023_deactivate_when_category_is_inactive(
    client, db_session, categories
):
    """SUB-R5: status is independent, so an inactive category does not block it."""
    category_id = categories["Miscellaneous"]
    created = create(client, "temporary", category_id)
    sub_category_id = created["sub_category_id"]
    deactivate_category(client, category_id)
    assert db_row(db_session, sub_category_id).is_active is True

    response = set_status(client, "deactivate", sub_category_id)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert db_row(db_session, sub_category_id).is_active is False


def test_sub_tc_024_reject_activating_under_inactive_category(
    client, db_session, categories
):
    """SUB-R3: a sub-category cannot be activated under an inactive category."""
    category_id = categories["Miscellaneous"]
    created = create(client, "temporary", category_id)
    sub_category_id = created["sub_category_id"]
    set_status(client, "deactivate", sub_category_id)
    deactivate_category(client, category_id)

    response = set_status(client, "activate", sub_category_id)

    assert response.status_code == 409
    assert detail(response) == f"SUB-R3: Category with ID {category_id} is inactive"
    assert db_row(db_session, sub_category_id).is_active is False


@pytest.mark.parametrize("action", ["deactivate", "activate"])
def test_sub_tc_025_status_change_on_missing_sub_category(client, action):
    """Deactivating or activating a missing sub-category returns 404."""
    response = set_status(client, action, 999)

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Rename (SUB-R6, with SUB-R1, SUB-R2 and SUB-R4)
# ---------------------------------------------------------------------------


def test_sub_tc_026_rename_active_sub_category(client, db_session, categories):
    """SUB-R6: an active sub-category is renamed; the new name is cleaned."""
    created = create(client, "vegetables", categories["Groceries"])
    sub_category_id = created["sub_category_id"]

    response = rename(client, sub_category_id, "fresh vegetables")

    assert response.status_code == 200
    assert response.json()["sub_category_name"] == "Fresh Vegetables"
    row = db_row(db_session, sub_category_id)
    assert row.sub_category_name == "Fresh Vegetables"
    assert row.is_active is True


def test_sub_tc_027_rename_inactive_sub_category(client, db_session, categories):
    """SUB-R6: an inactive sub-category can be renamed and stays inactive."""
    category_id = categories["Miscellaneous"]
    created = create(client, "temporary", category_id)
    sub_category_id = created["sub_category_id"]
    set_status(client, "deactivate", sub_category_id)
    deactivate_category(client, category_id)

    response = rename(client, sub_category_id, "temp item")

    assert response.status_code == 200
    assert response.json()["sub_category_name"] == "Temp Item"
    assert response.json()["is_active"] is False
    assert db_row(db_session, sub_category_id).is_active is False


def test_sub_tc_028_reject_rename_to_same_name(client, db_session, categories):
    """SUB-R6: the same name after cleaning is a conflict."""
    created = create(client, "fresh vegetables", categories["Groceries"])
    sub_category_id = created["sub_category_id"]

    response = rename(client, sub_category_id, "  FRESH vegetables ")

    assert response.status_code == 409
    assert detail(response) == (
        f"SUB-R6: Sub-category with ID {sub_category_id} "
        "already has the name 'Fresh Vegetables'"
    )
    assert db_row(db_session, sub_category_id).sub_category_name == "Fresh Vegetables"


def test_sub_tc_029_reject_rename_to_name_in_same_category(
    client, db_session, categories
):
    """SUB-R4: the new name may not belong to another sub-category in the category."""
    category_id = categories["Groceries"]
    created = create(client, "vegetables", category_id)
    create(client, NAME_50, category_id)
    sub_category_id = created["sub_category_id"]

    response = rename(client, sub_category_id, NAME_50)

    assert response.status_code == 409
    assert detail(response) == (
        f"SUB-R4: Sub-category with name '{NAME_50}' already exists in this category"
    )
    assert db_row(db_session, sub_category_id).sub_category_name == "Vegetables"


def test_sub_tc_030_rename_to_name_used_in_another_category(
    client, db_session, categories
):
    """SUB-R4: a name used only in another category is allowed."""
    create(client, "fresh vegetables", categories["Groceries"])
    created = create(client, "vegetables", categories["Food"])
    sub_category_id = created["sub_category_id"]

    response = rename(client, sub_category_id, "fresh vegetables")

    assert response.status_code == 200
    assert response.json()["sub_category_name"] == "Fresh Vegetables"
    assert response.json()["category_id"] == categories["Food"]
    assert db_row(db_session, sub_category_id).sub_category_name == "Fresh Vegetables"


@pytest.mark.parametrize(
    ("new_name", "message"),
    [("Veg1", BAD_CHARACTERS), ("   ", EMPTY_NAME), (NAME_51, TOO_LONG)],
)
def test_sub_tc_031_reject_rename_to_invalid_name(
    client, db_session, categories, new_name, message
):
    """SUB-R6 + SUB-R2: the new name follows the same checks as create."""
    created = create(client, "vegetables", categories["Groceries"])
    sub_category_id = created["sub_category_id"]

    response = rename(client, sub_category_id, new_name)

    assert response.status_code == 422
    assert detail(response) == message
    assert db_row(db_session, sub_category_id).sub_category_name == "Vegetables"


def test_sub_tc_032_reject_rename_of_missing_sub_category(client):
    """SUB-R6: renaming a sub-category that does not exist returns 404."""
    response = rename(client, 999, "Anything")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Move (SUB-R7, with SUB-R3 and SUB-R4)
# ---------------------------------------------------------------------------


def test_sub_tc_033_reject_move_when_target_has_the_name(
    client, db_session, categories
):
    """SUB-R4: the name must be unique in the target category."""
    create(client, "vegetables", categories["Groceries"])
    created = create(client, "vegetables", categories["Food"])
    sub_category_id = created["sub_category_id"]

    response = move(client, sub_category_id, categories["Groceries"])

    assert response.status_code == 409
    assert detail(response) == (
        "SUB-R4: Sub-category with name 'Vegetables' "
        "already exists in the target category"
    )
    assert db_row(db_session, sub_category_id).category_id == categories["Food"]


def test_sub_tc_034_reject_move_to_same_category(client, db_session, categories):
    """SUB-R7: the target category must differ from the current one."""
    category_id = categories["Home Loan EMI"]
    created = create(client, "home loan emi", category_id)
    sub_category_id = created["sub_category_id"]

    response = move(client, sub_category_id, category_id)

    assert response.status_code == 409
    assert detail(response) == (
        f"SUB-R7: Sub-category with ID {sub_category_id} "
        f"is already in category {category_id}"
    )
    assert db_row(db_session, sub_category_id).category_id == category_id


def test_sub_tc_035_reject_move_to_missing_category(client, db_session, categories):
    """SUB-R3: the target category must exist."""
    created = create(client, "home loan emi", categories["Home Loan EMI"])
    sub_category_id = created["sub_category_id"]

    response = move(client, sub_category_id, 999)

    assert response.status_code == 404
    assert detail(response) == CATEGORY_NOT_FOUND_999
    assert (
        db_row(db_session, sub_category_id).category_id == categories["Home Loan EMI"]
    )


def test_sub_tc_036_reject_move_to_inactive_category(client, db_session, categories):
    """SUB-R3: the target category must be active."""
    target_id = categories["Miscellaneous"]
    created = create(client, "home loan emi", categories["Home Loan EMI"])
    sub_category_id = created["sub_category_id"]
    deactivate_category(client, target_id)

    response = move(client, sub_category_id, target_id)

    assert response.status_code == 409
    assert detail(response) == f"SUB-R3: Category with ID {target_id} is inactive"
    assert (
        db_row(db_session, sub_category_id).category_id == categories["Home Loan EMI"]
    )


def test_sub_tc_037_move_to_another_active_category(client, db_session, categories):
    """SUB-R7: a sub-category moves to another existing, active category."""
    created = create(client, "e-bill/online", categories["Utilities"])
    sub_category_id = created["sub_category_id"]

    response = move(client, sub_category_id, categories["Bank Charges"])

    assert response.status_code == 200
    assert response.json()["category_id"] == categories["Bank Charges"]
    row = db_row(db_session, sub_category_id)
    assert row.category_id == categories["Bank Charges"]
    assert row.sub_category_name == "E-Bill/Online"
