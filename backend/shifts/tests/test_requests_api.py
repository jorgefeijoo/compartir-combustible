"""RF-4 (y RF-1) — API de cambios pendientes de aprobación."""
from conftest import at
from shifts.models import Shift, ShiftChangeRequest

SHIFTS = "/api/v1/shifts"
REQUESTS = "/api/v1/shift-requests"


def act(client, request_id: int, verb: str):
    return client.post(f"{REQUESTS}/{request_id}/{verb}")


# --- CA-4.1 / CA-4.2: 202 for the other person's shifts ---------------------------------------


def test_ca_4_1_creating_for_the_other_person_is_202_pending(ana_client, ana, luis) -> None:
    response = ana_client.post(
        SHIFTS, {"owner": luis.id, "start": "2027-01-10T08:00", "end": "2027-01-10T14:00"}, format="json"
    )

    assert response.status_code == 202
    assert response.data["action"] == "create"
    assert response.data["status"] == "pending"
    assert response.data["requested_by"] == {"id": ana.id, "name": "Ana"}
    assert response.data["target_owner"] == {"id": luis.id, "name": "Luis"}
    assert response.data["proposed_start"] == "2027-01-10T08:00:00+01:00"
    assert not Shift.objects.exists()


def test_ca_4_2_modifying_the_other_persons_shift_is_202_and_keeps_it(ana_client, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    response = ana_client.patch(f"{SHIFTS}/{shift.id}", {"end": "2027-01-10T16:00"}, format="json")

    assert response.status_code == 202
    assert response.data["action"] == "update"
    assert response.data["shift_id"] == shift.id
    assert response.data["current_end"] == "2027-01-10T14:00:00+01:00"
    assert response.data["proposed_end"] == "2027-01-10T16:00:00+01:00"
    shift.refresh_from_db()
    assert shift.end == at("2027-01-10 14:00")


def test_ca_4_2_deleting_the_other_persons_shift_is_202_and_keeps_it(ana_client, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    response = ana_client.delete(f"{SHIFTS}/{shift.id}")

    assert response.status_code == 202
    assert response.data["action"] == "delete"
    assert Shift.objects.filter(pk=shift.pk).exists()


def test_ca_4_1_an_impossible_proposal_is_409(ana_client, ana, luis, shift_of) -> None:
    shift_of(ana, "2027-01-10 10:00", "2027-01-10 12:00")

    response = ana_client.post(
        SHIFTS, {"owner": luis.id, "start": "2027-01-10T11:00", "end": "2027-01-10T13:00"}, format="json"
    )

    assert response.status_code == 409
    assert response.data["code"] == "SHIFT_OVERLAP"


# --- CA-4.1: the other person is notified inside the app -------------------------------------


def test_ca_4_1_the_affected_person_sees_the_pending_request(ana_client, luis_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")

    for_luis = luis_client.get(REQUESTS, {"status": "pending", "for": "me"})
    for_ana = ana_client.get(REQUESTS, {"status": "pending", "for": "me"})
    by_ana = ana_client.get(REQUESTS, {"status": "pending", "by": "me"})

    assert [r["id"] for r in for_luis.data] == [request.id]
    assert for_ana.data == []
    assert [r["id"] for r in by_ana.data] == [request.id]


def test_resolved_requests_are_not_listed_as_pending(luis_client, ana, luis, change_request) -> None:
    change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00",
                   status=ShiftChangeRequest.Status.REJECTED)

    assert luis_client.get(REQUESTS, {"status": "pending", "for": "me"}).data == []
    assert len(luis_client.get(REQUESTS).data) == 1


def test_request_list_rejects_unknown_filters(ana_client) -> None:
    response = ana_client.get(REQUESTS, {"status": "whatever"})

    assert response.status_code == 400
    assert "status" in response.data["fields"]


def test_ca_1_1_the_calendar_marks_shifts_with_a_pending_change(ana_client, ana, luis, shift_of, change_request) -> None:
    changed = shift_of(luis, "2027-01-10 08:00", "2027-01-10 10:00")
    untouched = shift_of(luis, "2027-01-10 10:00", "2027-01-10 12:00")
    request = change_request(requested_by=ana, target_owner=luis, action="delete", shift=changed)

    data = {s["id"]: s for s in ana_client.get(SHIFTS).data}

    assert data[changed.id]["pending_request_id"] == request.id
    assert data[untouched.id]["pending_request_id"] is None


# --- CA-4.3 / CA-4.4 / CA-4.5: resolving ------------------------------------------------------


def test_ca_4_3_approving_applies_the_change(luis_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")

    response = act(luis_client, request.id, "approve")

    assert response.status_code == 200
    assert response.data["status"] == "approved"
    assert Shift.objects.get().owner == luis


def test_ca_4_3_approving_an_invalid_change_reports_the_automatic_rejection(luis_client, ana, luis, shift_of, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")
    shift_of(ana, "2027-01-10 13:00", "2027-01-10 15:00")

    response = act(luis_client, request.id, "approve")

    assert response.status_code == 200
    assert response.data["status"] == "auto_rejected"
    assert response.data["reason"] == "Se solapa con el turno de Ana el 10/01/2027 de 13:00 a 15:00."


def test_ca_4_4_rejecting_discards_the_change(luis_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")

    response = act(luis_client, request.id, "reject")

    assert response.status_code == 200
    assert response.data["status"] == "rejected"
    assert not Shift.objects.exists()


def test_ca_4_5_the_author_withdraws_the_change(ana_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")

    response = act(ana_client, request.id, "withdraw")

    assert response.status_code == 200
    assert response.data["status"] == "withdrawn"


def test_resolving_with_the_wrong_person_is_403(ana_client, luis_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")

    assert act(ana_client, request.id, "approve").data["code"] == "NOT_REQUEST_TARGET"
    assert act(ana_client, request.id, "reject").status_code == 403
    assert act(luis_client, request.id, "withdraw").data["code"] == "NOT_REQUEST_AUTHOR"


def test_resolving_twice_is_409(luis_client, ana, luis, change_request) -> None:
    request = change_request(requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00")
    act(luis_client, request.id, "reject")

    response = act(luis_client, request.id, "approve")

    assert response.status_code == 409
    assert response.data["code"] == "REQUEST_NOT_PENDING"


def test_unknown_request_is_404(luis_client, db) -> None:
    assert act(luis_client, 999999, "approve").status_code == 404
