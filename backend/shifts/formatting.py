"""Spanish, human-readable descriptions of shifts for user messages."""
from datetime import datetime

from django.utils import timezone

from accounts.members import display_name
from shifts.models import Shift


def describe_slot(start: datetime, end: datetime) -> str:
    """"el 10/01/2027 de 08:00 a 14:00" or "del 10/01/2027 22:00 al 11/01/2027 02:00"."""
    start, end = timezone.localtime(start), timezone.localtime(end)
    if start.date() == end.date():
        return f"el {start:%d/%m/%Y} de {start:%H:%M} a {end:%H:%M}"
    return f"del {start:%d/%m/%Y %H:%M} al {end:%d/%m/%Y %H:%M}"


def describe_shift(shift: Shift) -> str:
    return f"el turno de {display_name(shift.owner)} {describe_slot(shift.start, shift.end)}"
