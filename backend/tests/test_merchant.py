"""
Personal Finance Management System (PFMS)
Merchant tests

Purpose:
    Automates the manual merchant test sheet
    (documentation/testcases/Merchant_Test_Cases.xlsx). Each test is named
    after its MER-TC id, so a failing test points straight at the sheet row
    and the rule it covers.

Notes:
    Every test builds the merchants it needs, so tests do not depend on each
    other or on run order. conftest rolls everything back after each test.
    Ids are taken from the API responses, never assumed.

    The expected messages are the exact texts raised by the merchant service.
    If a message changes there, change it here and in the test sheet.

    Not automated here:
        MER-TC-034  Setup row (deactivate merchant 5); the deactivate itself is
                    covered by MER-TC-027 and used inside MER-TC-035, 043 and 057.
        MER-TC-065  Manual clean-up row (reactivate merchant 5). Every test here
                    is rolled back, so there is nothing to clean up.

    MER-TC-066 and MER-TC-067 run as pf_user, which has no DELETE or TRUNCATE
    privilege, so the database answers "permission denied". The trigger
    message that stops even the owner is checked by hand in the test sheet,
    as pf_admin.
"""

# Third-party imports
import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

# Local imports
from app.models.merchant.merchant import Merchant

MERCHANTS = "/merchants/"

# Messages that more than one test checks.
DUPLICATE = "MER-R4: Merchant with this name and location already exists"
NAME_REQUIRED = "MER-R2: Merchant name is required"
NAME_BAD_CHARACTERS = (
    "MER-R2: Merchant name may contain only letters, digits, spaces and - & ' / . ()"
)
NAME_TOO_LONG = "MER-R2: Merchant name must have at most 50 characters"
LOCATION_BAD_CHARACTERS = "MER-R3: Merchant location can only contain letters, digits, spaces and - & ' / . ()"
LOCATION_TOO_LONG = "MER-R3: Merchant location cannot exceed 80 characters"
NOT_FOUND_999 = "MER-R6: Merchant with ID 999 doesn't exist"

# Boundary texts: letters and spaces, exactly 50 and 51 (name), 80 and 81 (location).
NAME_50 = "Abcdefghij Abcdefghij Abcdefghij Abcdefghij Abcdef"
NAME_51 = NAME_50 + "g"
LOCATION_80 = "Abcdefghij " * 7 + "Abc"
LOCATION_81 = LOCATION_80 + "d"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def create(client, name, location=None):
    """Create a merchant through the API and return the response body.

    A location of None leaves the field out of the request."""
    body = {"merchant_name": name}
    if location is not None:
        body["location"] = location
    response = client.post(MERCHANTS, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def try_create(client, name, location=None):
    """Send a create request and return the response, whatever its status."""
    body = {"merchant_name": name}
    if location is not None:
        body["location"] = location
    return client.post(MERCHANTS, json=body)


def db_row(db_session, merchant_id):
    """Read the merchant again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(Merchant, merchant_id)


def db_count(db_session):
    """Number of merchant rows in the database."""
    db_session.expire_all()
    return db_session.query(Merchant).count()


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


def set_status(client, action, merchant_id):
    """Send a deactivate or activate request and return the response."""
    return client.patch(MERCHANTS + action, json={"merchant_id": merchant_id})


def rename(client, merchant_id, new_name):
    """Send a rename request and return the response."""
    return client.patch(
        MERCHANTS + "rename",
        json={"merchant_id": merchant_id, "new_merchant_name": new_name},
    )


def set_location(client, merchant_id, new_location):
    """Send a change-location request (the field is always sent, even as null)."""
    return client.patch(
        MERCHANTS + "location",
        json={"merchant_id": merchant_id, "new_location": new_location},
    )


def change_both(client, merchant_id, new_name, new_location):
    """Send a change-name-and-location request."""
    return client.patch(
        MERCHANTS + "rename-location",
        json={
            "merchant_id": merchant_id,
            "new_merchant_name": new_name,
            "new_location": new_location,
        },
    )


# ---------------------------------------------------------------------------
# Create and cleaning (MER-R1 to MER-R5)
# ---------------------------------------------------------------------------


def test_mer_tc_001_create_merchant_is_active(client, db_session):
    """MER-R5: a new merchant is Active; name and location are cleaned."""
    body = create(client, "  d-mart ", "  bandlaguda   jagir ")

    assert body["merchant_name"] == "D-Mart"
    assert body["location"] == "Bandlaguda Jagir"
    assert body["is_active"] is True
    row = db_row(db_session, body["merchant_id"])
    assert (row.merchant_name, row.location, row.is_active) == (
        "D-Mart",
        "Bandlaguda Jagir",
        True,
    )


def test_mer_tc_002_apostrophe_letter_stays_lower_case(client):
    """MER-R1: the letter after an apostrophe stays lower case."""
    body = create(client, "domino's", "kukatpally")

    assert body["merchant_name"] == "Domino's"
    assert body["location"] == "Kukatpally"


def test_mer_tc_003_abbreviation_stays_in_capitals(client):
    """MER-R1: a known abbreviation stays in capitals."""
    body = create(client, "sbi atm", "suncity")

    assert body["merchant_name"] == "SBI ATM"
    assert body["location"] == "Suncity"


def test_mer_tc_004_apostrophe_word_is_cleaned(client):
    """MER-R1: an apostrophe word is cleaned, not treated as an abbreviation."""
    body = create(client, "nature's basket", "kondapur")

    assert body["merchant_name"] == "Nature's Basket"
    assert body["location"] == "Kondapur"


def test_mer_tc_005_digits_allowed_in_name(client):
    """MER-R2: digits are allowed in the name."""
    body = create(client, "7-eleven", "hitech city")

    assert body["merchant_name"] == "7-Eleven"
    assert body["location"] == "Hitech City"


def test_mer_tc_006_allowed_special_characters(client):
    """MER-R2, MER-R3: - & ' / . ( ) are allowed in name and location."""
    body = create(client, "srinivas & sons (main)", "bandlaguda jagir (main road)")

    assert body["merchant_name"] == "Srinivas & Sons (Main)"
    assert body["location"] == "Bandlaguda Jagir (Main Road)"


def test_mer_tc_007_missing_location_is_null(client, db_session):
    """MER-R3: a missing location is stored as NULL."""
    body = create(client, "amazon")

    assert body["location"] is None
    assert db_row(db_session, body["merchant_id"]).location is None


def test_mer_tc_008_blank_location_is_null(client, db_session):
    """MER-R3: a blank location is stored as NULL, not as an empty string."""
    body = create(client, "flipkart", "   ")

    assert body["location"] is None
    assert db_row(db_session, body["merchant_id"]).location is None


# ---------------------------------------------------------------------------
# Unique name + location (MER-R4)
# ---------------------------------------------------------------------------


def test_mer_tc_009_same_name_different_location_allowed(client, db_session):
    """MER-R4: the same name is allowed with a different location."""
    first = create(client, "d-mart", "bandlaguda jagir")
    second = create(client, "d-mart", "kukatpally")

    assert first["merchant_id"] != second["merchant_id"]
    assert db_count(db_session) == 2


def test_mer_tc_010_same_name_null_and_location_allowed(client, db_session):
    """MER-R4: the same name is allowed with no location and with a location."""
    create(client, "amazon")
    create(client, "amazon", "hyderabad")

    assert db_count(db_session) == 2


def test_mer_tc_011_reject_duplicate_after_cleaning(client, db_session):
    """MER-R4: a duplicate name and location is refused, after cleaning."""
    create(client, "d-mart", "bandlaguda jagir")

    response = try_create(client, "D-MART", "BANDLAGUDA JAGIR")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_count(db_session) == 1


def test_mer_tc_012_reject_duplicate_with_no_location(client, db_session):
    """MER-R4: NULL counts as a value, so two merchants with no location clash."""
    create(client, "amazon")

    response = try_create(client, "AMAZON")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_count(db_session) == 1


def test_mer_tc_013_reject_duplicate_with_blank_location(client, db_session):
    """MER-R4: a blank location becomes NULL, then clashes with no location."""
    create(client, "amazon")

    response = try_create(client, "amazon", "  ")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_count(db_session) == 1


# ---------------------------------------------------------------------------
# Name and location checks on create (MER-R2, MER-R3)
# ---------------------------------------------------------------------------


def test_mer_tc_014_reject_blank_name(client, db_session):
    """MER-R2: an empty name is refused."""
    response = try_create(client, "")

    assert response.status_code == 422
    assert detail(response) == NAME_REQUIRED
    assert db_count(db_session) == 0


def test_mer_tc_015_reject_whitespace_name(client, db_session):
    """MER-R2: a whitespace-only name is refused."""
    response = try_create(client, "   ")

    assert response.status_code == 422
    assert detail(response) == NAME_REQUIRED
    assert db_count(db_session) == 0


def test_mer_tc_016_reject_name_with_bad_character(client, db_session):
    """MER-R2: a character that is not allowed is refused."""
    response = try_create(client, "d@mart")

    assert response.status_code == 422
    assert detail(response) == NAME_BAD_CHARACTERS
    assert db_count(db_session) == 0


def test_mer_tc_017_reject_name_longer_than_50(client, db_session):
    """MER-R2: a name of 51 characters is refused."""
    response = try_create(client, NAME_51)

    assert response.status_code == 422
    assert detail(response) == NAME_TOO_LONG
    assert db_count(db_session) == 0


def test_mer_tc_018_accept_name_of_exactly_50(client):
    """MER-R2: a name of exactly 50 characters is accepted."""
    body = create(client, NAME_50)

    assert body["merchant_name"] == NAME_50
    assert body["location"] is None


def test_mer_tc_019_reject_location_with_bad_character(client, db_session):
    """MER-R3: a location with a character that is not allowed is refused."""
    response = try_create(client, "reliance fresh", "main@road")

    assert response.status_code == 422
    assert detail(response) == LOCATION_BAD_CHARACTERS
    assert db_count(db_session) == 0


def test_mer_tc_020_reject_location_longer_than_80(client, db_session):
    """MER-R3: a location of 81 characters is refused."""
    response = try_create(client, "reliance fresh", LOCATION_81)

    assert response.status_code == 422
    assert detail(response) == LOCATION_TOO_LONG
    assert db_count(db_session) == 0


def test_mer_tc_021_accept_location_of_exactly_80(client):
    """MER-R3: a location of exactly 80 characters is accepted."""
    body = create(client, "reliance fresh", LOCATION_80)

    assert body["merchant_name"] == "Reliance Fresh"
    assert body["location"] == LOCATION_80


def test_mer_tc_022_reject_create_with_no_fields(client, db_session):
    """General: a create with no fields is refused by the request schema."""
    response = client.post(MERCHANTS, json={})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "merchant_name"]
    assert db_count(db_session) == 0


# ---------------------------------------------------------------------------
# Read (general, MER-R6)
# ---------------------------------------------------------------------------


def test_mer_tc_023_get_all_sorted_by_id(client, db_session):
    """General: the list comes back sorted by id and matches the table."""
    created = [
        create(client, "d-mart", "bandlaguda jagir")["merchant_id"],
        create(client, "amazon")["merchant_id"],
        create(client, "flipkart")["merchant_id"],
    ]

    response = client.get(MERCHANTS)

    assert response.status_code == 200
    ids = [merchant["merchant_id"] for merchant in response.json()]
    assert ids == sorted(ids)
    assert set(created) <= set(ids)
    assert len(ids) == db_count(db_session)


def test_mer_tc_024_get_one_by_id(client):
    """General: one merchant is returned by id."""
    merchant_id = create(client, "d-mart", "bandlaguda jagir")["merchant_id"]

    response = client.get(MERCHANTS + str(merchant_id))

    assert response.status_code == 200
    assert response.json() == {
        "merchant_id": merchant_id,
        "merchant_name": "D-Mart",
        "location": "Bandlaguda Jagir",
        "is_active": True,
    }


def test_mer_tc_025_get_missing_merchant(client):
    """MER-R6: a missing merchant is not found."""
    response = client.get(MERCHANTS + "999")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_mer_tc_026_get_with_non_number_id(client):
    """General: an id that is not a number is refused by the request schema."""
    response = client.get(MERCHANTS + "abc")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "merchant_id"]


# ---------------------------------------------------------------------------
# Deactivate and activate (MER-R6)
# ---------------------------------------------------------------------------


def test_mer_tc_027_deactivate_active_merchant(client, db_session):
    """MER-R6: an active merchant can be deactivated."""
    merchant_id = create(client, "sbi atm", "suncity")["merchant_id"]

    response = set_status(client, "deactivate", merchant_id)

    assert response.status_code == 200
    assert response.json()["merchant_name"] == "SBI ATM"
    assert response.json()["is_active"] is False
    assert db_row(db_session, merchant_id).is_active is False


def test_mer_tc_028_reject_deactivating_inactive_merchant(client):
    """MER-R6: deactivating an inactive merchant is a conflict."""
    merchant_id = create(client, "sbi atm", "suncity")["merchant_id"]
    set_status(client, "deactivate", merchant_id)

    response = set_status(client, "deactivate", merchant_id)

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R6: Merchant with id '{merchant_id}' is already deactivated"
    )


def test_mer_tc_029_activate_inactive_merchant(client, db_session):
    """MER-R6: an inactive merchant can be reactivated."""
    merchant_id = create(client, "sbi atm", "suncity")["merchant_id"]
    set_status(client, "deactivate", merchant_id)

    response = set_status(client, "activate", merchant_id)

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert db_row(db_session, merchant_id).is_active is True


def test_mer_tc_030_reject_activating_active_merchant(client):
    """MER-R6: activating an active merchant is a conflict."""
    merchant_id = create(client, "d-mart", "bandlaguda jagir")["merchant_id"]

    response = set_status(client, "activate", merchant_id)

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R6: Merchant with ID '{merchant_id}' is already active"
    )


def test_mer_tc_031_deactivate_missing_merchant(client):
    """MER-R6: deactivating a missing merchant is not found."""
    response = set_status(client, "deactivate", 999)

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_mer_tc_032_activate_missing_merchant(client):
    """MER-R6: activating a missing merchant is not found."""
    response = set_status(client, "activate", 999)

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Rename (MER-R7)
# ---------------------------------------------------------------------------


def test_mer_tc_033_rename_active_merchant(client, db_session):
    """MER-R7: the new name is cleaned; the location and status stay."""
    merchant_id = create(client, "nature's basket", "kondapur")["merchant_id"]

    response = rename(client, merchant_id, "  nature's   fresh ")

    assert response.status_code == 200
    assert response.json()["merchant_name"] == "Nature's Fresh"
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location, row.is_active) == (
        "Nature's Fresh",
        "Kondapur",
        True,
    )


def test_mer_tc_035_rename_inactive_merchant(client, db_session):
    """MER-R7: an inactive merchant can be renamed and stays inactive."""
    merchant_id = create(client, "7-eleven", "hitech city")["merchant_id"]
    set_status(client, "deactivate", merchant_id)

    response = rename(client, merchant_id, "seven eleven")

    assert response.status_code == 200
    assert response.json()["merchant_name"] == "Seven Eleven"
    assert response.json()["location"] == "Hitech City"
    assert db_row(db_session, merchant_id).is_active is False


def test_mer_tc_036_reject_rename_to_same_name(client):
    """MER-R7: renaming to the same name (after cleaning) is a conflict."""
    merchant_id = create(client, "nature's fresh", "kondapur")["merchant_id"]

    response = rename(client, merchant_id, "  NATURE'S fresh ")

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R7: Merchant with ID '{merchant_id}' already has the name 'Nature's Fresh'"
    )


def test_mer_tc_037_reject_rename_that_makes_a_duplicate(client, db_session):
    """MER-R4: a rename that makes name + location equal to another is refused."""
    create(client, "domino's", "kukatpally")
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = rename(client, merchant_id, "domino's")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_row(db_session, merchant_id).merchant_name == "D-Mart"


def test_mer_tc_038_rename_to_name_used_with_other_location(client, db_session):
    """MER-R4: a name used only with other locations is allowed."""
    create(client, "amazon")
    create(client, "amazon", "hyderabad")
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = rename(client, merchant_id, "amazon")

    assert response.status_code == 200
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location) == ("Amazon", "Kukatpally")


def test_mer_tc_039_reject_rename_to_bad_name(client, db_session):
    """MER-R2: a rename to a name with a bad character is refused."""
    merchant_id = create(client, "nature's fresh", "kondapur")["merchant_id"]

    response = rename(client, merchant_id, "d@mart")

    assert response.status_code == 422
    assert detail(response) == NAME_BAD_CHARACTERS
    assert db_row(db_session, merchant_id).merchant_name == "Nature's Fresh"


def test_mer_tc_040_reject_rename_to_blank_name(client, db_session):
    """MER-R2: a rename to a blank name is refused."""
    merchant_id = create(client, "nature's fresh", "kondapur")["merchant_id"]

    response = rename(client, merchant_id, "   ")

    assert response.status_code == 422
    assert detail(response) == NAME_REQUIRED
    assert db_row(db_session, merchant_id).merchant_name == "Nature's Fresh"


def test_mer_tc_041_rename_missing_merchant(client):
    """MER-R7: renaming a missing merchant is not found."""
    response = rename(client, 999, "Anything")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Change location (MER-R8)
# ---------------------------------------------------------------------------


def test_mer_tc_042_change_location_of_active_merchant(client, db_session):
    """MER-R8: the new location is cleaned; the name and status stay."""
    merchant_id = create(client, "d-mart", "bandlaguda jagir")["merchant_id"]

    response = set_location(client, merchant_id, "  kukatpally  ")

    assert response.status_code == 200
    assert response.json()["location"] == "Kukatpally"
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location, row.is_active) == (
        "D-Mart",
        "Kukatpally",
        True,
    )


def test_mer_tc_043_change_location_of_inactive_merchant(client, db_session):
    """MER-R8: an inactive merchant can change its location and stays inactive."""
    merchant_id = create(client, "7-eleven", "hitech city")["merchant_id"]
    set_status(client, "deactivate", merchant_id)

    response = set_location(client, merchant_id, "madhapur")

    assert response.status_code == 200
    assert response.json()["location"] == "Madhapur"
    assert db_row(db_session, merchant_id).is_active is False


def test_mer_tc_044_clear_location_with_null(client, db_session):
    """MER-R8: an explicit null clears the location."""
    merchant_id = create(client, "srinivas & sons (main)", "bandlaguda")["merchant_id"]

    response = set_location(client, merchant_id, None)

    assert response.status_code == 200
    assert response.json()["location"] is None
    assert db_row(db_session, merchant_id).location is None


def test_mer_tc_045_blank_location_also_clears(client, db_session):
    """MER-R8: a blank location is cleaned to NULL."""
    merchant_id = create(client, "sbi atm", "suncity")["merchant_id"]

    response = set_location(client, merchant_id, "   ")

    assert response.status_code == 200
    assert response.json()["location"] is None
    assert db_row(db_session, merchant_id).location is None


def test_mer_tc_046_reject_same_location(client):
    """MER-R8: setting the location it already has (after cleaning) is a conflict."""
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = set_location(client, merchant_id, "KUKATPALLY")

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R8: Merchant with ID '{merchant_id}' already has this location"
    )


def test_mer_tc_047_reject_null_to_null(client):
    """MER-R8: clearing a location that is already NULL is a conflict."""
    merchant_id = create(client, "amazon")["merchant_id"]

    response = set_location(client, merchant_id, None)

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R8: Merchant with ID '{merchant_id}' already has this location"
    )


def test_mer_tc_048_reject_location_change_that_makes_a_duplicate(client, db_session):
    """MER-R4: a location change that makes name + location equal to another."""
    create(client, "amazon", "kukatpally")
    merchant_id = create(client, "amazon", "hyderabad")["merchant_id"]

    response = set_location(client, merchant_id, "kukatpally")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_row(db_session, merchant_id).location == "Hyderabad"


def test_mer_tc_049_reject_clearing_that_makes_a_duplicate(client, db_session):
    """MER-R4: clearing a location can make the pair equal to a no-location one."""
    create(client, "amazon")
    merchant_id = create(client, "amazon", "hyderabad")["merchant_id"]

    response = set_location(client, merchant_id, None)

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_row(db_session, merchant_id).location == "Hyderabad"


def test_mer_tc_050_reject_bad_location_character(client, db_session):
    """MER-R3: a location with a bad character is refused."""
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = set_location(client, merchant_id, "main@road")

    assert response.status_code == 422
    assert detail(response) == LOCATION_BAD_CHARACTERS
    assert db_row(db_session, merchant_id).location == "Kukatpally"


def test_mer_tc_051_reject_location_longer_than_80(client, db_session):
    """MER-R3: a location of 81 characters is refused."""
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = set_location(client, merchant_id, LOCATION_81)

    assert response.status_code == 422
    assert detail(response) == LOCATION_TOO_LONG
    assert db_row(db_session, merchant_id).location == "Kukatpally"


def test_mer_tc_052_change_location_of_missing_merchant(client):
    """MER-R8: changing the location of a missing merchant is not found."""
    response = set_location(client, 999, "Anything")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_mer_tc_053_reject_request_without_new_location(client):
    """MER-R8: new_location has no default, so clearing must be explicit."""
    merchant_id = create(client, "d-mart", "kukatpally")["merchant_id"]

    response = client.patch(MERCHANTS + "location", json={"merchant_id": merchant_id})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "new_location"]


# ---------------------------------------------------------------------------
# Change name and location together (MER-R10)
# ---------------------------------------------------------------------------


def test_mer_tc_054_change_both(client, db_session):
    """MER-R10: both values change and are cleaned."""
    merchant_id = create(client, "domino's", "kukatpally")["merchant_id"]

    response = change_both(client, merchant_id, "dominos pizza", "  suncity ")

    assert response.status_code == 200
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location) == ("Dominos Pizza", "Suncity")


def test_mer_tc_055_accept_when_only_name_changes(client, db_session):
    """MER-R10: accepted when only the name changes."""
    merchant_id = create(client, "nature's fresh", "kondapur")["merchant_id"]

    response = change_both(client, merchant_id, "nature's basket", "kondapur")

    assert response.status_code == 200
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location) == ("Nature's Basket", "Kondapur")


def test_mer_tc_056_accept_when_only_location_changes(client, db_session):
    """MER-R10: accepted when only the location changes."""
    merchant_id = create(client, "nature's basket", "kondapur")["merchant_id"]

    response = change_both(client, merchant_id, "nature's basket", "miyapur")

    assert response.status_code == 200
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location) == ("Nature's Basket", "Miyapur")


def test_mer_tc_057_change_both_on_inactive_clearing_location(client, db_session):
    """MER-R10: an inactive merchant can change both, clearing the location."""
    merchant_id = create(client, "seven eleven", "madhapur")["merchant_id"]
    set_status(client, "deactivate", merchant_id)

    response = change_both(client, merchant_id, "7-eleven", None)

    assert response.status_code == 200
    row = db_row(db_session, merchant_id)
    assert (row.merchant_name, row.location, row.is_active) == (
        "7-Eleven",
        None,
        False,
    )


def test_mer_tc_058_reject_when_neither_changes(client):
    """MER-R10: if neither value changes (after cleaning), it is a conflict."""
    merchant_id = create(client, "nature's basket", "miyapur")["merchant_id"]

    response = change_both(client, merchant_id, "  NATURE'S basket ", "MIYAPUR")

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R10: Merchant with ID '{merchant_id}' already has this name and location"
    )


def test_mer_tc_059_reject_null_to_null_with_same_name(client):
    """MER-R10: the same name with NULL to NULL is a conflict."""
    merchant_id = create(client, "amazon")["merchant_id"]

    response = change_both(client, merchant_id, "amazon", None)

    assert response.status_code == 409
    assert (
        detail(response)
        == f"MER-R10: Merchant with ID '{merchant_id}' already has this name and location"
    )


def test_mer_tc_060_reject_change_that_makes_a_duplicate(client, db_session):
    """MER-R4: a change that makes name + location equal to another is refused."""
    create(client, "amazon", "hyderabad")
    merchant_id = create(client, "flipkart")["merchant_id"]

    response = change_both(client, merchant_id, "amazon", "hyderabad")

    assert response.status_code == 409
    assert detail(response) == DUPLICATE
    assert db_row(db_session, merchant_id).merchant_name == "Flipkart"


def test_mer_tc_061_reject_invalid_name(client):
    """MER-R2: an invalid name is refused."""
    merchant_id = create(client, "nature's basket", "miyapur")["merchant_id"]

    response = change_both(client, merchant_id, "d@mart", "miyapur")

    assert response.status_code == 422
    assert detail(response) == NAME_BAD_CHARACTERS


def test_mer_tc_062_reject_invalid_location(client):
    """MER-R3: an invalid location is refused."""
    merchant_id = create(client, "nature's basket", "miyapur")["merchant_id"]

    response = change_both(client, merchant_id, "nature's basket", "main@road")

    assert response.status_code == 422
    assert detail(response) == LOCATION_BAD_CHARACTERS


def test_mer_tc_063_change_both_of_missing_merchant(client):
    """MER-R10: changing a missing merchant is not found."""
    response = change_both(client, 999, "Anything", None)

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_mer_tc_064_reject_request_without_new_location(client):
    """MER-R10: new_location has no default, so clearing must be explicit."""
    merchant_id = create(client, "nature's basket", "miyapur")["merchant_id"]

    response = client.patch(
        MERCHANTS + "rename-location",
        json={"merchant_id": merchant_id, "new_merchant_name": "nature's basket"},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "new_location"]


# ---------------------------------------------------------------------------
# Delete and truncate are blocked (MER-R9, COM-R2)
# ---------------------------------------------------------------------------


def test_mer_tc_066_delete_is_refused(client, db_session):
    """MER-R9: pf_user has no DELETE privilege, so a delete is refused."""
    merchant_id = create(client, "nature's basket", "miyapur")["merchant_id"]

    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(
            text("DELETE FROM finance.merchant WHERE merchant_id = :id"),
            {"id": merchant_id},
        )

    assert db_count(db_session) == 1


def test_mer_tc_067_truncate_is_refused(client, db_session):
    """MER-R9: pf_user has no TRUNCATE privilege, so a truncate is refused."""
    create(client, "nature's basket", "miyapur")

    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(text("TRUNCATE finance.merchant"))

    assert db_count(db_session) == 1
