"""RF-10 — API de saldar cuentas e historial."""
import pytest

SETTLEMENTS = "/api/v1/settlements"


@pytest.fixture
def plan_example(ana, luis, shift_of, refuel_of):
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1000, end_km=1320)
    shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00", start_km=1320, end_km=1550)
    refuel_of(luis, amount="52.30", liters="34.10")


def confirm(client, debtor, creditor, amount: str):
    body = {"expected_balance": {"debtor": debtor, "creditor": creditor, "amount": amount}}
    return client.post(SETTLEMENTS, body, format="json")


def test_ca_10_2_settling_returns_the_closed_period(plan_example, ana_client, ana, luis) -> None:
    response = confirm(ana_client, ana.id, luis.id, "30.43")

    assert response.status_code == 201
    data = response.json()
    assert data["closed_by"] == {"id": ana.id, "name": "Ana"}
    assert data["period_start"] is None
    assert data["total_amount"] == "52.30"
    assert data["total_liters"] == "34.10"
    assert data["total_km"] == 550
    assert data["consumption_l_100km"] == "6.2"
    assert data["km_by_user"] == {str(ana.id): 320, str(luis.id): 230}
    assert data["share_by_user"] == {str(ana.id): "30.43", str(luis.id): "21.87"}
    assert data["balance"] == {"debtor": ana.id, "creditor": luis.id, "amount": "30.43", "text": "Ana debe 30,43 € a Luis"}
    assert data["members"] == [{"id": ana.id, "name": "Ana"}, {"id": luis.id, "name": "Luis"}]


def test_ca_10_2_after_settling_the_summary_is_back_to_zero(plan_example, ana_client, ana, luis) -> None:
    confirm(ana_client, ana.id, luis.id, "30.43")

    summary = ana_client.get("/api/v1/summary").json()

    assert summary["total_amount"] == "0.00"
    assert summary["balance"]["text"] == "No hay deudas pendientes."
    assert summary["period_start"] is not None


def test_ca_10_1_a_balance_that_changed_is_409(plan_example, ana_client, ana, luis) -> None:
    response = confirm(ana_client, ana.id, luis.id, "30.00")

    assert response.status_code == 409
    assert response.json()["code"] == "BALANCE_CHANGED"


def test_ca_10_2_an_empty_period_can_be_settled(ana_client, ana, luis) -> None:
    response = confirm(ana_client, None, None, "0.00")

    assert response.status_code == 201
    assert response.json()["balance"]["text"] == "No hay deudas pendientes."


def test_settling_requires_the_confirmed_balance(ana_client, ana, luis) -> None:
    response = ana_client.post(SETTLEMENTS, {}, format="json")

    assert response.status_code == 400
    assert "expected_balance" in response.json()["fields"]


def test_ca_10_2_the_history_lists_settlements_newest_first(plan_example, ana_client, luis_client, ana, luis) -> None:
    first = confirm(ana_client, ana.id, luis.id, "30.43").json()
    second = confirm(luis_client, None, None, "0.00").json()

    history = ana_client.get(SETTLEMENTS)

    assert history.status_code == 200
    assert [item["id"] for item in history.json()] == [second["id"], first["id"]]
    assert history.json()[0]["period_start"] == first["period_end"]


def test_ca_10_2_one_settlement_can_be_read(plan_example, ana_client, ana, luis) -> None:
    created = confirm(ana_client, ana.id, luis.id, "30.43").json()

    response = ana_client.get(f"{SETTLEMENTS}/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_unknown_settlement_is_404(ana_client, db) -> None:
    assert ana_client.get(f"{SETTLEMENTS}/999999").status_code == 404


def test_ca_11_1_settlements_require_a_session(anon_client, db) -> None:
    assert anon_client.get(SETTLEMENTS).status_code == 401
    assert anon_client.post(SETTLEMENTS, {}, format="json").status_code == 401
