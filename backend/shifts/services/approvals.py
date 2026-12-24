"""Changes to the other person's shifts, which need their approval (RF-4)."""
from datetime import datetime

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from common.errors import DomainError
from shifts.models import Shift, ShiftChangeRequest
from shifts.services.scheduling import (
    auto_reject_pending_requests,
    check_overlap,
    ensure_editable,
    save_shift,
)

Action = ShiftChangeRequest.Action
Status = ShiftChangeRequest.Status
SHIFT_GONE_MESSAGE = "El turno ya no existe."


def _ensure_other_person(actor: User, owner: User) -> None:
    if owner.id == actor.id:
        raise DomainError("OWN_SHIFT", "Tus propios turnos no necesitan aprobación.")


def propose_create(actor: User, target_owner: User, start: datetime, end: datetime) -> ShiftChangeRequest:
    """CA-4.1: the new shift is not created until its owner approves it (CA-4.2)."""
    _ensure_other_person(actor, target_owner)
    check_overlap(start, end)
    return ShiftChangeRequest.objects.create(
        action=Action.CREATE,
        requested_by=actor,
        target_owner=target_owner,
        proposed_start=start,
        proposed_end=end,
    )


def propose_update(
    actor: User, shift: Shift, start: datetime | None = None, end: datetime | None = None
) -> ShiftChangeRequest:
    """CA-4.1: the shift keeps its current times until approved (CA-4.2)."""
    _ensure_other_person(actor, shift.owner)
    ensure_editable(shift, "modificar")
    new_start, new_end = start or shift.start, end or shift.end
    check_overlap(new_start, new_end, exclude_shift_id=shift.pk)
    return ShiftChangeRequest.objects.create(
        action=Action.UPDATE,
        shift=shift,
        requested_by=actor,
        target_owner=shift.owner,
        proposed_start=new_start,
        proposed_end=new_end,
    )


def propose_delete(actor: User, shift: Shift) -> ShiftChangeRequest:
    """CA-4.1: the shift stays until approved (CA-4.2)."""
    _ensure_other_person(actor, shift.owner)
    ensure_editable(shift, "eliminar")
    return ShiftChangeRequest.objects.create(
        action=Action.DELETE, shift=shift, requested_by=actor, target_owner=shift.owner
    )


def _lock_pending(request: ShiftChangeRequest, actor: User, role: str) -> ShiftChangeRequest:
    """Re-read the request under a row lock and check who may resolve it."""
    request = (
        ShiftChangeRequest.objects.select_for_update(of=("self",)).select_related("shift").get(pk=request.pk)
    )
    if role == "target" and request.target_owner_id != actor.id:
        raise DomainError(
            "NOT_REQUEST_TARGET",
            "Solo la persona titular del turno puede aprobar o rechazar este cambio.",
            status=403,
        )
    if role == "author" and request.requested_by_id != actor.id:
        raise DomainError("NOT_REQUEST_AUTHOR", "Solo quien propuso el cambio puede retirarlo.", status=403)
    if request.status != Status.PENDING:
        raise DomainError("REQUEST_NOT_PENDING", "Este cambio ya no está pendiente.", status=409)
    return request


def _resolve(request: ShiftChangeRequest, status: str, reason: str = "") -> ShiftChangeRequest:
    request.status = status
    request.reason = reason[:255]
    request.resolved_at = timezone.now()
    request.save(update_fields=["status", "reason", "resolved_at", "shift"])
    return request


def _apply(request: ShiftChangeRequest) -> None:
    """Apply an approved change with the same rules as an own change (CA-4.3)."""
    if request.action == Action.CREATE:
        check_overlap(request.proposed_start, request.proposed_end)
        request.shift = save_shift(
            Shift(owner_id=request.target_owner_id, start=request.proposed_start, end=request.proposed_end)
        )
        return

    shift = request.shift
    if shift is None:
        raise DomainError("SHIFT_GONE", SHIFT_GONE_MESSAGE, status=409)

    if request.action == Action.UPDATE:
        ensure_editable(shift, "modificar")
        check_overlap(request.proposed_start, request.proposed_end, exclude_shift_id=shift.pk)
        shift.start, shift.end = request.proposed_start, request.proposed_end
        save_shift(shift)
    else:
        ensure_editable(shift, "eliminar")
        auto_reject_pending_requests(shift, exclude_request_id=request.pk)
        shift.delete()
        request.shift = None


def approve(actor: User, request: ShiftChangeRequest) -> ShiftChangeRequest:
    """CA-4.3: apply the change, or reject it automatically if it is no longer valid."""
    with transaction.atomic():
        request = _lock_pending(request, actor, role="target")
        try:
            _apply(request)
        except DomainError as error:
            return _resolve(request, Status.AUTO_REJECTED, error.message)
        return _resolve(request, Status.APPROVED)


def reject(actor: User, request: ShiftChangeRequest) -> ShiftChangeRequest:
    """CA-4.4: discard the change."""
    with transaction.atomic():
        request = _lock_pending(request, actor, role="target")
        return _resolve(request, Status.REJECTED)


def withdraw(actor: User, request: ShiftChangeRequest) -> ShiftChangeRequest:
    """CA-4.5: pending requests never expire; their author can take them back."""
    with transaction.atomic():
        request = _lock_pending(request, actor, role="author")
        return _resolve(request, Status.WITHDRAWN)
