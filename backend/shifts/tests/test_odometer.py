"""RF-5 / RF-6 — Registro de km de salida y de vuelta (servicio)."""
import pytest

from common.errors import DomainError
from conftest import make_photo
from shifts.serializers import OdometerSerializer
from shifts.services import odometer


# --- CA-5.1: km and photo are both required ---------------------------------------------------


def test_ca_5_1_departure_saves_the_km_and_the_photo(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    shift, warnings = odometer.register_departure(ana, shift, 81230, make_photo())

    shift.refresh_from_db()
    assert shift.start_km == 81230
    assert shift.start_photo.name.startswith("odometer/")
    assert shift.status == "in_progress"
    assert warnings == []


@pytest.mark.parametrize(
    ("data", "field", "message"),
    [
        ({"km": 81230}, "photo", "La foto es obligatoria."),
        ({"photo": "make"}, "km", "Los km son obligatorios."),
        ({"km": -1, "photo": "make"}, "km", "Los km no pueden ser negativos."),
        ({"km": "abc", "photo": "make"}, "km", "Los km deben ser un número entero."),
    ],
)
def test_ca_5_1_km_and_photo_are_validated(data, field, message) -> None:
    if data.get("photo") == "make":
        data["photo"] = make_photo()

    serializer = OdometerSerializer(data=data)

    assert not serializer.is_valid()
    assert serializer.errors[field] == [message]


# --- CA-5.2: warn about a gap, but save anyway ------------------------------------------------


def test_ca_5_2_a_gap_with_the_last_return_warns_but_saves(ana, luis, shift_of) -> None:
    shift_of(luis, "2027-01-09 08:00", "2027-01-09 14:00", start_km=81100, end_km=81230)
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    shift, warnings = odometer.register_departure(ana, shift, 81250, make_photo())

    assert warnings == [
        {
            "code": "KM_GAP",
            "message": "Los km de salida (81.250) no coinciden con los de la última vuelta registrada "
            "(81.230): diferencia de 20 km.",
        }
    ]
    shift.refresh_from_db()
    assert shift.start_km == 81250


def test_ca_5_2_matching_km_do_not_warn(ana, luis, shift_of) -> None:
    shift_of(luis, "2027-01-09 08:00", "2027-01-09 14:00", start_km=81100, end_km=81230)
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    _, warnings = odometer.register_departure(ana, shift, 81230, make_photo())

    assert warnings == []


def test_ca_5_2_the_first_departure_ever_does_not_warn(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    _, warnings = odometer.register_departure(ana, shift, 5, make_photo())

    assert warnings == []


def test_ca_5_2_compares_with_the_last_completed_shift_before_this_one(ana, luis, shift_of) -> None:
    shift_of(luis, "2027-01-08 08:00", "2027-01-08 14:00", start_km=81000, end_km=81100)  # older
    shift_of(luis, "2027-01-09 08:00", "2027-01-09 14:00", start_km=81100, end_km=81230)  # last completed
    shift_of(luis, "2027-01-09 16:00", "2027-01-09 18:00", start_km=81230)  # never returned
    shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00", start_km=90000, end_km=90100)  # later
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    _, warnings = odometer.register_departure(ana, shift, 81200, make_photo())

    assert "(81.230): diferencia de -30 km." in warnings[0]["message"]


# --- CA-5.3: only the owner -------------------------------------------------------------------


def test_ca_5_3_only_the_owner_registers_the_departure(luis, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    with pytest.raises(DomainError) as error:
        odometer.register_departure(luis, shift, 81230, make_photo())

    assert (error.value.code, error.value.status) == ("NOT_SHIFT_OWNER", 403)
    shift.refresh_from_db()
    assert shift.start_km is None


def test_the_departure_cannot_be_registered_twice(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100)

    with pytest.raises(DomainError) as error:
        odometer.register_departure(ana, shift, 120, make_photo())

    assert (error.value.code, error.value.status) == ("ALREADY_DEPARTED", 409)


# --- RF-6: return -----------------------------------------------------------------------------


def test_ca_6_1_return_saves_the_km_and_the_photo(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=81230)

    odometer.register_return(ana, shift, 81350, make_photo())

    shift.refresh_from_db()
    assert shift.end_km == 81350
    assert shift.end_photo.name.startswith("odometer/")
    assert shift.status == "completed"


def test_ca_6_1_the_return_also_needs_km_and_photo() -> None:
    serializer = OdometerSerializer(data={"km": 81350})

    assert not serializer.is_valid()
    assert serializer.errors["photo"] == ["La foto es obligatoria."]


def test_ca_6_2_return_km_below_the_departure_are_rejected(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=81230)

    with pytest.raises(DomainError) as error:
        odometer.register_return(ana, shift, 81229, make_photo())

    assert (error.value.code, error.value.status) == ("KM_BELOW_START", 400)
    assert error.value.message == "Los km de vuelta no pueden ser menores que los de salida"
    shift.refresh_from_db()
    assert shift.end_km is None


def test_ca_6_2_returning_with_the_same_km_is_allowed(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=81230)

    shift = odometer.register_return(ana, shift, 81230, make_photo())

    assert shift.distance_km == 0


def test_ca_6_3_the_distance_is_computed_on_return(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=81230)

    shift = odometer.register_return(ana, shift, 81350, make_photo())

    assert shift.distance_km == 120


def test_the_return_needs_a_departure_first(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    with pytest.raises(DomainError) as error:
        odometer.register_return(ana, shift, 81350, make_photo())

    assert (error.value.code, error.value.status) == ("NOT_DEPARTED", 409)


def test_the_return_cannot_be_registered_twice(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100, end_km=150)

    with pytest.raises(DomainError) as error:
        odometer.register_return(ana, shift, 160, make_photo())

    assert (error.value.code, error.value.status) == ("ALREADY_RETURNED", 409)


def test_ca_5_3_only_the_owner_registers_the_return(luis, ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100)

    with pytest.raises(DomainError) as error:
        odometer.register_return(luis, shift, 150, make_photo())

    assert error.value.code == "NOT_SHIFT_OWNER"


def test_ca_6_2_the_database_rejects_return_km_below_departure_km(ana, shift_of) -> None:
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100, end_km=99)
    with pytest.raises(IntegrityError), transaction.atomic():
        shift_of(ana, "2027-01-11 08:00", "2027-01-11 14:00", end_km=99)
