"""RF-4 — Cambios en turnos de la otra persona, con aprobación (servicio)."""
import pytest

from common.errors import DomainError
from conftest import at
from shifts.models import Shift, ShiftChangeRequest
from shifts.services import approvals

PENDING = ShiftChangeRequest.Status.PENDING


# --- CA-4.1 / CA-4.2: proposing ---------------------------------------------------------------


def test_ca_4_1_creating_a_shift_for_the_other_person_is_left_pending(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    assert request.status == PENDING
    assert (request.action, request.requested_by, request.target_owner) == ("create", ana, luis)
    assert (request.proposed_start, request.proposed_end) == (at("2027-01-10 08:00"), at("2027-01-10 14:00"))


def test_ca_4_2_a_pending_creation_does_not_create_the_shift(ana, luis) -> None:
    approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    assert not Shift.objects.exists()


def test_ca_4_1_modifying_the_other_persons_shift_is_left_pending(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    request = approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))

    assert (request.action, request.status, request.shift) == ("update", PENDING, shift)
    assert request.target_owner == luis
    assert (request.proposed_start, request.proposed_end) == (at("2027-01-10 08:00"), at("2027-01-10 16:00"))


def test_ca_4_2_a_pending_modification_keeps_the_current_shift(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    approvals.propose_update(ana, shift, start=at("2027-01-10 09:00"), end=at("2027-01-10 16:00"))

    shift.refresh_from_db()
    assert (shift.start, shift.end) == (at("2027-01-10 08:00"), at("2027-01-10 14:00"))


def test_ca_4_1_deleting_the_other_persons_shift_is_left_pending(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    request = approvals.propose_delete(ana, shift)

    assert (request.action, request.status, request.shift, request.target_owner) == ("delete", PENDING, shift, luis)


def test_ca_4_2_a_pending_deletion_keeps_the_shift(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")

    approvals.propose_delete(ana, shift)

    assert Shift.objects.filter(pk=shift.pk).exists()


def test_ca_4_1_proposals_are_validated_like_own_changes(ana, luis, shift_of) -> None:
    shift_of(ana, "2027-01-10 10:00", "2027-01-10 12:00")

    with pytest.raises(DomainError) as overlap:
        approvals.propose_create(ana, luis, at("2027-01-10 11:00"), at("2027-01-10 13:00"))
    with pytest.raises(DomainError) as invalid:
        approvals.propose_create(ana, luis, at("2027-01-10 15:00"), at("2027-01-10 14:00"))

    assert overlap.value.code == "SHIFT_OVERLAP"
    assert invalid.value.code == "INVALID_RANGE"
    assert not ShiftChangeRequest.objects.exists()


def test_ca_4_1_shifts_with_km_cannot_be_changed_by_proposal_either(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100)

    with pytest.raises(DomainError) as update:
        approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))
    with pytest.raises(DomainError) as delete:
        approvals.propose_delete(ana, shift)

    assert update.value.code == delete.value.code == "SHIFT_HAS_KM"


def test_own_shifts_do_not_need_proposals(ana, shift_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")

    with pytest.raises(DomainError) as error:
        approvals.propose_delete(ana, shift)

    assert error.value.code == "OWN_SHIFT"


# --- CA-4.3 / CA-4.4: approving and rejecting -------------------------------------------------

APPROVED = ShiftChangeRequest.Status.APPROVED
REJECTED = ShiftChangeRequest.Status.REJECTED
AUTO_REJECTED = ShiftChangeRequest.Status.AUTO_REJECTED


def test_ca_4_3_approving_a_creation_creates_the_shift(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    request = approvals.approve(luis, request)

    shift = Shift.objects.get()
    assert (shift.owner, shift.start, shift.end) == (luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))
    assert (request.status, request.shift) == (APPROVED, shift)
    assert request.resolved_at is not None


def test_ca_4_3_approving_a_modification_applies_it(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))

    approvals.approve(luis, request)

    shift.refresh_from_db()
    assert shift.end == at("2027-01-10 16:00")


def test_ca_4_3_approving_a_deletion_deletes_the_shift(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = approvals.propose_delete(ana, shift)

    request = approvals.approve(luis, request)

    assert request.status == APPROVED
    assert not Shift.objects.exists()


def test_ca_4_3_approval_is_auto_rejected_if_it_now_overlaps(ana, luis, shift_of) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 10:00"), at("2027-01-10 12:00"))
    shift_of(ana, "2027-01-10 11:00", "2027-01-10 13:00")  # allowed: pending requests do not block

    request = approvals.approve(luis, request)

    assert request.status == AUTO_REJECTED
    assert request.reason == "Se solapa con el turno de Ana el 10/01/2027 de 11:00 a 13:00."
    assert request.resolved_at is not None
    assert Shift.objects.count() == 1


def test_ca_4_3_modification_is_auto_rejected_if_the_shift_now_has_km(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))
    shift.start_km = 100
    shift.save()

    request = approvals.approve(luis, request)

    assert request.status == AUTO_REJECTED
    assert request.reason == "El turno ya tiene km registrados y no se puede modificar."
    shift.refresh_from_db()
    assert shift.end == at("2027-01-10 14:00")


def test_ca_4_3_requests_on_a_shift_deleted_by_its_owner_are_auto_rejected(ana, luis, shift_of) -> None:
    from shifts.services import scheduling

    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))

    scheduling.delete_own_shift(luis, shift)

    request.refresh_from_db()
    assert request.status == AUTO_REJECTED
    assert request.reason == "El turno se ha eliminado."


def test_ca_4_4_rejecting_discards_the_change(ana, luis, shift_of) -> None:
    shift = shift_of(luis, "2027-01-10 08:00", "2027-01-10 14:00")
    request = approvals.propose_update(ana, shift, end=at("2027-01-10 16:00"))

    request = approvals.reject(luis, request)

    assert request.status == REJECTED
    assert request.resolved_at is not None
    shift.refresh_from_db()
    assert shift.end == at("2027-01-10 14:00")


def test_ca_4_4_rejecting_a_creation_creates_nothing(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    approvals.reject(luis, request)

    assert not Shift.objects.exists()


def test_only_the_affected_person_can_approve_or_reject(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    with pytest.raises(DomainError) as approve:
        approvals.approve(ana, request)
    with pytest.raises(DomainError) as reject:
        approvals.reject(ana, request)

    assert approve.value.code == reject.value.code == "NOT_REQUEST_TARGET"
    assert approve.value.status == 403
    request.refresh_from_db()
    assert request.status == PENDING


def test_a_resolved_request_cannot_be_resolved_again(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))
    approvals.reject(luis, request)

    with pytest.raises(DomainError) as approve:
        approvals.approve(luis, request)
    with pytest.raises(DomainError) as reject:
        approvals.reject(luis, request)

    assert approve.value.code == reject.value.code == "REQUEST_NOT_PENDING"
    assert approve.value.status == 409


# --- CA-4.5: pending indefinitely, the author can withdraw ------------------------------------

WITHDRAWN = ShiftChangeRequest.Status.WITHDRAWN


def test_ca_4_5_a_request_stays_pending_even_after_its_date_has_passed(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2020-01-10 08:00"), at("2020-01-10 14:00"))

    request.refresh_from_db()
    assert request.status == PENDING
    assert approvals.approve(luis, request).status == APPROVED


def test_ca_4_5_the_author_can_withdraw_a_pending_request(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    request = approvals.withdraw(ana, request)

    assert request.status == WITHDRAWN
    assert request.resolved_at is not None
    assert not Shift.objects.exists()


def test_ca_4_5_only_the_author_can_withdraw(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))

    with pytest.raises(DomainError) as error:
        approvals.withdraw(luis, request)

    assert (error.value.code, error.value.status) == ("NOT_REQUEST_AUTHOR", 403)
    request.refresh_from_db()
    assert request.status == PENDING


def test_ca_4_5_a_resolved_request_cannot_be_withdrawn(ana, luis) -> None:
    request = approvals.propose_create(ana, luis, at("2027-01-10 08:00"), at("2027-01-10 14:00"))
    approvals.approve(luis, request)

    with pytest.raises(DomainError) as error:
        approvals.withdraw(ana, request)

    assert error.value.code == "REQUEST_NOT_PENDING"
