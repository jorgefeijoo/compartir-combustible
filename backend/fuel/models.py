from django.conf import settings
from django.db import models
from django.db.models import Q

from common.photos import ticket_photo_path


class Refuel(models.Model):
    """Fuel paid by one of the two people (RF-7)."""

    date = models.DateField()
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    liters = models.DecimalField(max_digits=6, decimal_places=2)
    paid_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="refuels_paid")
    ticket_photo = models.ImageField(upload_to=ticket_photo_path, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    settlement = models.ForeignKey(
        "settlements.Settlement", null=True, blank=True, on_delete=models.PROTECT, related_name="refuels"
    )

    class Meta:
        ordering = ["date", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="refuel_amount_positive"),
            models.CheckConstraint(condition=Q(liters__gt=0), name="refuel_liters_positive"),
        ]

    def __str__(self) -> str:
        return f"Refuel {self.pk} ({self.date}: {self.amount} € / {self.liters} L)"
