"""RF-8 / RF-9 — GET /summary."""
SUMMARY = "/api/v1/summary"


def test_ca_9_1_summary_has_the_structure_of_the_plan(ana_client, ana, luis, shift_of, refuel_of) -> None:
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1000, end_km=1320)
    shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00", start_km=1320, end_km=1550)
    refuel_of(luis, amount="52.30", liters="34.10")

    response = ana_client.get(SUMMARY)

    assert response.status_code == 200
    a, b = str(ana.id), str(luis.id)
    assert response.json() == {
        "period_start": None,
        "members": [{"id": ana.id, "name": "Ana"}, {"id": luis.id, "name": "Luis"}],
        "total_amount": "52.30",
        "total_liters": "34.10",
        "total_km": 550,
        "consumption_l_100km": "6.2",
        "km_by_user": {a: 320, b: 230},
        "paid_by_user": {a: "0.00", b: "52.30"},
        "share_by_user": {a: "30.43", b: "21.87"},
        "balance": {"debtor": ana.id, "creditor": luis.id, "amount": "30.43", "text": "Ana debe 30,43 € a Luis"},
    }


def test_ca_8_2_summary_without_km_has_no_consumption(ana_client, ana, luis, refuel_of) -> None:
    refuel_of(ana, amount="1234.56", liters="30")

    data = ana_client.get(SUMMARY).json()

    assert data["consumption_l_100km"] is None
    assert data["balance"]["text"] == "Luis debe 617,28 € a Ana"


def test_ca_9_1_an_empty_period_has_no_debts(ana_client, ana, luis) -> None:
    data = ana_client.get(SUMMARY).json()

    assert data["total_amount"] == "0.00"
    assert data["balance"] == {"debtor": None, "creditor": None, "amount": "0.00", "text": "No hay deudas pendientes."}


def test_ca_11_1_summary_requires_a_session(anon_client, db) -> None:
    assert anon_client.get(SUMMARY).status_code == 401
