"""
Personal Finance Management System (PFMS)
Payment mode tests

Purpose:
    Automates the manual payment mode test sheet
    (documentation/testcases/Payment_Mode_Test_Cases.xlsx). Each test is named
    after its PM-TC id, so a failing test points straight at the sheet row
    and the rule it covers.

Notes:
    Payment modes cannot be created through the API (PM-R3), so the
    payment_modes fixture loads the seven fixed modes straight into the test
    database. conftest rolls everything back after each test, so nothing is
    kept and tests do not depend on each other or on run order. Ids are taken
    from the database, never assumed.

    The expected messages are the exact texts raised by the payment mode
    service. If a message changes there, change it here and in the test sheet.

    PM-TC-021 and PM-TC-022 run as pf_user, which has no DELETE or TRUNCATE
    privilege, so the database answers "permission denied". The trigger
    message that stops even the owner is checked by hand in the test sheet,
    as pf_admin.
"""

# Third-party imports
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, ProgrammingError

# Local imports
from app.enums.payment_mode.payment_mode_type import PaymentModeType
from app.models.payment_mode.payment_mode import PaymentMode

PAYMENT_MODES = "/payment-modes/"

# Message that more than one test checks (PM-R5).
NOT_FOUND_999 = "PM-R5: Payment Mode with ID 999 doesn't exist"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def db_row(db_session, payment_mode_id):
    """Read the payment mode again from the database, not from the session cache."""
    db_session.expire_all()
    return db_session.get(PaymentMode, payment_mode_id)


def db_count(db_session):
    """Number of payment mode rows in the database."""
    db_session.expire_all()
    return db_session.query(PaymentMode).count()


def detail(response):
    """The error message from a response."""
    return response.json()["detail"]


def set_status(client, action, payment_mode_id):
    """Send a deactivate or activate request and return the response."""
    return client.patch(
        PAYMENT_MODES + action, json={"payment_mode_id": payment_mode_id}
    )


@pytest.fixture
def payment_modes(db_session):
    """The seven fixed payment modes, all Active. Returns name -> id."""
    for mode in PaymentModeType:
        row = (
            db_session.query(PaymentMode)
            .filter(PaymentMode.payment_mode_name == mode)
            .one_or_none()
        )
        if row is None:
            db_session.add(PaymentMode(payment_mode_name=mode))
        else:
            row.is_active = True
    db_session.flush()

    return {
        row.payment_mode_name.value: row.payment_mode_id
        for row in db_session.query(PaymentMode).all()
    }


# ---------------------------------------------------------------------------
# Read (PM-R1, PM-R5)
# ---------------------------------------------------------------------------


def test_pm_tc_001_list_payment_modes_in_id_order(client, payment_modes):
    """PM-R1: the seven modes are listed in id order, all Active."""
    response = client.get(PAYMENT_MODES)

    assert response.status_code == 200
    rows = response.json()
    assert [row["payment_mode_name"] for row in rows] == [
        mode.value for mode in PaymentModeType
    ]
    assert [row["payment_mode_id"] for row in rows] == sorted(payment_modes.values())
    assert all(row["is_active"] is True for row in rows)


def test_pm_tc_002_get_one_payment_mode(client, payment_modes):
    """PM-R5: one payment mode is returned by id."""
    response = client.get(PAYMENT_MODES + str(payment_modes["UPI"]))

    assert response.status_code == 200
    assert response.json()["payment_mode_id"] == payment_modes["UPI"]
    assert response.json()["payment_mode_name"] == "UPI"
    assert response.json()["is_active"] is True


def test_pm_tc_003_get_missing_payment_mode(client):
    """PM-R5: a missing id returns 404 with the rule id in the message."""
    response = client.get(PAYMENT_MODES + "999")

    assert response.status_code == 404
    assert detail(response) == NOT_FOUND_999


def test_pm_tc_004_reject_non_integer_id(client):
    """FastAPI rejects a non-integer id before the router runs."""
    response = client.get(PAYMENT_MODES + "abc")

    assert response.status_code == 422
    assert detail(response)[0]["type"] == "int_parsing"


# ---------------------------------------------------------------------------
# Deactivate and activate (PM-R4, PM-R5)
# ---------------------------------------------------------------------------


def test_pm_tc_005_deactivate_active_payment_mode(client, db_session, payment_modes):
    """PM-R4: an active payment mode can be deactivated."""
    cash_id = payment_modes["Cash"]

    response = set_status(client, "deactivate", cash_id)

    assert response.status_code == 200
    assert response.json()["payment_mode_name"] == "Cash"
    assert response.json()["is_active"] is False
    assert db_row(db_session, cash_id).is_active is False


def test_pm_tc_006_reject_deactivating_inactive_payment_mode(client, payment_modes):
    """PM-R4: an inactive payment mode cannot be deactivated again."""
    cash_id = payment_modes["Cash"]
    set_status(client, "deactivate", cash_id)

    response = set_status(client, "deactivate", cash_id)

    assert response.status_code == 409
    assert detail(response) == (
        f"PM-R4: Payment Mode with id '{cash_id}' is already deactivated"
    )


def test_pm_tc_007_other_payment_modes_keep_their_status(client, payment_modes):
    """PM-R4: deactivating one mode changes no other; the list still shows it."""
    cash_id = payment_modes["Cash"]
    set_status(client, "deactivate", cash_id)

    response = client.get(PAYMENT_MODES)

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 7
    for row in rows:
        assert row["is_active"] is (row["payment_mode_id"] != cash_id)


def test_pm_tc_008_activate_inactive_payment_mode(client, db_session, payment_modes):
    """PM-R4: an inactive payment mode can be activated again."""
    cash_id = payment_modes["Cash"]
    set_status(client, "deactivate", cash_id)

    response = set_status(client, "activate", cash_id)

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert db_row(db_session, cash_id).is_active is True


def test_pm_tc_009_reject_activating_active_payment_mode(client, payment_modes):
    """PM-R4: an active payment mode cannot be activated again."""
    cash_id = payment_modes["Cash"]

    response = set_status(client, "activate", cash_id)

    assert response.status_code == 409
    assert detail(response) == (
        f"PM-R4: Payment Mode with ID '{cash_id}' is already active"
    )


@pytest.mark.parametrize(
    ("case_id", "action"),
    [("PM-TC-010", "deactivate"), ("PM-TC-011", "activate")],
)
def test_pm_tc_010_011_status_change_on_missing_payment_mode(client, case_id, action):
    """PM-R5: deactivating or activating a missing payment mode returns 404."""
    response = set_status(client, action, 999)

    assert response.status_code == 404, case_id
    assert detail(response) == NOT_FOUND_999, case_id


@pytest.mark.parametrize(
    ("case_id", "action"),
    [("PM-TC-012", "deactivate"), ("PM-TC-014", "activate")],
)
def test_pm_tc_012_014_reject_status_change_without_fields(client, case_id, action):
    """A body with no fields is rejected by Pydantic (detail is a list)."""
    response = client.patch(PAYMENT_MODES + action, json={})

    assert response.status_code == 422, case_id
    errors = detail(response)
    assert {error["type"] for error in errors} == {"missing"}, case_id
    assert {tuple(error["loc"]) for error in errors} == {
        ("body", "payment_mode_id")
    }, case_id


def test_pm_tc_013_reject_deactivate_with_text_id(client):
    """A text id is rejected by Pydantic before the service runs."""
    response = client.patch(
        PAYMENT_MODES + "deactivate", json={"payment_mode_id": "abc"}
    )

    assert response.status_code == 422
    assert detail(response)[0]["type"] == "int_parsing"


# ---------------------------------------------------------------------------
# No create, rename or delete (PM-R3, PM-R6)
# ---------------------------------------------------------------------------


def test_pm_tc_015_payment_mode_cannot_be_created(client, db_session, payment_modes):
    """PM-R3: there is no POST endpoint, so no payment mode can be created."""
    response = client.post(PAYMENT_MODES, json={"payment_mode_name": "Wallet"})

    assert response.status_code == 405
    assert db_count(db_session) == 7


def test_pm_tc_016_payment_mode_cannot_be_renamed(client, db_session, payment_modes):
    """PM-R3: there is no rename endpoint, so the name cannot change."""
    upi_id = payment_modes["UPI"]

    response = client.patch(
        PAYMENT_MODES + str(upi_id), json={"payment_mode_name": "Wallet"}
    )

    assert response.status_code == 405
    assert db_row(db_session, upi_id).payment_mode_name == PaymentModeType.UPI


def test_pm_tc_017_no_delete_endpoint(client, db_session, payment_modes):
    """PM-R6: there is no DELETE endpoint, so no payment mode can be removed."""
    response = client.delete(PAYMENT_MODES + str(payment_modes["UPI"]))

    assert response.status_code == 405
    assert db_count(db_session) == 7


# ---------------------------------------------------------------------------
# Database guarantees on the name (PM-R2)
# ---------------------------------------------------------------------------


def test_pm_tc_018_reject_duplicate_name(db_session, payment_modes):
    """PM-R2: the name is unique, so a second 'UPI' is refused."""
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(PaymentMode(payment_mode_name=PaymentModeType.UPI))
        db_session.flush()

    assert db_count(db_session) == 7


def test_pm_tc_019_reject_name_not_in_the_list(db_session, payment_modes):
    """PM-R2: the enum type refuses a name that is not one of the seven."""
    with pytest.raises(DataError), db_session.begin_nested():
        db_session.execute(
            text(
                "INSERT INTO finance.payment_mode (payment_mode_name) "
                "VALUES ('Wallet')"
            )
        )

    assert db_count(db_session) == 7


def test_pm_tc_020_reject_missing_name(db_session, payment_modes):
    """PM-R2: the name is not null, so a missing name is refused."""
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            text(
                "INSERT INTO finance.payment_mode (payment_mode_name) " "VALUES (NULL)"
            )
        )

    assert db_count(db_session) == 7


# ---------------------------------------------------------------------------
# Delete and truncate are blocked (PM-R6, COM-R2)
# ---------------------------------------------------------------------------


def test_pm_tc_021_delete_is_refused(db_session, payment_modes):
    """PM-R6: pf_user has no DELETE privilege, so a delete is refused."""
    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(
            text("DELETE FROM finance.payment_mode WHERE payment_mode_id = :id"),
            {"id": payment_modes["UPI"]},
        )

    assert db_count(db_session) == 7


def test_pm_tc_022_truncate_is_refused(db_session, payment_modes):
    """PM-R6: pf_user has no TRUNCATE privilege, so a truncate is refused."""
    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        db_session.begin_nested(),
    ):
        db_session.execute(text("TRUNCATE finance.payment_mode"))

    assert db_count(db_session) == 7
