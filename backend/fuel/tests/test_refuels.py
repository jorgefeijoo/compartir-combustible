"""RF-7 — Registro de repostajes (modelo, validación y servicio)."""
from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from conftest import make_photo
from fuel.models import Refuel
from fuel.serializers import RefuelInputSerializer
from fuel.services import create_refuel, delete_refuel, update_refuel


def valid_data(payer) -> dict:
    return {"date": "2027-01-10", "amount": "52.30", "liters": "34.10", "paid_by": payer.id}


# --- CA-7.1 ------------------------------------------------------------------------------------


def test_ca_7_1_a_refuel_is_saved_with_date_amount_liters_and_payer(ana, luis) -> None:
    serializer = RefuelInputSerializer(data=valid_data(luis))
    assert serializer.is_valid(), serializer.errors

    refuel = create_refuel(ana, **serializer.validated_data)

    refuel.refresh_from_db()
    assert (refuel.date, refuel.amount, refuel.liters) == (date(2027, 1, 10), Decimal("52.30"), Decimal("34.10"))
    assert (refuel.paid_by, refuel.created_by) == (luis, ana)
    assert not refuel.ticket_photo


def test_ca_7_1_the_ticket_photo_is_optional_but_kept_when_sent(ana) -> None:
    serializer = RefuelInputSerializer(data={**valid_data(ana), "ticket_photo": make_photo("ticket.jpg")})
    assert serializer.is_valid(), serializer.errors

    refuel = create_refuel(ana, **serializer.validated_data)

    assert refuel.ticket_photo.name.startswith("tickets/")


# --- CA-7.2 ------------------------------------------------------------------------------------


def test_ca_7_2_every_missing_field_is_reported(db) -> None:
    serializer = RefuelInputSerializer(data={})

    assert not serializer.is_valid()
    assert serializer.errors == {
        "date": ["La fecha es obligatoria."],
        "amount": ["El importe es obligatorio."],
        "liters": ["Los litros son obligatorios."],
        "paid_by": ["Indica quién ha pagado."],
    }


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("amount", "0", "El importe debe ser mayor que 0."),
        ("amount", "-5", "El importe debe ser mayor que 0."),
        ("amount", "abc", "El importe debe ser un número."),
        ("amount", "10.123", "Usa como máximo 2 decimales."),
        ("liters", "0", "Los litros deben ser mayores que 0."),
        ("liters", "x", "Los litros deben ser un número."),
        ("date", "10/01/2027", "Fecha no válida."),
    ],
)
def test_ca_7_2_invalid_values_are_reported_on_their_field(ana, field, value, message) -> None:
    serializer = RefuelInputSerializer(data={**valid_data(ana), field: value})

    assert not serializer.is_valid()
    assert serializer.errors == {field: [message]}


def test_ca_7_2_the_payer_must_be_one_of_the_car_members(outsider) -> None:
    serializer = RefuelInputSerializer(data=valid_data(outsider))

    assert not serializer.is_valid()
    assert serializer.errors == {"paid_by": ["Esa persona no pertenece al coche."]}


def test_ca_7_2_the_database_rejects_non_positive_amounts_and_liters(ana) -> None:
    for amount, liters in ((Decimal("0"), Decimal("10")), (Decimal("10"), Decimal("0"))):
        with pytest.raises(IntegrityError), transaction.atomic():
            Refuel.objects.create(date=date(2027, 1, 10), amount=amount, liters=liters, paid_by=ana, created_by=ana)


# --- CA-7.3 (service) --------------------------------------------------------------------------


def test_ca_7_3_a_refuel_can_be_edited_and_deleted(ana, luis) -> None:
    refuel = create_refuel(ana, date=date(2027, 1, 10), amount=Decimal("50"), liters=Decimal("30"), paid_by=ana)

    update_refuel(ana, refuel, amount=Decimal("55.50"), paid_by=luis)
    refuel.refresh_from_db()
    assert (refuel.amount, refuel.paid_by) == (Decimal("55.50"), luis)

    delete_refuel(luis, refuel)
    assert not Refuel.objects.exists()
