"""Settle accounts: close the open period (RF-10)."""
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.db import transaction
from django.utils import timezone

from accounts.members import CAR_MEMBERS_GROUP
from common.errors import DomainError
from fuel.models import Refuel
from settlements.models import Settlement
from settlements.services.summary import cents_to_str, open_period_summary
from shifts.models import Shift


def settle_accounts(
    actor: User, *, expected_debtor_id: int | None, expected_creditor_id: int | None, expected_cents: int
) -> Settlement:
    """Close the period with the balance the user confirmed (CA-10.1, plan D11).

    If the data changed since the user saw the balance, nothing is closed. The
    records of the period are those used to compute the balance: anything
    added concurrently stays in the new period (CA-10.2).
    """
    with transaction.atomic():
        # One settlement at a time: the members group row works as a mutex.
        Group.objects.select_for_update().get(name=CAR_MEMBERS_GROUP)
        summary = open_period_summary()
        current = (
            summary.debtor.id if summary.debtor else None,
            summary.creditor.id if summary.creditor else None,
            summary.balance_cents,
        )
        if current != (expected_debtor_id, expected_creditor_id, expected_cents):
            raise DomainError(
                "BALANCE_CHANGED", "El saldo ha cambiado desde que lo consultaste. Revísalo antes de saldar.", status=409
            )

        now = timezone.now()
        settlement = Settlement.objects.create(
            closed_at=now,
            closed_by=actor,
            period_start=summary.period_start,
            period_end=now,
            total_amount=Decimal(summary.total_cents) / 100,
            liters=summary.total_liters,
            km_by_user={str(user_id): km for user_id, km in summary.km_by_user.items()},
            paid_by_user={str(user_id): cents_to_str(value) for user_id, value in summary.paid_cents.items()},
            share_by_user={str(user_id): cents_to_str(value) for user_id, value in summary.share_cents.items()},
            debtor=summary.debtor,
            creditor=summary.creditor,
            balance_amount=Decimal(summary.balance_cents) / 100,
        )
        Shift.objects.filter(id__in=summary.shift_ids, settlement__isnull=True).update(settlement=settlement)
        Refuel.objects.filter(id__in=summary.refuel_ids, settlement__isnull=True).update(settlement=settlement)
    return settlement
