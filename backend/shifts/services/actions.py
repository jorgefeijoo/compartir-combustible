"""Entry points used by the API: decide what an action on a shift means for the actor.

Own shifts change at once (RF-2, RF-3); the other person's shifts only through a
proposal that they must approve (RF-4).
"""
from datetime import datetime

from django.contrib.auth.models import User

from shifts.models import Shift, ShiftChangeRequest
from shifts.services import approvals, scheduling


def create_shift(actor: User, owner: User, start: datetime, end: datetime) -> Shift | ShiftChangeRequest:
    if owner.id != actor.id:
        return approvals.propose_create(actor, owner, start, end)
    return scheduling.create_own_shift(actor, start, end)


def update_shift(
    actor: User, shift: Shift, start: datetime | None = None, end: datetime | None = None
) -> Shift | ShiftChangeRequest:
    if shift.owner_id != actor.id:
        return approvals.propose_update(actor, shift, start=start, end=end)
    return scheduling.update_own_shift(actor, shift, start=start, end=end)


def delete_shift(actor: User, shift: Shift) -> ShiftChangeRequest | None:
    if shift.owner_id != actor.id:
        return approvals.propose_delete(actor, shift)
    scheduling.delete_own_shift(actor, shift)
    return None
