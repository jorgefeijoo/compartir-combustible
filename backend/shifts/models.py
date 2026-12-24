from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary, RangeOperators
from django.db import models
from django.db.models import F, Func, Q

from common.photos import odometer_photo_path

OVERLAP_CONSTRAINT = "shift_no_overlap"


class TsTzRange(Func):
    """tstzrange(start, end, '[)'): half-open, so contiguous shifts do not overlap."""

    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class Shift(models.Model):
    """A confirmed time slot in which one person has the car (RF-1…RF-6)."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Programado"
        IN_PROGRESS = "in_progress", "En curso"
        COMPLETED = "completed", "Completado"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="shifts")
    start = models.DateTimeField()
    end = models.DateTimeField()
    start_km = models.PositiveIntegerField(null=True, blank=True)
    start_photo = models.ImageField(upload_to=odometer_photo_path, blank=True)
    end_km = models.PositiveIntegerField(null=True, blank=True)
    end_photo = models.ImageField(upload_to=odometer_photo_path, blank=True)
    settlement = models.ForeignKey(
        "settlements.Settlement", null=True, blank=True, on_delete=models.PROTECT, related_name="shifts"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(condition=Q(end__gt=F("start")), name="shift_end_after_start"),
            # A return needs a departure, and never with fewer km (CA-6.2).
            models.CheckConstraint(
                condition=Q(end_km__isnull=True) | Q(start_km__isnull=False, end_km__gte=F("start_km")),
                name="shift_end_km_not_below_start_km",
            ),
            # Last line of defence against overlaps, also under concurrent requests (plan D2).
            ExclusionConstraint(
                name=OVERLAP_CONSTRAINT,
                expressions=[(TsTzRange("start", "end", RangeBoundary()), RangeOperators.OVERLAPS)],
            ),
        ]

    def __str__(self) -> str:
        return f"Shift {self.pk} ({self.owner_id}: {self.start:%Y-%m-%d %H:%M} – {self.end:%Y-%m-%d %H:%M})"

    @property
    def status(self) -> str:
        if self.start_km is None:
            return self.Status.SCHEDULED
        if self.end_km is None:
            return self.Status.IN_PROGRESS
        return self.Status.COMPLETED

    @property
    def has_km(self) -> bool:
        return self.start_km is not None

    @property
    def distance_km(self) -> int | None:
        if self.start_km is None or self.end_km is None:
            return None
        return self.end_km - self.start_km


class ShiftChangeRequest(models.Model):
    """A change to the other person's shift, waiting for their approval (RF-4, plan D3).

    Pending creations live only here: the calendar of confirmed shifts never
    contains anything that has not been approved.
    """

    class Action(models.TextChoices):
        CREATE = "create", "Crear"
        UPDATE = "update", "Modificar"
        DELETE = "delete", "Eliminar"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        APPROVED = "approved", "Aprobada"
        REJECTED = "rejected", "Rechazada"
        WITHDRAWN = "withdrawn", "Retirada"
        AUTO_REJECTED = "auto_rejected", "Rechazada automáticamente"

    action = models.CharField(max_length=10, choices=Action.choices)
    shift = models.ForeignKey(
        Shift, null=True, blank=True, on_delete=models.SET_NULL, related_name="change_requests"
    )
    target_owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    proposed_start = models.DateTimeField(null=True, blank=True)
    proposed_end = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(action="create") | (Q(proposed_start__isnull=False) & Q(proposed_end__isnull=False)),
                name="change_request_create_has_times",
            ),
        ]

    def __str__(self) -> str:
        return f"ShiftChangeRequest {self.pk} ({self.action}, {self.status})"
