from decimal import Decimal

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import serializers

from accounts.members import CAR_MEMBERS_GROUP, user_ref
from common.photos import PhotoField
from fuel.models import Refuel


def _number_messages(name: str, article: str, plural: bool = False) -> dict:
    """Spanish error messages for a positive decimal field (CA-7.2)."""
    verb, adjective = ("son", "obligatorios") if plural else ("es", "obligatorio")
    bigger = "mayores" if plural else "mayor"
    must = "deben" if plural else "debe"
    return {
        "required": f"{article} {name} {verb} {adjective}.",
        "null": f"{article} {name} {verb} {adjective}.",
        "invalid": f"{article} {name} {must} ser un número.",
        "min_value": f"{article} {name} {must} ser {bigger} que 0.",
        "max_value": f"{article} {name} {verb} demasiado grande{'s' if plural else ''}.",
        "max_digits": f"{article} {name} {verb} demasiado grande{'s' if plural else ''}.",
        "max_whole_digits": f"{article} {name} {verb} demasiado grande{'s' if plural else ''}.",
        "max_decimal_places": "Usa como máximo 2 decimales.",
    }


class RefuelInputSerializer(serializers.Serializer):
    date = serializers.DateField(
        input_formats=["%Y-%m-%d"],
        error_messages={
            "required": "La fecha es obligatoria.",
            "null": "La fecha es obligatoria.",
            "invalid": "Fecha no válida.",
        },
    )
    amount = serializers.DecimalField(
        max_digits=8, decimal_places=2, min_value=Decimal("0.01"), error_messages=_number_messages("importe", "El")
    )
    liters = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("0.01"),
        error_messages=_number_messages("litros", "Los", plural=True),
    )
    paid_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(groups__name=CAR_MEMBERS_GROUP),
        error_messages={
            "required": "Indica quién ha pagado.",
            "null": "Indica quién ha pagado.",
            "does_not_exist": "Esa persona no pertenece al coche.",
            "incorrect_type": "Esa persona no pertenece al coche.",
        },
    )
    ticket_photo = PhotoField(required=False, allow_null=True)


def refuel_payload(refuel: Refuel) -> dict:
    return {
        "id": refuel.id,
        "date": refuel.date.isoformat(),
        "amount": f"{refuel.amount:.2f}",
        "liters": f"{refuel.liters:.2f}",
        "paid_by": user_ref(refuel.paid_by),
        "ticket_photo_url": reverse("refuel-ticket", kwargs={"pk": refuel.id}) if refuel.ticket_photo else None,
    }
