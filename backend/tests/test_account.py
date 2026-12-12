"""
Personal Finance Management System (PFMS)
Account tests

Purpose:
    Automates the manual account test sheet
    (documentation/testcases/Account_Test_Cases.xlsx). Each test is named
    after its ACC-TC id, so a failing test points straight at the sheet row
    and the rule it covers.

Notes:
    Every test builds the accounts it needs, so tests do not depend on each
    other or on run order. conftest rolls everything back after each test.
    Ids are taken from the API responses, never assumed, because identity
    values keep advancing across rolled-back tests.

    The DB checks read the row again from the database (expire_all first),
    which matches the "DB Verification" column of the sheet.

    ACC-TC-039 and ACC-TC-040 (DELETE and TRUNCATE blocked) are added after
    the protection triggers migration.
"""

# Third-party imports
import pytest
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

# Local imports
from app.models.account.account import Account

ACCOUNTS = "/accounts/"

# Messages that more than one test checks.
NOT_FOUND_999 = "Account with ID 999 doesn't exist"
EMPTY_NAME = "ACC-R5: Account name cannot be empty"
BAD_CHARACTERS = "ACC-R5: Account name can only contain letters and spaces"
SET_TOGETHER = "ACC-R10: Primary and Salary must be set together"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def account_payload(name, account_type="Savings", holder=False):
    """Body for POST /accounts/; holder=True sets both Primary and Salary."""
    return {
        "account_name": name,
        "account_type": account_type,
        "is_primary": holder,
        "is_salary_account": holder,
    }


def create(client, name, account_type="Savings", holder=False):
    """Create an account through the API and return the response body."""
    response = client.post(ACCOUNTS, json=account_payload(name, account_type, holder))
    assert response.status_code == 201, response.text
    return response.json()


def db_row(db_session, account_id):
    """Read the account again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(Account, account_id)


def db_count(db_session):
    """Number of account rows in the database."""
    db_session.expire_all()
    return db_session.query(Account).count()


def holder_ids(db_session):
    """Ids of every account that holds the Primary and Salary status."""
    db_session.expire_all()
    rows = db_session.query(Account).filter(Account.is_primary).all()
    return [row.account_id for row in rows]


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


@pytest.fixture
def accounts(client):
    """The sheet's standard state, built through the API.

    ICICI (Savings), STATE BANK (Savings), WALLET (Physical Cash, inactive),
    AXIS (Savings, Primary and Salary holder). Returns name -> id.
    """
    ids = {
        "ICICI": create(client, "ICICI")["account_id"],
        "STATE BANK": create(client, "State Bank")["account_id"],
        "WALLET": create(client, "Wallet", "Physical Cash")["account_id"],
        "AXIS": create(client, "Axis", holder=True)["account_id"],
    }
    response = client.patch(ACCOUNTS + "deactivate", json={"account_id": ids["WALLET"]})
    assert response.status_code == 200, response.text
    return ids


# ---------------------------------------------------------------------------
# Create (ACC-R5 to ACC-R10, ACC-R12)
# ---------------------------------------------------------------------------


def test_acc_tc_001_create_valid_account_is_active(client, db_session):
    """ACC-R8: a new account is Active; name and type are cleaned."""
    response = client.post(ACCOUNTS, json=account_payload("icici", "savings"))

    assert response.status_code == 201
    body = response.json()
    assert body["account_name"] == "ICICI"
    assert body["account_type"] == "Savings"
    assert body["is_active"] is True

    row = db_row(db_session, body["account_id"])
    assert row.account_name == "ICICI"
    assert row.is_active is True


def test_acc_tc_002_create_without_holder_during_setup(client, db_session):
    """ACC-R12: accounts can be created while no account holds the status."""
    create(client, "ICICI")
    body = create(client, "State Bank")

    assert body["account_name"] == "STATE BANK"
    assert body["is_primary"] is False
    assert db_count(db_session) == 2
    assert holder_ids(db_session) == []


@pytest.mark.parametrize(
    ("case_id", "name", "message"),
    [
        ("ACC-TC-003", "", EMPTY_NAME),
        ("ACC-TC-004", "   ", EMPTY_NAME),
        ("ACC-TC-005", "Hdfc1", BAD_CHARACTERS),
        ("ACC-TC-006", "Hdfc@", BAD_CHARACTERS),
        (
            "ACC-TC-007",
            "Abcdefghij Klmnopqrs",
            "ACC-R5: Account name cannot be longer than 18 characters",
        ),
    ],
)
def test_acc_tc_003_to_007_reject_bad_names(client, db_session, case_id, name, message):
    """ACC-R5: blank, non-letter and too-long names are rejected."""
    response = client.post(ACCOUNTS, json=account_payload(name))

    assert response.status_code == 422, case_id
    assert detail(response) == message, case_id
    assert db_count(db_session) == 0, case_id


def test_acc_tc_007b_name_of_exactly_18_characters_is_accepted(client):
    """ACC-R5 boundary: 18 characters is the limit, so it is allowed."""
    body = create(client, "Abcdefghij Klmnopq")
    assert len(body["account_name"]) == 18


def test_acc_tc_008_reject_duplicate_name(client, db_session):
    """ACC-R6: the duplicate check ignores case and extra spaces."""
    create(client, "ICICI")

    response = client.post(ACCOUNTS, json=account_payload("  icici  "))

    assert response.status_code == 409
    assert detail(response) == "ACC-R6: Account with name 'ICICI' already exists"
    assert db_count(db_session) == 1


def test_acc_tc_009_messy_account_type_is_cleaned(client):
    """ACC-R7: the type is trimmed, spaces collapsed and title-cased."""
    body = create(client, "Wallet", "  physical   CASH ")

    assert body["account_name"] == "WALLET"
    assert body["account_type"] == "Physical Cash"


def test_acc_tc_010_reject_undefined_account_type(client, db_session):
    """ACC-R7: an unknown type is rejected by Pydantic (detail is a list)."""
    response = client.post(ACCOUNTS, json=account_payload("Card", "Credit Card"))

    assert response.status_code == 422
    errors = detail(response)
    assert isinstance(errors, list)
    assert errors[0]["loc"][-1] == "account_type"
    assert db_count(db_session) == 0


@pytest.mark.parametrize(
    ("case_id", "is_primary", "is_salary"),
    [("ACC-TC-011", True, False), ("ACC-TC-012", False, True)],
)
def test_acc_tc_011_012_flags_must_be_set_together(
    client, db_session, case_id, is_primary, is_salary
):
    """ACC-R10: Primary and Salary must both be true or both be false."""
    payload = account_payload("Kotak")
    payload["is_primary"] = is_primary
    payload["is_salary_account"] = is_salary

    response = client.post(ACCOUNTS, json=payload)

    assert response.status_code == 422, case_id
    assert detail(response) == SET_TOGETHER, case_id
    assert db_count(db_session) == 0, case_id


def test_acc_tc_014_create_holder_when_none_exists(client, db_session):
    """ACC-R9: the first holder can be created when nobody holds the status."""
    create(client, "ICICI")
    body = create(client, "Axis", holder=True)

    assert body["is_primary"] is True
    assert body["is_salary_account"] is True
    assert body["is_active"] is True
    assert holder_ids(db_session) == [body["account_id"]]


def test_acc_tc_016_reject_second_holder(client, db_session, accounts):
    """ACC-R9: a second holder cannot be created."""
    response = client.post(ACCOUNTS, json=account_payload("Kotak", holder=True))

    assert response.status_code == 409
    assert (
        detail(response)
        == "ACC-R9: An account with Primary and Salary status already exists"
    )
    assert db_count(db_session) == 4
    assert holder_ids(db_session) == [accounts["AXIS"]]


# ---------------------------------------------------------------------------
# Setup status (ACC-R1, ACC-R2, ACC-R13)
# ---------------------------------------------------------------------------


def test_acc_tc_013_setup_fails_without_holder(client):
    """ACC-R13 / ACC-R1: setup is incomplete while nobody holds the status."""
    create(client, "ICICI")

    response = client.get(ACCOUNTS + "setup-status")

    assert response.status_code == 409
    assert detail(response) == "ACC-R1: No account holds the Primary and Salary status"


def test_acc_tc_015_setup_valid_with_one_active_holder(client, accounts):
    """ACC-R1: exactly one active holder means setup is complete."""
    response = client.get(ACCOUNTS + "setup-status")

    assert response.status_code == 200
    assert response.json() == {"status": "valid"}


def test_acc_r2_database_blocks_inactive_holder(db_session, accounts):
    """ACC-R2: the database itself refuses an inactive holder.

    The API never leaves the holder inactive (deactivate moves the status),
    and the check constraint ck_account_salary_account_active blocks the
    state even for a direct UPDATE. So the setup-status ACC-R2 branch is
    defence in depth: this test proves the database layer.
    """
    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            update(Account)
            .where(Account.account_id == accounts["AXIS"])
            .values(is_active=False)
        )
        db_session.flush()

    assert "ck_account_salary_account_active" in str(error.value)

    # The failed statement aborts the savepoint; roll it back before reading.
    db_session.rollback()
    assert db_row(db_session, accounts["AXIS"]).is_active is True


# ---------------------------------------------------------------------------
# Deactivate (ACC-R3, ACC-R11, ACC-R14, ACC-R15)
# ---------------------------------------------------------------------------


def test_acc_tc_017_deactivate_normal_account(client, db_session, accounts):
    """A normal account is deactivated; its flags stay false."""
    response = client.patch(
        ACCOUNTS + "deactivate", json={"account_id": accounts["ICICI"]}
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    row = db_row(db_session, accounts["ICICI"])
    assert row.is_active is False
    assert row.is_primary is False


def test_acc_tc_018_holder_needs_replacement(client, db_session, accounts):
    """ACC-R3: the holder cannot be deactivated without a replacement."""
    response = client.patch(
        ACCOUNTS + "deactivate", json={"account_id": accounts["AXIS"]}
    )

    assert response.status_code == 409
    assert detail(response) == (
        "ACC-R3: Replacement Account ID cannot be null for a Primary and Salary account"
    )
    assert db_row(db_session, accounts["AXIS"]).is_active is True


@pytest.mark.parametrize(
    ("case_id", "replacement", "status", "message"),
    [
        (
            "ACC-TC-019",
            "AXIS",
            409,
            "ACC-R11: Replacement account cannot be the same as the requested account",
        ),
        (
            "ACC-TC-020",
            "WALLET",
            409,
            "ACC-R11: Replacement account must be active",
        ),
        ("ACC-TC-021", None, 404, NOT_FOUND_999),
    ],
)
def test_acc_tc_019_to_021_reject_bad_replacement(
    client, db_session, accounts, case_id, replacement, status, message
):
    """ACC-R11: the replacement must exist, differ from the holder and be active."""
    replacement_id = accounts[replacement] if replacement else 999

    response = client.patch(
        ACCOUNTS + "deactivate",
        json={"account_id": accounts["AXIS"], "replacement_account_id": replacement_id},
    )

    assert response.status_code == status, case_id
    assert detail(response) == message, case_id
    assert holder_ids(db_session) == [accounts["AXIS"]], case_id
    assert db_row(db_session, accounts["AXIS"]).is_active is True, case_id


def test_acc_tc_022_deactivate_holder_moves_status(client, db_session, accounts):
    """ACC-R2 / ACC-R3 / ACC-R10: the holder is deactivated and the status moves."""
    response = client.patch(
        ACCOUNTS + "deactivate",
        json={
            "account_id": accounts["AXIS"],
            "replacement_account_id": accounts["STATE BANK"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["is_active"] is False
    assert body["is_primary"] is False
    assert body["is_salary_account"] is False

    new_holder = db_row(db_session, accounts["STATE BANK"])
    assert new_holder.is_primary is True
    assert new_holder.is_salary_account is True
    assert new_holder.is_active is True
    assert holder_ids(db_session) == [accounts["STATE BANK"]]


def test_acc_tc_030_reject_deactivating_inactive_account(client, accounts):
    """ACC-R15: an inactive account cannot be deactivated again."""
    response = client.patch(
        ACCOUNTS + "deactivate", json={"account_id": accounts["WALLET"]}
    )

    assert response.status_code == 409
    assert detail(response) == (
        f"ACC-R15: Account with ID '{accounts['WALLET']}' is already inactive"
    )


def test_acc_tc_038_last_active_account_cannot_be_deactivated(client, db_session):
    """ACC-R14: at least one account must always remain active.

    Not reachable on the dev data (a holder always exists), but reachable on
    an empty database: one normal account, no holder yet (ACC-R12).
    """
    only = create(client, "ICICI")

    response = client.patch(
        ACCOUNTS + "deactivate", json={"account_id": only["account_id"]}
    )

    assert response.status_code == 409
    assert detail(response) == "ACC-R14: At least one account must always remain active"
    assert db_row(db_session, only["account_id"]).is_active is True


# ---------------------------------------------------------------------------
# Activate (ACC-R15)
# ---------------------------------------------------------------------------


def test_acc_tc_023_activate_inactive_account(client, db_session, accounts):
    """An inactive account is activated; its flags stay false."""
    response = client.patch(
        ACCOUNTS + "activate", json={"account_id": accounts["WALLET"]}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["is_active"] is True
    assert body["is_primary"] is False
    assert holder_ids(db_session) == [accounts["AXIS"]]


def test_acc_tc_031_reject_activating_active_account(client, accounts):
    """ACC-R15: an active account cannot be activated again."""
    response = client.patch(
        ACCOUNTS + "activate", json={"account_id": accounts["ICICI"]}
    )

    assert response.status_code == 409
    assert (
        detail(response)
        == "ACC-R15: Account is already active and cannot be activated again"
    )


# ---------------------------------------------------------------------------
# Salary status (ACC-R4, ACC-R10, ACC-R16)
# ---------------------------------------------------------------------------


def test_acc_tc_024_salary_activate_moves_status(client, db_session, accounts):
    """ACC-R10: salary activate gives the status and returns the NEW holder."""
    response = client.patch(
        ACCOUNTS + "salary/activate", json={"account_id": accounts["ICICI"]}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["account_id"] == accounts["ICICI"]
    assert body["is_primary"] is True
    assert body["is_salary_account"] is True

    old_holder = db_row(db_session, accounts["AXIS"])
    assert old_holder.is_primary is False
    assert old_holder.is_active is True
    assert holder_ids(db_session) == [accounts["ICICI"]]


def test_acc_tc_025_salary_deactivate_to_lower_id(client, db_session, accounts):
    """ACC-R10: salary deactivate returns the OLD holder.

    The replacement has a lower id than the holder, which retests the V1
    flush defect (both updates sent together broke the one-holder index).
    """
    assert accounts["ICICI"] < accounts["AXIS"]

    response = client.patch(
        ACCOUNTS + "salary/deactivate",
        json={
            "account_id": accounts["AXIS"],
            "replacement_account_id": accounts["ICICI"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["account_id"] == accounts["AXIS"]
    assert body["is_primary"] is False
    assert body["is_active"] is True
    assert holder_ids(db_session) == [accounts["ICICI"]]


def test_acc_tc_026_reject_status_for_inactive_account(client, db_session, accounts):
    """ACC-R4: an inactive account cannot be given the status."""
    response = client.patch(
        ACCOUNTS + "salary/activate", json={"account_id": accounts["WALLET"]}
    )

    assert response.status_code == 409
    assert detail(response) == (
        "ACC-R4: An inactive account cannot be given the Primary and Salary status"
    )
    assert holder_ids(db_session) == [accounts["AXIS"]]


def test_acc_tc_032_salary_deactivate_by_non_holder(client, db_session, accounts):
    """ACC-R16: only the holder can give up the status."""
    response = client.patch(
        ACCOUNTS + "salary/deactivate",
        json={
            "account_id": accounts["STATE BANK"],
            "replacement_account_id": accounts["ICICI"],
        },
    )

    assert response.status_code == 409
    assert detail(response) == (
        f"ACC-R16: The account '{accounts['STATE BANK']}' given does not hold "
        "the Primary and Salary status"
    )
    assert holder_ids(db_session) == [accounts["AXIS"]]


def test_acc_tc_033_salary_activate_on_holder(client, db_session, accounts):
    """ACC-R16: the holder cannot receive the status again."""
    response = client.patch(
        ACCOUNTS + "salary/activate", json={"account_id": accounts["AXIS"]}
    )

    assert response.status_code == 409
    assert detail(response) == (
        f"ACC-R16: The account '{accounts['AXIS']}' already holds "
        "Primary and Salary status"
    )
    assert holder_ids(db_session) == [accounts["AXIS"]]


def test_acc_r12_salary_activate_with_no_current_holder(client, db_session):
    """ACC-R12: during first setup the status can be given with no old holder."""
    first = create(client, "ICICI")

    response = client.patch(
        ACCOUNTS + "salary/activate", json={"account_id": first["account_id"]}
    )

    assert response.status_code == 200
    assert holder_ids(db_session) == [first["account_id"]]


# ---------------------------------------------------------------------------
# Account type (ACC-R7)
# ---------------------------------------------------------------------------


def test_acc_tc_027_change_account_type(client, db_session, accounts):
    """ACC-R7: the type changes, and lower-case input is cleaned."""
    response = client.patch(
        ACCOUNTS + "type",
        json={"account_id": accounts["ICICI"], "account_type": "physical cash"},
    )

    assert response.status_code == 200
    assert response.json()["account_type"] == "Physical Cash"
    row = db_row(db_session, accounts["ICICI"])
    assert row.account_name == "ICICI"
    assert row.is_active is True


def test_acc_tc_028_reject_undefined_type_on_update(client, db_session, accounts):
    """ACC-R7: an unknown type is rejected by Pydantic; nothing changes."""
    response = client.patch(
        ACCOUNTS + "type",
        json={"account_id": accounts["ICICI"], "account_type": "Credit Card"},
    )

    assert response.status_code == 422
    assert isinstance(detail(response), list)
    assert db_row(db_session, accounts["ICICI"]).account_type.value == "Savings"


def test_acc_tc_029_type_change_on_missing_account(client):
    """A type change on a missing account returns 404."""
    response = client.patch(
        ACCOUNTS + "type", json={"account_id": 999, "account_type": "Savings"}
    )

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


# ---------------------------------------------------------------------------
# Read (general)
# ---------------------------------------------------------------------------


def test_acc_tc_034_list_accounts_in_id_order(client, accounts):
    """All accounts are listed in id order, inactive ones included."""
    response = client.get(ACCOUNTS)

    assert response.status_code == 200
    ids = [row["account_id"] for row in response.json()]
    assert ids == sorted(accounts.values())


def test_acc_tc_035_get_one_account(client, accounts):
    """One account is returned by id."""
    response = client.get(ACCOUNTS + str(accounts["AXIS"]))

    assert response.status_code == 200
    body = response.json()
    assert body["account_name"] == "AXIS"
    assert body["is_primary"] is True


def test_acc_tc_036_get_missing_account(client):
    """A missing id returns 404 with the generic message."""
    response = client.get(ACCOUNTS + "999")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_acc_tc_037_reject_non_integer_id(client):
    """FastAPI rejects a non-integer id before the router runs."""
    response = client.get(ACCOUNTS + "abc")

    assert response.status_code == 422
    assert detail(response)[0]["type"] == "int_parsing"
