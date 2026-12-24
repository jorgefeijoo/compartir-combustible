"""Shift model invariants guaranteed by the database."""
import pytest
from django.db import IntegrityError, transaction

from conftest import at
from shifts.models import Shift


def test_ca_2_2_db_rejects_end_before_start(ana) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Shift.objects.create(owner=ana, start=at("2027-01-10 10:00"), end=at("2027-01-10 09:00"))


def test_ca_2_2_db_rejects_a_shift_that_ends_when_it_starts(ana) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Shift.objects.create(owner=ana, start=at("2027-01-10 10:00"), end=at("2027-01-10 10:00"))


def test_shift_status_and_distance_are_derived_from_the_km(ana) -> None:
    shift = Shift.objects.create(owner=ana, start=at("2027-01-10 08:00"), end=at("2027-01-10 14:00"))
    assert (shift.status, shift.distance_km) == ("scheduled", None)

    shift.start_km = 81230
    assert (shift.status, shift.distance_km) == ("in_progress", None)

    shift.end_km = 81350
    assert (shift.status, shift.distance_km) == ("completed", 120)


def test_shifts_are_ordered_by_start(ana) -> None:
    late = Shift.objects.create(owner=ana, start=at("2027-01-10 16:00"), end=at("2027-01-10 18:00"))
    early = Shift.objects.create(owner=ana, start=at("2027-01-10 08:00"), end=at("2027-01-10 10:00"))

    assert list(Shift.objects.all()) == [early, late]


def test_ca_2_3_db_rejects_overlapping_shifts_of_different_people(ana, luis) -> None:
    Shift.objects.create(owner=ana, start=at("2027-01-10 08:00"), end=at("2027-01-10 14:00"))

    with pytest.raises(IntegrityError), transaction.atomic():
        Shift.objects.create(owner=luis, start=at("2027-01-10 13:59"), end=at("2027-01-10 18:00"))


def test_ca_2_3_db_rejects_a_shift_inside_another(ana) -> None:
    Shift.objects.create(owner=ana, start=at("2027-01-10 08:00"), end=at("2027-01-10 14:00"))

    with pytest.raises(IntegrityError), transaction.atomic():
        Shift.objects.create(owner=ana, start=at("2027-01-10 09:00"), end=at("2027-01-10 10:00"))


def test_ca_2_4_db_allows_contiguous_shifts(ana, luis) -> None:
    Shift.objects.create(owner=ana, start=at("2027-01-10 08:00"), end=at("2027-01-10 14:00"))
    Shift.objects.create(owner=luis, start=at("2027-01-10 14:00"), end=at("2027-01-10 18:00"))

    assert Shift.objects.count() == 2


# --- ShiftChangeRequest (RF-4) -----------------------------------------------------------------


def test_a_change_request_starts_pending(ana, luis, change_request) -> None:
    request = change_request(
        requested_by=ana, target_owner=luis, start="2027-01-10 08:00", end="2027-01-10 14:00"
    )

    assert request.status == "pending"
    assert request.created_at is not None
    assert request.resolved_at is None
    assert request.reason == ""


def test_a_create_request_needs_the_proposed_times(ana, luis, change_request) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        change_request(requested_by=ana, target_owner=luis, action="create")


def test_a_request_survives_the_deletion_of_its_shift(ana, luis, shift_of, change_request) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = change_request(requested_by=ana, target_owner=luis, action="delete", shift=shift)

    shift.delete()

    request.refresh_from_db()
    assert request.shift is None
