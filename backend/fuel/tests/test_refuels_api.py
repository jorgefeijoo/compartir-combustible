"""RF-7 — API de repostajes."""
from conftest import make_photo
from fuel.models import Refuel

REFUELS = "/api/v1/refuels"


def test_ca_7_1_post_creates_a_refuel_without_ticket(ana_client, luis) -> None:
    response = ana_client.post(
        REFUELS, {"date": "2027-01-10", "amount": "52.30", "liters": "34.10", "paid_by": luis.id}, format="json"
    )

    assert response.status_code == 201
    assert response.data == {
        "id": Refuel.objects.get().id,
        "date": "2027-01-10",
        "amount": "52.30",
        "liters": "34.10",
        "paid_by": {"id": luis.id, "name": "Luis"},
        "ticket_photo_url": None,
    }


def test_ca_7_1_post_with_a_ticket_photo_keeps_it_private(ana_client, anon_client, ana) -> None:
    response = ana_client.post(
        REFUELS,
        {"date": "2027-01-10", "amount": "52.30", "liters": "34.10", "paid_by": ana.id, "ticket_photo": make_photo()},
        format="multipart",
    )

    assert response.status_code == 201
    url = response.data["ticket_photo_url"]
    assert url == f"{REFUELS}/{response.data['id']}/ticket"
    assert ana_client.get(url).status_code == 200
    assert anon_client.get(url).status_code == 401


def test_ca_7_2_post_reports_each_wrong_field(ana_client) -> None:
    response = ana_client.post(REFUELS, {"date": "2027-01-10", "amount": "0", "liters": "abc"}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "VALIDATION_ERROR"
    assert response.data["fields"] == {
        "amount": ["El importe debe ser mayor que 0."],
        "liters": ["Los litros deben ser un número."],
        "paid_by": ["Indica quién ha pagado."],
    }
    assert not Refuel.objects.exists()


def test_ca_7_3_list_shows_the_refuels_by_date(ana_client, ana, luis, refuel_of) -> None:
    later = refuel_of(ana, "2027-01-12")
    earlier = refuel_of(luis, "2027-01-05")

    response = ana_client.get(REFUELS)

    assert response.status_code == 200
    assert [r["id"] for r in response.data] == [earlier.id, later.id]


def test_ca_7_3_patch_edits_a_refuel(ana_client, ana, luis, refuel_of) -> None:
    refuel = refuel_of(ana)

    response = ana_client.patch(f"{REFUELS}/{refuel.id}", {"amount": "60.10", "paid_by": luis.id}, format="json")

    assert response.status_code == 200
    assert response.data["amount"] == "60.10"
    assert response.data["paid_by"]["id"] == luis.id


def test_ca_7_3_patch_validates_the_fields_sent(ana_client, ana, refuel_of) -> None:
    refuel = refuel_of(ana)

    response = ana_client.patch(f"{REFUELS}/{refuel.id}", {"liters": "-3"}, format="json")

    assert response.status_code == 400
    assert response.data["fields"] == {"liters": ["Los litros deben ser mayores que 0."]}


def test_ca_7_3_delete_removes_a_refuel(luis_client, ana, refuel_of) -> None:
    refuel = refuel_of(ana)

    response = luis_client.delete(f"{REFUELS}/{refuel.id}")

    assert response.status_code == 204
    assert not Refuel.objects.exists()


def test_unknown_refuel_is_404(ana_client, db) -> None:
    assert ana_client.patch(f"{REFUELS}/999999", {"amount": "1"}, format="json").status_code == 404
    assert ana_client.delete(f"{REFUELS}/999999").status_code == 404
    assert ana_client.get(f"{REFUELS}/999999/ticket").status_code == 404


def test_ca_11_1_refuels_require_a_session(anon_client, db) -> None:
    assert anon_client.get(REFUELS).status_code == 401
