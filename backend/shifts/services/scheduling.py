"""Confirmed shifts of the person acting on them (RF-2, RF-3)."""
from datetime import datetime

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.utils import timezone

from common.errors import DomainError
from common.periods import ensure_open_period
from shifts.formatting import describe_shift
from shifts.models import OVERLAP_CONSTRAINT, Shift, ShiftChangeRequest

INVALID_RANGE_MESSAGE = "La hora de fin debe ser posterior a la de inicio"


def find_overlap(start: datetime, end: datetime, exclude_shift_id: int | None = None) -> Shift | None:
    """First confirmed shift sharing at least one minute with [start, end)."""
    clashes = Shift.objects.filter(start__lt=end, end__gt=start).select_related("owner")
    if exclude_shift_id is not None:
        clashes = clashes.exclude(pk=exclude_shift_id)
    return clashes.first()


def check_overlap(start: datetime, end: datetime, exclude_shift_id: int | None = None) -> None:
    """Raise INVALID_RANGE (CA-2.2) or SHIFT_OVERLAP (CA-2.3); contiguous is fine (CA-2.4)."""
    if end <= start:
        raise DomainError("INVALID_RANGE", INVALID_RANGE_MESSAGE, fields={"end": [INVALID_RANGE_MESSAGE]})
    clash = find_overlap(start, end, exclude_shift_id)
    if clash is not None:
        raise DomainError("SHIFT_OVERLAP", f"Se solapa con {describe_shift(clash)}.", status=409)


def save_shift(shift: Shift) -> Shift:
    """Save, turning a race lost against the overlap constraint into SHIFT_OVERLAP."""
    try:
        with transaction.atomic():
            shift.save()
    except IntegrityError as exc:
        diag = getattr(exc.__cause__, "diag", None)
        if getattr(diag, "constraint_name", None) != OVERLAP_CONSTRAINT:
            raise
        check_overlap(shift.start, shift.end, exclude_shift_id=shift.pk)
        raise DomainError("SHIFT_OVERLAP", "Se solapa con otro turno.", status=409) from exc
    return shift


def create_own_shift(actor: User, start: datetime, end: datetime) -> Shift:
    check_overlap(start, end)
    return save_shift(Shift(owner=actor, start=start, end=end))


def ensure_owner(actor: User, shift: Shift) -> None:
    if shift.owner_id != actor.id:
        raise DomainError("NOT_SHIFT_OWNER", "Solo el titular del turno puede hacer esto.", status=403)


def ensure_editable(shift: Shift, verb: str) -> None:
    """A shift with km is part of the accounts: it can no longer change (CA-3.1, CA-10.3)."""
    ensure_open_period(shift)
    if shift.has_km:
        raise DomainError(
            "SHIFT_HAS_KM", f"El turno ya tiene km registrados y no se puede {verb}.", status=409
        )


def update_own_shift(
    actor: User, shift: Shift, start: datetime | None = None, end: datetime | None = None
) -> Shift:
    ensure_owner(actor, shift)
    ensure_editable(shift, "modificar")
    new_start = start or shift.start
    new_end = end or shift.end
    check_overlap(new_start, new_end, exclude_shift_id=shift.pk)
    shift.start, shift.end = new_start, new_end
    return save_shift(shift)


def auto_reject_pending_requests(shift: Shift, exclude_request_id: int | None = None) -> None:
    """Pending changes to a shift that is being deleted can never be applied (CA-4.3)."""
    pending = ShiftChangeRequest.objects.filter(shift=shift, status=ShiftChangeRequest.Status.PENDING)
    if exclude_request_id is not None:
        pending = pending.exclude(pk=exclude_request_id)
    pending.update(
        status=ShiftChangeRequest.Status.AUTO_REJECTED,
        reason="El turno se ha eliminado.",
        resolved_at=timezone.now(),
    )


def delete_own_shift(actor: User, shift: Shift) -> None:
    ensure_owner(actor, shift)
    ensure_editable(shift, "eliminar")
    with transaction.atomic():
        auto_reject_pending_requests(shift)
        shift.delete()
