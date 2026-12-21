"""
Personal Finance Management System (PFMS)
Budget tests

Purpose:
    Automates the manual budget test sheet
    (documentation/testcases/Budget_Test_Cases.xlsx). Each test is named after
    its BUD-TC id, so a failing test points straight at the sheet row and the
    rule it covers.

Notes:
    Every test builds the categories and budget lines it needs, so tests do
    not depend on each other or on run order. conftest rolls everything back
    after each test. Ids are taken from the API responses, never assumed.

    Today's date is fixed by an autouse fixture (18 December 2026), so the
    next budget month is always 1/2027 and the tests pass in any month. The
    two extra tests at the end of the create section (not in the sheet) use
    another date to cover the normal month step and the December rollover.

    The expected messages are the exact texts raised by the budget service.
    If a message changes there, change it here and in the test sheet.

    BUD-TC-043 to BUD-TC-045 run as pf_user, which has no UPDATE, DELETE or
    TRUNCATE privilege on the budget table, so the database answers
    "permission denied". The trigger messages that stop even the owner are
    checked by hand in the test sheet, as pf_admin.
"""

# Standard library imports
from datetime import date
from decimal import Decimal

# Third-party imports
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

# Local imports
from app.models.budget.budget import Budget

CATEGORIES = "/categories/"
BUDGETS = "/budgets/"

# The next budget month while today is fixed at 18 December 2026.
NEXT_MONTH = 1
NEXT_YEAR = 2027

# Messages that more than one test checks.
NEXT_MONTH_ONLY = "BUD-R10: Budget can only be created for the next month, 1/2027"
AMOUNT_ABOVE_0 = "BUD-R5: Planned amount must be above 0"
AMOUNT_TWO_DECIMALS = "BUD-R5: Planned amount can have at most 2 decimal places"
AMOUNT_TOO_LARGE = "BUD-R5: Planned amount can be at most 9999999999.99"
REMARKS_TOO_LONG = "BUD-R9: Remarks can have at most 200 characters"
MONTH_RANGE = "BUD-R11: Budget month must be from 1 to 12"
CATEGORY_NOT_FOUND_999 = "BUD-R6: Category with ID 999 doesn't exist"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def set_today(monkeypatch, today):
    """Make the budget service see the given date as today."""

    class FakeDate(date):
        @classmethod
        def today(cls):
            return today

    monkeypatch.setattr("app.services.budget.budget.date", FakeDate)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    """Fix today at 18 December 2026 for every test in this file."""
    set_today(monkeypatch, date(2026, 12, 18))


def make_category(client, name="Groceries"):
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


def try_create(
    client, category_id, amount=1000, month=NEXT_MONTH, year=NEXT_YEAR, **extra
):
    """Send a create request and return the response, whatever its status."""
    body = {
        "budget_month": month,
        "budget_year": year,
        "category_id": category_id,
        "planned_amount": amount,
    }
    body.update(extra)
    return client.post(BUDGETS, json=body)


def create(client, category_id, **kwargs):
    """Create a budget line through the API and return the response body."""
    response = try_create(client, category_id, **kwargs)
    assert response.status_code == 201, response.text
    return response.json()


def view(client, month, year):
    """Send a view-by-month request and return the response."""
    return client.get(BUDGETS, params={"budget_month": month, "budget_year": year})


def db_row(db_session, budget_id):
    """Read the budget line again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(Budget, budget_id)


def db_count(db_session):
    """Number of budget rows in the database."""
    db_session.expire_all()
    return db_session.query(Budget).count()


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


def insert_error(db_session, **values):
    """Insert a budget row straight into the database, expect the database to
    refuse it, and return the error text. The insert runs inside a savepoint,
    so the test session stays usable afterwards."""
    with pytest.raises(IntegrityError) as caught, db_session.begin_nested():
        db_session.add(Budget(**values))
        db_session.flush()
    return str(caught.value)


# ---------------------------------------------------------------------------
# Create: accepted (BUD-R1, BUD-R5, BUD-R9)
# ---------------------------------------------------------------------------


def test_bud_tc_001_create_budget_line(client, db_session):
    """BUD-R1: a line is added for the next month; remarks are cleaned."""
    category_id = make_category(client)

    body = create(
        client, category_id, amount=5000, remarks="  groceries   for  the month "
    )

    assert body["budget_month"] == 1
    assert body["budget_year"] == 2027
    assert body["category_id"] == category_id
    assert body["sub_category_id"] is None
    assert body["planned_amount"] == "5000.00"
    assert body["remarks"] == "groceries for the month"
    row = db_row(db_session, body["budget_id"])
    assert (row.budget_month, row.budget_year, row.category_id) == (
        1,
        2027,
        category_id,
    )
    assert row.sub_category_id is None
    assert row.planned_amount == Decimal("5000.00")
    assert row.remarks == "groceries for the month"


def test_bud_tc_002_remarks_are_optional(client, db_session):
    """BUD-R9: remarks left out are saved as NULL; 2 decimals are kept."""
    category_id = make_category(client)

    body = create(client, category_id, amount=1200.75)

    assert body["planned_amount"] == "1200.75"
    assert body["remarks"] is None
    assert db_row(db_session, body["budget_id"]).remarks is None


def test_bud_tc_003_sub_category_in_body_is_ignored(client, db_session):
    """BUD-R1: a sub_category_id in the body is ignored; version 1 is category level."""
    category_id = make_category(client)

    body = create(client, category_id, amount=800, sub_category_id=5)

    assert body["sub_category_id"] is None
    assert db_row(db_session, body["budget_id"]).sub_category_id is None


def test_bud_tc_004_one_decimal_is_saved_with_two(client, db_session):
    """BUD-R5: one decimal place is allowed and saved as two."""
    category_id = make_category(client)

    body = create(client, category_id, amount=250.5)

    assert body["planned_amount"] == "250.50"
    assert db_row(db_session, body["budget_id"]).planned_amount == Decimal("250.50")


def test_bud_tc_005_largest_amount_is_accepted(client, db_session):
    """BUD-R5: 9999999999.99, the most NUMERIC(12,2) holds, is accepted."""
    category_id = make_category(client)

    body = create(client, category_id, amount=9999999999.99)

    assert body["planned_amount"] == "9999999999.99"
    row = db_row(db_session, body["budget_id"])
    assert row.planned_amount == Decimal("9999999999.99")


def test_bud_tc_006_remarks_of_200_characters(client, db_session):
    """BUD-R9: remarks of exactly 200 characters are allowed."""
    category_id = make_category(client)

    body = create(client, category_id, remarks="a" * 200)

    assert len(body["remarks"]) == 200
    assert len(db_row(db_session, body["budget_id"]).remarks) == 200


def test_bud_tc_007_blank_remarks_become_null(client, db_session):
    """BUD-R9: a blank remark is saved as NULL, not as empty text."""
    category_id = make_category(client)

    body = create(client, category_id, remarks="     ")

    assert body["remarks"] is None
    assert db_row(db_session, body["budget_id"]).remarks is None


def test_bud_tc_008_remarks_keep_special_characters(client, db_session):
    """BUD-R9: any characters are allowed in remarks and capitals are kept."""
    category_id = make_category(client)
    text = "Dr. Rao's clinic & lab (50% off!) @ Kukatpally #2"

    body = create(client, category_id, remarks=text)

    assert body["remarks"] == text
    assert db_row(db_session, body["budget_id"]).remarks == text


# ---------------------------------------------------------------------------
# Create: refused (BUD-R10, BUD-R5, BUD-R9, BUD-R1, BUD-R6, BUD-R4)
# ---------------------------------------------------------------------------


def test_bud_tc_009_refuse_current_month(client, db_session):
    """BUD-R10: the current month (12/2026) is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=12, year=2026)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_010_refuse_past_month(client, db_session):
    """BUD-R10: a past month (11/2026) is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=11, year=2026)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_011_refuse_month_two_ahead(client, db_session):
    """BUD-R10: a month two ahead (2/2027) is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=2, year=2027)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_012_refuse_right_month_wrong_year(client, db_session):
    """BUD-R10: month 1 in 2028 is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=1, year=2028)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_013_refuse_month_13(client, db_session):
    """BUD-R10: month 13 is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=13, year=2027)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_014_refuse_month_0(client, db_session):
    """BUD-R10: month 0 is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, month=0, year=2027)

    assert response.status_code == 422
    assert detail(response) == NEXT_MONTH_ONLY
    assert db_count(db_session) == 0


def test_bud_tc_015_refuse_amount_zero(client, db_session):
    """BUD-R5: an amount of 0 is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, amount=0)

    assert response.status_code == 422
    assert detail(response) == AMOUNT_ABOVE_0
    assert db_count(db_session) == 0


def test_bud_tc_016_refuse_negative_amount(client, db_session):
    """BUD-R5: a negative amount is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, amount=-100)

    assert response.status_code == 422
    assert detail(response) == AMOUNT_ABOVE_0
    assert db_count(db_session) == 0


def test_bud_tc_017_refuse_three_decimal_places(client, db_session):
    """BUD-R5: an amount with 3 decimal places is refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, amount=100.555)

    assert response.status_code == 422
    assert detail(response) == AMOUNT_TWO_DECIMALS
    assert db_count(db_session) == 0


def test_bud_tc_018_refuse_amount_above_the_limit(client, db_session):
    """BUD-R5: an amount above 9999999999.99 is refused, not a 500 error."""
    category_id = make_category(client)

    response = try_create(client, category_id, amount=10000000000)

    assert response.status_code == 422
    assert detail(response) == AMOUNT_TOO_LARGE
    assert db_count(db_session) == 0


def test_bud_tc_019_refuse_remarks_over_200_characters(client, db_session):
    """BUD-R9: remarks of 201 characters are refused."""
    category_id = make_category(client)

    response = try_create(client, category_id, remarks="a" * 201)

    assert response.status_code == 422
    assert detail(response) == REMARKS_TOO_LONG
    assert db_count(db_session) == 0


def test_bud_tc_020_refuse_amount_that_is_not_a_number(client, db_session):
    """BUD-R5: an amount that is not a number fails the shape check (422)."""
    category_id = make_category(client)

    response = try_create(client, category_id, amount="abc")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "planned_amount"]
    assert db_count(db_session) == 0


def test_bud_tc_021_refuse_missing_category_id(client, db_session):
    """BUD-R1: a request with no category_id fails the shape check (422)."""
    response = client.post(
        BUDGETS,
        json={"budget_month": 1, "budget_year": 2027, "planned_amount": 1000},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "category_id"]
    assert db_count(db_session) == 0


def test_bud_tc_022_refuse_category_that_does_not_exist(client, db_session):
    """BUD-R6: a category that does not exist is not found (404)."""
    response = try_create(client, 999)

    assert response.status_code == 404
    assert detail(response) == CATEGORY_NOT_FOUND_999
    assert db_count(db_session) == 0


def test_bud_tc_023_refuse_inactive_category(client, db_session):
    """BUD-R6: an inactive category is a conflict (409)."""
    category_id = make_category(client)
    deactivate_category(client, category_id)

    response = try_create(client, category_id)

    assert response.status_code == 409
    assert detail(response) == f"BUD-R6: Category with ID {category_id} is inactive"
    assert db_count(db_session) == 0


def test_bud_tc_024_refuse_duplicate_line(client, db_session):
    """BUD-R4: a second line for the same month, year and category is a conflict."""
    category_id = make_category(client)
    first = create(client, category_id, amount=5000)

    response = try_create(client, category_id, amount=6000)

    assert response.status_code == 409
    assert detail(response) == (
        f"BUD-R4: Budget for category ID {category_id} already exists for 1/2027"
    )
    assert db_row(db_session, first["budget_id"]).planned_amount == Decimal("5000.00")
    assert db_count(db_session) == 1


# Extra tests (not in the sheet): the date logic of BUD-R10 and BUD-R3.


def test_bud_r10_next_month_in_a_normal_month(client, monkeypatch):
    """BUD-R10: in June the next month is July of the same year."""
    set_today(monkeypatch, date(2026, 6, 10))
    category_id = make_category(client)

    accepted = try_create(client, category_id, month=7, year=2026)
    refused = try_create(client, category_id, month=1, year=2027)

    assert accepted.status_code == 201
    assert refused.status_code == 422
    assert detail(refused) == (
        "BUD-R10: Budget can only be created for the next month, 7/2026"
    )


def test_bud_r3_december_rolls_into_january_of_next_year(client):
    """BUD-R3: with today in December, the next month is January of next year."""
    category_id = make_category(client)

    body = create(client, category_id, month=1, year=2027)

    assert (body["budget_month"], body["budget_year"]) == (1, 2027)


# ---------------------------------------------------------------------------
# View by month (BUD-R11, BUD-R6)
# ---------------------------------------------------------------------------


def test_bud_tc_025_view_lines_ordered_by_category_name(client):
    """BUD-R11: the lines come back ordered by category name, not by id."""
    zebra = make_category(client, "Zebra")
    apple = make_category(client, "Apple")
    mango = make_category(client, "Mango")
    for category_id in (zebra, apple, mango):
        create(client, category_id)

    response = view(client, 1, 2027)

    assert response.status_code == 200
    rows = response.json()
    assert [row["category_id"] for row in rows] == [apple, mango, zebra]
    assert all(row["sub_category_id"] is None for row in rows)


def test_bud_tc_026_month_with_no_lines_is_empty_list(client):
    """BUD-R11: a month with no lines gives an empty list."""
    response = view(client, 3, 2027)

    assert response.status_code == 200
    assert response.json() == []


def test_bud_tc_027_same_month_other_year_is_empty_list(client):
    """BUD-R11: the same month in another year gives an empty list."""
    create(client, make_category(client))

    response = view(client, 1, 2026)

    assert response.status_code == 200
    assert response.json() == []


def test_bud_tc_028_view_refuses_month_0(client):
    """BUD-R11: month 0 is refused."""
    response = view(client, 0, 2027)

    assert response.status_code == 422
    assert detail(response) == MONTH_RANGE


def test_bud_tc_029_view_refuses_month_13(client):
    """BUD-R11: month 13 is refused."""
    response = view(client, 13, 2027)

    assert response.status_code == 422
    assert detail(response) == MONTH_RANGE


def test_bud_tc_030_view_refuses_missing_month(client):
    """BUD-R11: a request with no month fails the shape check (422)."""
    response = client.get(BUDGETS, params={"budget_year": 2027})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "budget_month"]


def test_bud_tc_031_view_refuses_missing_year(client):
    """BUD-R11: a request with no year fails the shape check (422)."""
    response = client.get(BUDGETS, params={"budget_month": 1})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "budget_year"]


def test_bud_tc_032_view_refuses_month_that_is_not_a_number(client):
    """BUD-R11: a month that is not a number fails the shape check (422)."""
    response = client.get(BUDGETS, params={"budget_month": "abc", "budget_year": 2027})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "budget_month"]


def test_bud_tc_033_line_stays_after_category_is_deactivated(client):
    """BUD-R6: a line stays visible after its category is deactivated."""
    category_id = make_category(client)
    line = create(client, category_id)
    deactivate_category(client, category_id)

    response = view(client, 1, 2027)

    assert response.status_code == 200
    assert [row["budget_id"] for row in response.json()] == [line["budget_id"]]


def test_bud_tc_034_there_is_no_view_one_endpoint(client):
    """BUD-R11: there is no view-one endpoint."""
    response = client.get(BUDGETS + "1")

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Insert-only (BUD-R7)
# ---------------------------------------------------------------------------


def test_bud_tc_035_there_is_no_patch_endpoint(client):
    """BUD-R7: there is no update endpoint on one line."""
    response = client.patch(BUDGETS + "1", json={"planned_amount": 9000})

    assert response.status_code == 404


def test_bud_tc_036_put_on_the_list_is_not_allowed(client):
    """BUD-R7: PUT on the list is not allowed."""
    response = client.put(BUDGETS, json={"planned_amount": 9000})

    assert response.status_code == 405


def test_bud_tc_037_there_is_no_delete_endpoint(client):
    """BUD-R7: there is no delete endpoint on one line."""
    response = client.delete(BUDGETS + "1")

    assert response.status_code == 404


def test_bud_tc_038_delete_on_the_list_is_not_allowed(client):
    """BUD-R7: DELETE on the list is not allowed."""
    response = client.delete(BUDGETS)

    assert response.status_code == 405


# ---------------------------------------------------------------------------
# Database constraints (BUD-R4, BUD-R3, BUD-R5, BUD-R6)
# ---------------------------------------------------------------------------


def test_bud_tc_039_database_refuses_duplicate_with_null_sub_category(
    client, db_session
):
    """BUD-R4: the database refuses a duplicate even with an empty sub-category."""
    category_id = make_category(client)
    create(client, category_id)

    error = insert_error(
        db_session,
        budget_month=1,
        budget_year=2027,
        category_id=category_id,
        planned_amount=Decimal(100),
    )

    assert "uq_budget_budget_month" in error


def test_bud_tc_040_database_refuses_month_13(client, db_session):
    """BUD-R3: the database refuses a budget month of 13."""
    category_id = make_category(client)

    error = insert_error(
        db_session,
        budget_month=13,
        budget_year=2027,
        category_id=category_id,
        planned_amount=Decimal(100),
    )

    assert "ck_budget_month_1_to_12" in error


def test_bud_tc_041_database_refuses_amount_zero(client, db_session):
    """BUD-R5: the database refuses a planned amount of 0."""
    category_id = make_category(client)

    error = insert_error(
        db_session,
        budget_month=1,
        budget_year=2027,
        category_id=category_id,
        planned_amount=Decimal(0),
    )

    assert "ck_budget_amount_gt_0" in error


def test_bud_tc_042_database_refuses_category_that_does_not_exist(db_session):
    """BUD-R6: the database refuses a category that does not exist."""
    error = insert_error(
        db_session,
        budget_month=1,
        budget_year=2027,
        category_id=999,
        planned_amount=Decimal(100),
    )

    assert "fk_budget_category_id_category" in error


# ---------------------------------------------------------------------------
# Update, delete and truncate are blocked (BUD-R7, COM-R2)
# ---------------------------------------------------------------------------


def test_bud_tc_043_update_is_refused(client, db_session):
    """BUD-R7: pf_user has no UPDATE privilege, so an update is refused."""
    category_id = make_category(client)
    budget_id = create(client, category_id, amount=1000)["budget_id"]

    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(
            text(
                "UPDATE finance.budget SET planned_amount = 2000 "
                "WHERE budget_id = :id"
            ),
            {"id": budget_id},
        )

    assert db_row(db_session, budget_id).planned_amount == Decimal("1000.00")


def test_bud_tc_044_delete_is_refused(client, db_session):
    """BUD-R7: pf_user has no DELETE privilege, so a delete is refused."""
    category_id = make_category(client)
    budget_id = create(client, category_id)["budget_id"]

    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(
            text("DELETE FROM finance.budget WHERE budget_id = :id"),
            {"id": budget_id},
        )

    assert db_count(db_session) == 1


def test_bud_tc_045_truncate_is_refused(client, db_session):
    """BUD-R7: pf_user has no TRUNCATE privilege, so a truncate is refused."""
    category_id = make_category(client)
    create(client, category_id)

    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(text("TRUNCATE finance.budget"))

    assert db_count(db_session) == 1
