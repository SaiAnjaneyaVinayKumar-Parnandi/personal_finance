"""Smoke tests: the test database is used and every test starts empty."""


def test_accounts_list_starts_empty(client):
    """The test database has no accounts, so the list is empty."""
    response = client.get("/accounts/")
    assert response.status_code == 200
    assert response.json() == []


def test_created_account_is_rolled_back(client):
    """An account created in one test exists during that test only."""
    payload = {
        "account_name": "SMOKE BANK",
        "account_type": "Savings",
        "is_primary": True,
        "is_salary_account": True,
    }
    created = client.post("/accounts/", json=payload)
    assert created.status_code == 201

    listed = client.get("/accounts/")
    assert len(listed.json()) == 1


def test_previous_test_left_nothing_behind(client):
    """Runs after the create test; the rollback means the list is empty again."""
    assert client.get("/accounts/").json() == []
