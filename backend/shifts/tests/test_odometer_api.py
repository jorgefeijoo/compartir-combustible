"""RF-5 / RF-6 — API de km de salida y vuelta, y fotos privadas (RNF-5)."""
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from conftest import make_photo

SHIFTS = "/api/v1/shifts"


def departure(client, shift, km=81230, photo="make"):
    data = {"km": km} if km is not None else {}
    if photo is not None:
        data["photo"] = make_photo() if photo == "make" else photo
    return client.post(f"{SHIFTS}/{shift.id}/departure", data, format="multipart")


def return_(client, shift, km=81350):
    return client.post(f"{SHIFTS}/{shift.id}/return", {"km": km, "photo": make_photo()}, format="multipart")


# --- RF-5 --------------------------------------------------------------------------------------


def test_ca_5_1_departure_is_registered(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = departure(ana_client, shift)

    assert response.status_code == 200
    assert response.data["status"] == "in_progress"
    assert response.data["departure"] == {"km": 81230, "photo_url": f"{SHIFTS}/{shift.id}/photos/start"}
    assert response.data["editable"] is False
    assert response.data["warnings"] == []


def test_ca_5_1_departure_without_photo_is_400(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = departure(ana_client, shift, photo=None)

    assert response.status_code == 400
    assert response.data["fields"]["photo"] == ["La foto es obligatoria."]


def test_ca_5_1_departure_without_km_is_400(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = departure(ana_client, shift, km=None)

    assert response.status_code == 400
    assert response.data["fields"]["km"] == ["Los km son obligatorios."]


def test_ca_5_1_a_photo_over_10_mb_is_413(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")
    huge = SimpleUploadedFile("enorme.jpg", b"\xff" * (10 * 1024 * 1024 + 1), content_type="image/jpeg")

    response = departure(ana_client, shift, photo=huge)

    assert response.status_code == 413
    assert response.data["code"] == "PHOTO_TOO_LARGE"


def test_ca_5_2_a_km_gap_is_saved_with_a_warning(ana_client, ana, luis, shift_of) -> None:
    shift_of(luis, "2027-01-09 08:00", "2027-01-09 14:00", start_km=81100, end_km=81200)
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = departure(ana_client, shift, km=81230)

    assert response.status_code == 200
    assert [w["code"] for w in response.data["warnings"]] == ["KM_GAP"]
    assert "diferencia de 30 km" in response.data["warnings"][0]["message"]
    assert response.data["departure"]["km"] == 81230


def test_ca_5_3_the_other_person_cannot_register_my_departure(luis_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = departure(luis_client, shift)

    assert response.status_code == 403
    assert response.data["code"] == "NOT_SHIFT_OWNER"


def test_departure_twice_is_409(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100)

    response = departure(ana_client, shift)

    assert response.status_code == 409
    assert response.data["code"] == "ALREADY_DEPARTED"


# --- RF-6 --------------------------------------------------------------------------------------


def test_ca_6_3_return_is_registered_with_the_distance(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")
    departure(ana_client, shift, km=81230)

    response = return_(ana_client, shift, km=81350)

    assert response.status_code == 200
    assert response.data["status"] == "completed"
    assert response.data["return"] == {"km": 81350, "photo_url": f"{SHIFTS}/{shift.id}/photos/end"}
    assert response.data["distance_km"] == 120


def test_ca_6_2_return_below_departure_is_400(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=81230)

    response = return_(ana_client, shift, km=81000)

    assert response.status_code == 400
    assert response.data["code"] == "KM_BELOW_START"
    assert response.data["message"] == "Los km de vuelta no pueden ser menores que los de salida"


def test_return_before_departure_is_409(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    response = return_(ana_client, shift)

    assert response.status_code == 409
    assert response.data["code"] == "NOT_DEPARTED"


def test_odometer_on_unknown_shift_is_404(ana_client, db) -> None:
    response = ana_client.post(f"{SHIFTS}/999999/departure", {"km": 1, "photo": make_photo()}, format="multipart")

    assert response.status_code == 404


# --- RNF-5: photos are private ----------------------------------------------------------------


def test_photos_are_served_to_the_car_members(ana_client, luis_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")
    url = departure(ana_client, shift).data["departure"]["photo_url"]

    for client in (ana_client, luis_client):
        response = client.get(url)
        assert response.status_code == 200
        assert response["Content-Type"] == "image/jpeg"
        assert b"".join(response.streaming_content)[:2] == b"\xff\xd8"  # JPEG magic number


def test_photos_are_not_served_without_session_or_to_outsiders(ana_client, anon_client, outsider, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")
    url = departure(ana_client, shift).data["departure"]["photo_url"]
    outsider_client = APIClient()
    outsider_client.force_login(outsider)

    assert anon_client.get(url).status_code == 401
    assert outsider_client.get(url).status_code == 403


def test_a_missing_photo_is_404(ana_client, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    assert ana_client.get(f"{SHIFTS}/{shift.id}/photos/start").status_code == 404
    assert ana_client.get(f"{SHIFTS}/{shift.id}/photos/other").status_code == 404
