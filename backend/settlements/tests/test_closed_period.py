"""RF-10 (CA-10.3) — Un periodo saldado no se puede modificar."""
from decimal import Decimal

import pytest

from common.errors import DomainError
from conftest import at, make_photo
from fuel import services as fuel_services
from settlements.services.closing import settle_accounts
from shifts.services import approvals, odometer, scheduling

CLOSED_MESSAGE = "Este periodo ya está saldado y no se puede modificar."


@pytest.fixture
def settled(ana, luis, shift_of, refuel_of):
    """A completed shift of Ana and a refuel of Luis, already settled."""
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1000, end_km=1100)
    refuel = refuel_of(luis, amount="20.00")
    settle_accounts(ana, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=2000)
    shift.refresh_from_db()
    refuel.refresh_from_db()
    return shift, refuel


def assert_closed(call) -> None:
    with pytest.raises(DomainError) as error:
        call()
    assert (error.value.code, error.value.status, error.value.message) == ("PERIOD_CLOSED", 409, CLOSED_MESSAGE)


def test_ca_10_3_a_settled_shift_cannot_be_modified_or_deleted(settled, ana) -> None:
    shift, _ = settled

    assert_closed(lambda: scheduling.update_own_shift(ana, shift, end=at("2027-01-10 15:00")))
    assert_closed(lambda: scheduling.delete_own_shift(ana, shift))


def test_ca_10_3_the_km_of_a_settled_shift_cannot_change(settled, ana) -> None:
    shift, _ = settled

    assert_closed(lambda: odometer.register_departure(ana, shift, 1000, make_photo()))
    assert_closed(lambda: odometer.register_return(ana, shift, 1200, make_photo()))


def test_ca_10_3_no_change_can_be_proposed_on_a_settled_shift(settled, luis) -> None:
    shift, _ = settled

    assert_closed(lambda: approvals.propose_update(luis, shift, end=at("2027-01-10 15:00")))
    assert_closed(lambda: approvals.propose_delete(luis, shift))


def test_ca_10_3_a_settled_refuel_cannot_be_edited_or_deleted(settled, ana) -> None:
    _, refuel = settled

    assert_closed(lambda: fuel_services.update_refuel(ana, refuel, amount=Decimal("1.00")))
    assert_closed(lambda: fuel_services.delete_refuel(ana, refuel))


def test_ca_10_3_the_api_answers_409_for_settled_records(settled, ana_client) -> None:
    shift, refuel = settled

    responses = [
        ana_client.patch(f"/api/v1/shifts/{shift.id}", {"end": "2027-01-10T15:00"}, format="json"),
        ana_client.delete(f"/api/v1/shifts/{shift.id}"),
        ana_client.patch(f"/api/v1/refuels/{refuel.id}", {"amount": "1.00"}, format="json"),
        ana_client.delete(f"/api/v1/refuels/{refuel.id}"),
    ]

    assert [(r.status_code, r.data["code"]) for r in responses] == [(409, "PERIOD_CLOSED")] * 4
    assert ana_client.get(f"/api/v1/shifts/{shift.id}").data["editable"] is False


def test_ca_10_3_settled_refuels_leave_the_open_period_list(settled, ana_client, ana, refuel_of) -> None:
    new = refuel_of(ana, "2027-01-20")

    assert [r["id"] for r in ana_client.get("/api/v1/refuels").data] == [new.id]
