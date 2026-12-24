"""Odometer readings when taking and leaving the car (RF-5, RF-6)."""
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile

from common.errors import DomainError
from common.periods import ensure_open_period
from shifts.models import Shift
from shifts.services.scheduling import ensure_owner


def format_km(km: int) -> str:
    """81250 -> "81.250" (Spanish thousands separator)."""
    return f"{km:,}".replace(",", ".")


def last_return_before(shift: Shift) -> Shift | None:
    """The last completed shift that ended before this one starts."""
    return (
        Shift.objects.filter(end_km__isnull=False, end__lte=shift.start)
        .exclude(pk=shift.pk)
        .order_by("-end")
        .first()
    )


def register_departure(actor: User, shift: Shift, km: int, photo: UploadedFile) -> tuple[Shift, list[dict]]:
    """CA-5.1…CA-5.3. A gap with the last return is only a warning: it is saved anyway."""
    ensure_owner(actor, shift)
    ensure_open_period(shift)
    if shift.start_km is not None:
        raise DomainError("ALREADY_DEPARTED", "La salida de este turno ya está registrada.", status=409)

    warnings = []
    previous = last_return_before(shift)
    if previous is not None and previous.end_km != km:
        warnings.append(
            {
                "code": "KM_GAP",
                "message": f"Los km de salida ({format_km(km)}) no coinciden con los de la última vuelta "
                f"registrada ({format_km(previous.end_km)}): diferencia de {km - previous.end_km} km.",
            }
        )

    shift.start_km = km
    shift.start_photo = photo
    shift.save(update_fields=["start_km", "start_photo"])
    return shift, warnings


def register_return(actor: User, shift: Shift, km: int, photo: UploadedFile) -> Shift:
    """CA-6.1…CA-6.3: the distance of the shift is then end_km - start_km."""
    ensure_owner(actor, shift)
    ensure_open_period(shift)
    if shift.start_km is None:
        raise DomainError("NOT_DEPARTED", "Primero hay que registrar la salida de este turno.", status=409)
    if shift.end_km is not None:
        raise DomainError("ALREADY_RETURNED", "La vuelta de este turno ya está registrada.", status=409)
    if km < shift.start_km:
        message = "Los km de vuelta no pueden ser menores que los de salida"
        raise DomainError("KM_BELOW_START", message, fields={"km": [message]})

    shift.end_km = km
    shift.end_photo = photo
    shift.save(update_fields=["end_km", "end_photo"])
    return shift
