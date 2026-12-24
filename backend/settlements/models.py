from django.conf import settings
from django.db import models


class Settlement(models.Model):
    """A closed period: a frozen snapshot of the balance when it was settled (RF-10).

    Shifts and refuels with settlement = NULL form the open period (plan D4).
    """

    closed_at = models.DateTimeField()
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    period_start = models.DateTimeField(null=True, blank=True)
    period_end = models.DateTimeField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    liters = models.DecimalField(max_digits=10, decimal_places=2)
    km_by_user = models.JSONField(default=dict)
    paid_by_user = models.JSONField(default=dict)
    share_by_user = models.JSONField(default=dict)
    debtor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    creditor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    balance_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["-closed_at", "-id"]

    def __str__(self) -> str:
        return f"Settlement {self.pk} ({self.closed_at:%Y-%m-%d})"
