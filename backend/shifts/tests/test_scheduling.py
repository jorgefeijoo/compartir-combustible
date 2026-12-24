"""RF-2 / RF-3 — Crear, modificar y eliminar turnos propios (servicio)."""
import pytest

from common.errors import DomainError
from conftest import at
from shifts.models import Shift
from shifts.services import scheduling


def test_ca_2_1_own_shift_is_saved_as_confirmed(ana) -> None:
    shift = scheduling.create_own_shift(ana, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    assert Shift.objects.get() == shift
    assert shift.owner == ana
    assert shift.status == "scheduled"


@pytest.mark.parametrize("end", ["2027-01-10 07:59", "2027-01-10 08:00"])
def test_ca_2_2_end_must_be_after_start(ana, end) -> None:
    with pytest.raises(DomainError) as error:
        scheduling.create_own_shift(ana, at("2027-01-10 08:00"), at(end))

    assert error.value.code == "INVALID_RANGE"
    assert error.value.status == 400
    assert error.value.message == "La hora de fin debe ser posterior a la de inicio"
    assert Shift.objects.count() == 0


def test_ca_2_3_one_minute_of_overlap_is_rejected_naming_the_other_shift(ana, luis) -> None:
    scheduling.create_own_shift(luis, at("2027-01-10 10:00"), at("2027-01-10 12:00"))

    with pytest.raises(DomainError) as error:
        scheduling.create_own_shift(ana, at("2027-01-10 11:59"), at("2027-01-10 14:00"))

    assert error.value.code == "SHIFT_OVERLAP"
    assert error.value.status == 409
    assert error.value.message == "Se solapa con el turno de Luis el 10/01/2027 de 10:00 a 12:00."
    assert Shift.objects.count() == 1


def test_ca_2_3_overlap_with_a_shift_that_crosses_midnight_names_both_days(ana, luis) -> None:
    scheduling.create_own_shift(luis, at("2027-01-10 22:00"), at("2027-01-11 02:00"))

    with pytest.raises(DomainError) as error:
        scheduling.create_own_shift(ana, at("2027-01-11 01:00"), at("2027-01-11 03:00"))

    assert error.value.message == "Se solapa con el turno de Luis del 10/01/2027 22:00 al 11/01/2027 02:00."


def test_ca_2_4_contiguous_shifts_are_allowed(ana, luis) -> None:
    scheduling.create_own_shift(luis, at("2027-01-10 10:00"), at("2027-01-10 12:00"))
    scheduling.create_own_shift(ana, at("2027-01-10 12:00"), at("2027-01-10 14:00"))
    scheduling.create_own_shift(ana, at("2027-01-10 08:00"), at("2027-01-10 10:00"))

    assert Shift.objects.count() == 3


def test_a_shift_can_cross_midnight(ana) -> None:
    shift = scheduling.create_own_shift(ana, at("2027-01-10 22:00"), at("2027-01-11 02:00"))

    assert shift.pk is not None


def test_ca_2_3_concurrent_creation_is_stopped_by_the_database(ana, luis, monkeypatch) -> None:
    """Two people saving at once: the pre-check of the second one does not see the first."""
    scheduling.create_own_shift(luis, at("2027-01-10 10:00"), at("2027-01-10 12:00"))
    real_find = scheduling.find_overlap
    calls = {"n": 0}

    def find_overlap_missing_the_first_call(*args, **kwargs):
        calls["n"] += 1
        return None if calls["n"] == 1 else real_find(*args, **kwargs)

    monkeypatch.setattr(scheduling, "find_overlap", find_overlap_missing_the_first_call)

    with pytest.raises(DomainError) as error:
        scheduling.create_own_shift(ana, at("2027-01-10 11:00"), at("2027-01-10 13:00"))

    assert error.value.code == "SHIFT_OVERLAP"
    assert "Luis" in error.value.message
    assert Shift.objects.count() == 1


# --- RF-3: modify / delete own shifts -------------------------------------------------------


@pytest.fixture
def morning(ana) -> Shift:
    return scheduling.create_own_shift(ana, at("2027-01-10 08:00"), at("2027-01-10 14:00"))


def test_ca_3_1_owner_updates_own_shift_without_approval(ana, morning) -> None:
    scheduling.update_own_shift(ana, morning, start=at("2027-01-10 09:00"), end=at("2027-01-10 15:00"))

    morning.refresh_from_db()
    assert (morning.start, morning.end) == (at("2027-01-10 09:00"), at("2027-01-10 15:00"))


def test_ca_3_1_update_keeps_the_fields_not_sent(ana, morning) -> None:
    scheduling.update_own_shift(ana, morning, end=at("2027-01-10 16:00"))

    morning.refresh_from_db()
    assert (morning.start, morning.end) == (at("2027-01-10 08:00"), at("2027-01-10 16:00"))


def test_ca_3_1_owner_deletes_own_shift_without_approval(ana, morning) -> None:
    scheduling.delete_own_shift(ana, morning)

    assert Shift.objects.count() == 0


def test_ca_3_1_a_shift_with_km_cannot_be_modified(ana, morning) -> None:
    morning.start_km = 81230
    morning.save()

    with pytest.raises(DomainError) as error:
        scheduling.update_own_shift(ana, morning, end=at("2027-01-10 16:00"))

    assert (error.value.code, error.value.status) == ("SHIFT_HAS_KM", 409)
    assert error.value.message == "El turno ya tiene km registrados y no se puede modificar."


def test_ca_3_1_a_shift_with_km_cannot_be_deleted(ana, morning) -> None:
    morning.start_km = 81230
    morning.save()

    with pytest.raises(DomainError) as error:
        scheduling.delete_own_shift(ana, morning)

    assert error.value.code == "SHIFT_HAS_KM"
    assert error.value.message == "El turno ya tiene km registrados y no se puede eliminar."
    assert Shift.objects.count() == 1


def test_ca_3_2_update_validates_the_range(ana, morning) -> None:
    with pytest.raises(DomainError) as error:
        scheduling.update_own_shift(ana, morning, end=at("2027-01-10 07:00"))

    assert error.value.code == "INVALID_RANGE"


def test_ca_3_2_update_validates_overlaps(ana, luis, morning) -> None:
    scheduling.create_own_shift(luis, at("2027-01-10 16:00"), at("2027-01-10 18:00"))

    with pytest.raises(DomainError) as error:
        scheduling.update_own_shift(ana, morning, end=at("2027-01-10 17:00"))

    assert error.value.code == "SHIFT_OVERLAP"
    morning.refresh_from_db()
    assert morning.end == at("2027-01-10 14:00")


def test_ca_3_2_a_shift_does_not_overlap_with_itself(ana, morning) -> None:
    scheduling.update_own_shift(ana, morning, start=at("2027-01-10 07:00"), end=at("2027-01-10 13:00"))

    morning.refresh_from_db()
    assert morning.start == at("2027-01-10 07:00")


def test_only_the_owner_can_use_the_own_shift_operations(luis, morning) -> None:
    with pytest.raises(DomainError) as error:
        scheduling.update_own_shift(luis, morning, end=at("2027-01-10 15:00"))
    assert (error.value.code, error.value.status) == ("NOT_SHIFT_OWNER", 403)

    with pytest.raises(DomainError):
        scheduling.delete_own_shift(luis, morning)
