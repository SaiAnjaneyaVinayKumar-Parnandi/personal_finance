"""
Personal Finance Management System (PFMS)
Category tests

Purpose:
    Automates the manual category test sheet
    (documentation/testcases/Category_Test_Cases.xlsx). Each test is named
    after its CAT-TC id, so a failing test points straight at the sheet row
    and the rule it covers.

Notes:
    Every test builds the categories it needs, so tests do not depend on each
    other or on run order. conftest rolls everything back after each test.
    Ids are taken from the API responses, never assumed.

    The expected messages are the exact texts raised by the category service.
    If a message changes there, change it here and in the test sheet.

    CAT-TC-029 and CAT-TC-030 (DELETE and TRUNCATE blocked) are added after
    the category protection migration.
"""

# Third-party imports
import pytest

# Local imports
from app.models.category.category import Category

CATEGORIES = "/categories/"

# Messages that more than one test checks.
NOT_FOUND_999 = "Category with ID 999 doesn't exist"
EMPTY_NAME = "CAT-R2: Category name cannot be empty"
BAD_CHARACTERS = (
    "CAT-R2: Category name can only contain letters, spaces, hyphen, and slash"
)
TOO_LONG = "CAT-R2: Category name cannot exceed 50 characters"

# Boundary names: letters and spaces, exactly 50 and 51 characters.
NAME_50 = "Abcdefghij Abcdefghij Abcdefghij Abcdefghij Abcdek"
NAME_51 = NAME_50 + "m"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def create(client, name):
    """Create a category through the API and return the response body."""
    response = client.post(CATEGORIES, json={"category_name": name})
    assert response.status_code == 201, response.text
    return response.json()


def db_row(db_session, category_id):
    """Read the category again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(Category, category_id)


def db_count(db_session):
    """Number of category rows in the database."""
    db_session.expire_all()
    return db_session.query(Category).count()


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


@pytest.fixture
def categories(client):
    """The sheet's standard state after the create cases. Returns name -> id."""
    return {
        "Credit Card": create(client, "  credit   card ")["category_id"],
        "Home Loan EMI": create(client, "home loan emi")["category_id"],
        "E-Commerce": create(client, "E-COMMERCE")["category_id"],
        "Food/Groceries": create(client, "food/groceries")["category_id"],
    }


# ---------------------------------------------------------------------------
# Create and cleaning (CAT-R1, CAT-R2, CAT-R3, CAT-R6)
# ---------------------------------------------------------------------------


def test_cat_tc_001_create_category_is_active(client, db_session):
    """CAT-R6: a new category is Active; the name is cleaned (COM-R1)."""
    body = create(client, "  credit   card ")

    assert body["category_name"] == "Credit Card"
    assert body["is_active"] is True
    row = db_row(db_session, body["category_id"])
    assert row.category_name == "Credit Card"
    assert row.is_active is True


@pytest.mark.parametrize(
    ("case_id", "raw", "stored"),
    [
        ("CAT-TC-002", "home loan emi", "Home Loan EMI"),
        ("CAT-TC-003", "E-COMMERCE", "E-Commerce"),
        ("CAT-TC-004", "food/groceries", "Food/Groceries"),
    ],
)
def test_cat_tc_002_to_004_name_is_cleaned(client, db_session, case_id, raw, stored):
    """CAT-R1: InitCap, capitals after - and /, abbreviations in capitals."""
    body = create(client, raw)

    assert body["category_name"] == stored, case_id
    assert db_row(db_session, body["category_id"]).category_name == stored, case_id


@pytest.mark.parametrize(
    ("case_id", "name", "message"),
    [
        ("CAT-TC-005", "", EMPTY_NAME),
        ("CAT-TC-006", "   ", EMPTY_NAME),
        ("CAT-TC-007", "Food1", BAD_CHARACTERS),
        ("CAT-TC-008", "Food & Drinks", BAD_CHARACTERS),
        ("CAT-TC-009", NAME_51, TOO_LONG),
    ],
)
def test_cat_tc_005_to_009_reject_bad_names(client, db_session, case_id, name, message):
    """CAT-R2: blank, wrong characters and too long are rejected."""
    response = client.post(CATEGORIES, json={"category_name": name})

    assert response.status_code == 422, case_id
    assert detail(response) == message, case_id
    assert db_count(db_session) == 0, case_id


def test_cat_tc_010_name_of_exactly_50_characters_is_accepted(client):
    """CAT-R2 boundary: 50 characters is the limit, so it is allowed."""
    assert len(NAME_50) == 50
    body = create(client, NAME_50)
    assert len(body["category_name"]) == 50


@pytest.mark.parametrize(
    ("case_id", "duplicate", "existing"),
    [
        ("CAT-TC-011", "CREDIT CARD", "Credit Card"),
        ("CAT-TC-012", "  HOME loan Emi  ", "Home Loan EMI"),
    ],
)
def test_cat_tc_011_012_reject_duplicate_after_cleaning(
    client, db_session, categories, case_id, duplicate, existing
):
    """CAT-R3: duplicates are found after cleaning (case, spaces, abbreviations)."""
    response = client.post(CATEGORIES, json={"category_name": duplicate})

    assert response.status_code == 409, case_id
    assert (
        detail(response) == f"CAT-R3: Category with name '{existing}' already exists"
    ), case_id
    assert db_count(db_session) == 4, case_id


def test_cat_tc_028_reject_create_without_name(client, db_session):
    """A body with no name is rejected by Pydantic (detail is a list)."""
    response = client.post(CATEGORIES, json={})

    assert response.status_code == 422
    errors = detail(response)
    assert errors[0]["type"] == "missing"
    assert errors[0]["loc"] == ["body", "category_name"]
    assert db_count(db_session) == 0


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def test_cat_tc_013_list_categories_in_id_order(client, categories):
    """All categories are listed in id order."""
    response = client.get(CATEGORIES)

    assert response.status_code == 200
    ids = [row["category_id"] for row in response.json()]
    assert ids == sorted(categories.values())


def test_cat_tc_014_get_one_category(client, categories):
    """One category is returned by id."""
    response = client.get(CATEGORIES + str(categories["Credit Card"]))

    assert response.status_code == 200
    assert response.json()["category_name"] == "Credit Card"
    assert response.json()["is_active"] is True


def test_cat_tc_015_get_missing_category(client):
    """A missing id returns 404 with the generic message."""
    response = client.get(CATEGORIES + "999")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_cat_tc_016_reject_non_integer_id(client):
    """FastAPI rejects a non-integer id before the router runs."""
    response = client.get(CATEGORIES + "abc")

    assert response.status_code == 422
    assert detail(response)[0]["type"] == "int_parsing"


# ---------------------------------------------------------------------------
# Deactivate and activate (CAT-R4)
# ---------------------------------------------------------------------------


def test_cat_tc_017_deactivate_active_category(client, db_session, categories):
    """CAT-R4: an active category can be deactivated."""
    category_id = categories["E-Commerce"]

    response = client.patch(
        CATEGORIES + "deactivate", json={"category_id": category_id}
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert db_row(db_session, category_id).is_active is False


def test_cat_tc_018_reject_deactivating_inactive_category(client, categories):
    """CAT-R4: an inactive category cannot be deactivated again."""
    category_id = categories["E-Commerce"]
    client.patch(CATEGORIES + "deactivate", json={"category_id": category_id})

    response = client.patch(
        CATEGORIES + "deactivate", json={"category_id": category_id}
    )

    assert response.status_code == 409
    assert (
        detail(response)
        == f"CAT-R4: Category with id '{category_id}' is already deactivated"
    )


def test_cat_tc_019_activate_inactive_category(client, db_session, categories):
    """CAT-R4: an inactive category can be activated again."""
    category_id = categories["E-Commerce"]
    client.patch(CATEGORIES + "deactivate", json={"category_id": category_id})

    response = client.patch(CATEGORIES + "activate", json={"category_id": category_id})

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert db_row(db_session, category_id).is_active is True


def test_cat_tc_020_reject_activating_active_category(client, categories):
    """CAT-R4: an active category cannot be activated again."""
    category_id = categories["Credit Card"]

    response = client.patch(CATEGORIES + "activate", json={"category_id": category_id})

    assert response.status_code == 409
    assert (
        detail(response)
        == f"CAT-R4: Category with id '{category_id}' is already active"
    )


@pytest.mark.parametrize("action", ["deactivate", "activate"])
def test_cat_tc_021_status_change_on_missing_category(client, action):
    """Deactivating or activating a missing category returns 404."""
    response = client.patch(CATEGORIES + action, json={"category_id": 999})

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Rename (CAT-R7, with CAT-R1 to CAT-R3)
# ---------------------------------------------------------------------------


def rename(client, category_id, new_name):
    """Send a rename request and return the response."""
    return client.patch(
        CATEGORIES + "rename",
        json={"category_id": category_id, "new_category_name": new_name},
    )


def test_cat_tc_022_rename_active_category(client, db_session, categories):
    """CAT-R7: an active category is renamed; the new name is cleaned."""
    category_id = categories["Credit Card"]

    response = rename(client, category_id, "credit cards")

    assert response.status_code == 200
    assert response.json()["category_name"] == "Credit Cards"
    row = db_row(db_session, category_id)
    assert row.category_name == "Credit Cards"
    assert row.is_active is True


def test_cat_tc_023_rename_inactive_category(client, db_session, categories):
    """CAT-R7: an inactive category can be renamed and stays inactive."""
    category_id = categories["E-Commerce"]
    client.patch(CATEGORIES + "deactivate", json={"category_id": category_id})

    response = rename(client, category_id, "online shopping")

    assert response.status_code == 200
    assert response.json()["category_name"] == "Online Shopping"
    assert response.json()["is_active"] is False
    assert db_row(db_session, category_id).is_active is False


def test_cat_tc_024_reject_rename_to_same_name(client, db_session, categories):
    """CAT-R7: the same name after cleaning is a conflict, checked before CAT-R3."""
    category_id = categories["Credit Card"]

    response = rename(client, category_id, "  CREDIT card ")

    assert response.status_code == 409
    assert detail(response) == (
        f"CAT-R7: Category with id '{category_id}' already has the name 'Credit Card'"
    )
    assert db_row(db_session, category_id).category_name == "Credit Card"


def test_cat_tc_025_reject_rename_to_another_categorys_name(
    client, db_session, categories
):
    """CAT-R7 + CAT-R3: the new name may not belong to another category."""
    category_id = categories["Credit Card"]

    response = rename(client, category_id, "home loan emi")

    assert response.status_code == 409
    assert (
        detail(response) == "CAT-R3: Category with name 'Home Loan EMI' already exists"
    )
    assert db_row(db_session, category_id).category_name == "Credit Card"


@pytest.mark.parametrize(
    ("new_name", "message"),
    [("Card1", BAD_CHARACTERS), ("   ", EMPTY_NAME), (NAME_51, TOO_LONG)],
)
def test_cat_tc_026_reject_rename_to_invalid_name(
    client, db_session, categories, new_name, message
):
    """CAT-R7 + CAT-R2: the new name follows the same checks as create."""
    category_id = categories["Credit Card"]

    response = rename(client, category_id, new_name)

    assert response.status_code == 422
    assert detail(response) == message
    assert db_row(db_session, category_id).category_name == "Credit Card"


def test_cat_tc_027_reject_rename_of_missing_category(client):
    """CAT-R7: renaming a category that does not exist returns 404."""
    response = rename(client, 999, "Anything")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999
