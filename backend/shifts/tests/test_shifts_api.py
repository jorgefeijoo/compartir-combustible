"""RF-1, RF-2, RF-3 — API de turnos."""
from shifts.models import Shift

SHIFTS = "/api/v1/shifts"


def detail(shift: Shift) -> str:
    return f"{SHIFTS}/{shift.id}"


# --- RF-2: create ------------------------------------------------------------------------------


def test_ca_2_1_post_creates_an_own_confirmed_shift(ana_client, ana) -> None:
    response = ana_client.post(SHIFTS, {"start": "2027-01-10T08:00", "end": "2027-01-10T14:00"}, format="json")

    assert response.status_code == 201
    assert response.data["owner"] == {"id": ana.id, "name": "Ana"}
    assert response.data["start"] == "2027-01-10T08:00:00+01:00"
    assert response.data["end"] == "2027-01-10T14:00:00+01:00"
    assert response.data["status"] == "scheduled"
    assert response.data["editable"] is True
    assert Shift.objects.get().owner == ana


def test_ca_2_1_owner_can_be_sent_explicitly(ana_client, ana) -> None:
    response = ana_client.post(
        SHIFTS, {"owner": ana.id, "start": "2027-01-10T08:00", "end": "2027-01-10T14:00"}, format="json"
    )

    assert response.status_code == 201


def test_ca_2_2_post_with_end_before_start_is_400(ana_client) -> None:
    response = ana_client.post(SHIFTS, {"start": "2027-01-10T08:00", "end": "2027-01-10T07:00"}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "INVALID_RANGE"
    assert response.data["message"] == "La hora de fin debe ser posterior a la de inicio"


def test_ca_2_3_post_overlapping_is_409_naming_the_other_shift(ana_client, luis, shift_of) -> None:
    shift_of(luis, "2027-01-10 10:00", "2027-01-10 12:00")

    response = ana_client.post(SHIFTS, {"start": "2027-01-10T11:00", "end": "2027-01-10T13:00"}, format="json")

    assert response.status_code == 409
    assert response.data["code"] == "SHIFT_OVERLAP"
    assert response.data["message"] == "Se solapa con el turno de Luis el 10/01/2027 de 10:00 a 12:00."


def test_ca_2_4_post_contiguous_is_201(ana_client, luis, shift_of) -> None:
    shift_of(luis, "2027-01-10 10:00", "2027-01-10 12:00")

    response = ana_client.post(SHIFTS, {"start": "2027-01-10T12:00", "end": "2027-01-10T13:00"}, format="json")

    assert response.status_code == 201


def test_post_requires_start_and_end(ana_client) -> None:
    response = ana_client.post(SHIFTS, {}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "VALIDATION_ERROR"
    assert set(response.data["fields"]) == {"start", "end"}


def test_post_owner_must_be_one_of_the_car_members(ana_client, outsider) -> None:
    response = ana_client.post(
        SHIFTS, {"owner": outsider.id, "start": "2027-01-10T08:00", "end": "2027-01-10T14:00"}, format="json"
    )

    assert response.status_code == 400
    assert "owner" in response.data["fields"]


# --- RF-1: calendar ----------------------------------------------------------------------------


def test_ca_1_1_list_identifies_owner_and_status(ana_client, ana, luis, shift_of) -> None:
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")
    shift_of(luis, "2027-01-10 10:00", "2027-01-10 12:00", start_km=100)
    shift_of(ana, "2027-01-10 12:00", "2027-01-10 14:00", start_km=100, end_km=130)

    response = ana_client.get(SHIFTS)

    assert response.status_code == 200
    assert [(s["owner"]["name"], s["status"]) for s in response.data] == [
        ("Ana", "scheduled"),
        ("Luis", "in_progress"),
        ("Ana", "completed"),
    ]
    assert all(s["pending_request_id"] is None for s in response.data)
    assert response.data[2]["distance_km"] == 30
    assert response.data[2]["editable"] is False


def test_ca_1_2_list_is_ordered_by_start_time(ana_client, ana, luis, shift_of) -> None:
    shift_of(ana, "2027-01-10 16:00", "2027-01-10 18:00")
    shift_of(luis, "2027-01-10 08:00", "2027-01-10 09:00")
    shift_of(ana, "2027-01-10 12:00", "2027-01-10 13:00")

    response = ana_client.get(SHIFTS, {"from": "2027-01-10", "to": "2027-01-10"})

    assert [s["start"][11:16] for s in response.data] == ["08:00", "12:00", "16:00"]


def test_ca_1_2_list_filters_by_day_including_shifts_crossing_midnight(ana_client, ana, shift_of) -> None:
    shift_of(ana, "2027-01-09 22:00", "2027-01-10 02:00")
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 09:00")
    shift_of(ana, "2027-01-11 00:00", "2027-01-11 01:00")
    shift_of(ana, "2027-01-08 08:00", "2027-01-08 09:00")

    response = ana_client.get(SHIFTS, {"from": "2027-01-10", "to": "2027-01-10"})

    assert [s["start"][:16] for s in response.data] == ["2027-01-09T22:00", "2027-01-10T08:00"]


def test_list_rejects_invalid_dates(ana_client) -> None:
    response = ana_client.get(SHIFTS, {"from": "10/01/2027", "to": "2027-01-10"})

    assert response.status_code == 400
    assert "from" in response.data["fields"]


def test_get_one_shift(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")

    response = ana_client.get(detail(shift))

    assert response.status_code == 200
    assert response.data["id"] == shift.id
    assert response.data["departure"] is None and response.data["return"] is None


def test_unknown_shift_is_404(ana_client, db) -> None:
    response = ana_client.get(f"{SHIFTS}/999999")

    assert response.status_code == 404
    assert response.data["code"] == "NOT_FOUND"


# --- RF-3: modify / delete own shifts ----------------------------------------------------------


def test_ca_3_1_patch_own_shift_is_200(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")

    response = ana_client.patch(detail(shift), {"end": "2027-01-10T11:00"}, format="json")

    assert response.status_code == 200
    assert response.data["end"] == "2027-01-10T11:00:00+01:00"


def test_ca_3_2_patch_overlapping_is_409(ana_client, ana, luis, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")
    shift_of(luis, "2027-01-10 10:00", "2027-01-10 12:00")

    response = ana_client.patch(detail(shift), {"end": "2027-01-10T11:00"}, format="json")

    assert response.status_code == 409
    assert response.data["code"] == "SHIFT_OVERLAP"


def test_ca_3_2_patch_with_invalid_range_is_400(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")

    response = ana_client.patch(detail(shift), {"start": "2027-01-10T10:30"}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "INVALID_RANGE"


def test_ca_3_1_patch_a_shift_with_km_is_409(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00", start_km=100)

    response = ana_client.patch(detail(shift), {"end": "2027-01-10T11:00"}, format="json")

    assert response.status_code == 409
    assert response.data["code"] == "SHIFT_HAS_KM"


def test_ca_3_1_delete_own_shift_is_204(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00")

    response = ana_client.delete(detail(shift))

    assert response.status_code == 204
    assert not Shift.objects.exists()


def test_ca_3_1_delete_a_shift_with_km_is_409(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 10:00", start_km=100)

    response = ana_client.delete(detail(shift))

    assert response.status_code == 409
    assert response.data["code"] == "SHIFT_HAS_KM"


# --- RF-11 on this resource --------------------------------------------------------------------


def test_ca_11_1_shifts_require_a_session(anon_client, db) -> None:
    assert anon_client.get(SHIFTS).status_code == 401


def test_ca_11_2_shifts_are_hidden_from_outsiders(outsider) -> None:
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_login(outsider)

    assert client.get(SHIFTS).status_code == 403
