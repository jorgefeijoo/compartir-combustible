"""Refuels: the expenses that are shared (RF-7)."""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile

from common.periods import ensure_open_period
from fuel.models import Refuel

EDITABLE_FIELDS = ("date", "amount", "liters", "paid_by", "ticket_photo")


def create_refuel(
    actor: User,
    *,
    date: date,
    amount: Decimal,
    liters: Decimal,
    paid_by: User,
    ticket_photo: UploadedFile | None = None,
) -> Refuel:
    """CA-7.1: date, amount, liters and payer are mandatory; the ticket photo is optional."""
    return Refuel.objects.create(
        date=date, amount=amount, liters=liters, paid_by=paid_by, ticket_photo=ticket_photo or "", created_by=actor
    )


def update_refuel(actor: User, refuel: Refuel, **changes) -> Refuel:
    """CA-7.3: any of the two people can correct a refuel of the open period."""
    ensure_open_period(refuel)
    for field, value in changes.items():
        if field not in EDITABLE_FIELDS:
            raise ValueError(f"Unknown refuel field: {field}")
        if field == "ticket_photo" and value is None:
            value = ""  # an explicit null removes the ticket photo
        setattr(refuel, field, value)
    refuel.save()
    return refuel


def delete_refuel(actor: User, refuel: Refuel) -> None:
    ensure_open_period(refuel)
    refuel.delete()


def open_period_refuels():
    """Refuels of the period that has not been settled yet, by date."""
    return Refuel.objects.filter(settlement__isnull=True).select_related("paid_by").order_by("date", "id")
