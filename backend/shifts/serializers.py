"""Input validation and output payloads of the shifts API."""
from datetime import datetime

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import serializers

from accounts.members import CAR_MEMBERS_GROUP, user_ref
from common.photos import PhotoField
from shifts.models import Shift, ShiftChangeRequest

_datetime_field = serializers.DateTimeField()


def iso(value: datetime | None) -> str | None:
    """ISO 8601 in Spain's time zone, e.g. 2027-01-10T08:00:00+01:00."""
    return _datetime_field.to_representation(value) if value else None


class ShiftCreateSerializer(serializers.Serializer):
    owner = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(groups__name=CAR_MEMBERS_GROUP), required=False
    )
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()


class ShiftUpdateSerializer(serializers.Serializer):
    start = serializers.DateTimeField(required=False)
    end = serializers.DateTimeField(required=False)


class OdometerSerializer(serializers.Serializer):
    """Km of the odometer plus a photo of it: both mandatory (CA-5.1, CA-6.1)."""

    km = serializers.IntegerField(
        min_value=0,
        max_value=9_999_999,
        error_messages={
            "required": "Los km son obligatorios.",
            "null": "Los km son obligatorios.",
            "invalid": "Los km deben ser un número entero.",
            "min_value": "Los km no pueden ser negativos.",
            "max_value": "Los km no pueden superar 9.999.999.",
        },
    )
    photo = PhotoField()


class DateRangeSerializer(serializers.Serializer):
    """?from=YYYY-MM-DD&to=YYYY-MM-DD, both days included."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # "from" is a Python keyword, so these fields cannot be declared as attributes.
        self.fields["from"] = serializers.DateField(required=False, input_formats=["%Y-%m-%d"])
        self.fields["to"] = serializers.DateField(required=False, input_formats=["%Y-%m-%d"])

    def validate(self, attrs: dict) -> dict:
        if attrs.get("from") and attrs.get("to") and attrs["to"] < attrs["from"]:
            raise serializers.ValidationError({"to": ["La fecha final no puede ser anterior a la inicial."]})
        return attrs


def _reading(shift: Shift, which: str) -> dict | None:
    km = getattr(shift, f"{which}_km")
    if km is None:
        return None
    has_photo = bool(getattr(shift, f"{which}_photo"))
    photo_url = reverse("shift-photo", kwargs={"pk": shift.id, "which": which}) if has_photo else None
    return {"km": km, "photo_url": photo_url}


def shift_payload(shift: Shift, pending_request_id: int | None = None) -> dict:
    return {
        "id": shift.id,
        "owner": user_ref(shift.owner),
        "start": iso(shift.start),
        "end": iso(shift.end),
        "status": str(shift.status),
        "departure": _reading(shift, "start"),
        "return": _reading(shift, "end"),
        "distance_km": shift.distance_km,
        "pending_request_id": pending_request_id,
        "editable": not shift.has_km and shift.settlement_id is None,
    }


class ChangeRequestFilterSerializer(serializers.Serializer):
    """?status=pending&for=me (to approve) / &by=me (to withdraw)."""

    status = serializers.ChoiceField(choices=ShiftChangeRequest.Status.choices, required=False)
    by = serializers.ChoiceField(choices=["me"], required=False)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["for"] = serializers.ChoiceField(choices=["me"], required=False)


def change_request_payload(request: ShiftChangeRequest) -> dict:
    shift = request.shift
    return {
        "id": request.id,
        "action": request.action,
        "status": request.status,
        "reason": request.reason,
        "shift_id": request.shift_id,
        "current_start": iso(shift.start) if shift else None,
        "current_end": iso(shift.end) if shift else None,
        "proposed_start": iso(request.proposed_start),
        "proposed_end": iso(request.proposed_end),
        "requested_by": user_ref(request.requested_by),
        "target_owner": user_ref(request.target_owner),
        "created_at": iso(request.created_at),
        "resolved_at": iso(request.resolved_at),
    }
