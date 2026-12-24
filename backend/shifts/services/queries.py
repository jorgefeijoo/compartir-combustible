"""Read-only queries over shifts."""
from datetime import date, datetime, time, timedelta

from django.db.models import QuerySet
from django.utils import timezone

from shifts.models import Shift, ShiftChangeRequest


def _day_start(day: date) -> datetime:
    return timezone.make_aware(datetime.combine(day, time.min))


def shifts_between(first_day: date | None = None, last_day: date | None = None) -> QuerySet[Shift]:
    """Shifts touching [first_day 00:00, last_day 24:00), ordered by start (CA-1.2)."""
    shifts = Shift.objects.select_related("owner").order_by("start")
    if first_day is not None:
        shifts = shifts.filter(end__gt=_day_start(first_day))
    if last_day is not None:
        shifts = shifts.filter(start__lt=_day_start(last_day + timedelta(days=1)))
    return shifts


def pending_request_ids(shift_ids: list[int]) -> dict[int, int]:
    """For each shift, the oldest pending change to it (CA-1.1: shown as pending)."""
    pending = (
        ShiftChangeRequest.objects.filter(shift_id__in=shift_ids, status=ShiftChangeRequest.Status.PENDING)
        .order_by("-created_at", "-id")
        .values_list("shift_id", "id")
    )
    return dict(pending)  # later rows win: the oldest request is kept


def change_requests(actor_id: int, status: str | None = None, target: bool = False, author: bool = False):
    requests = ShiftChangeRequest.objects.select_related("shift", "target_owner", "requested_by")
    if status:
        requests = requests.filter(status=status)
    if target:
        requests = requests.filter(target_owner_id=actor_id)
    if author:
        requests = requests.filter(requested_by_id=actor_id)
    return requests.order_by("created_at", "id")
