"""Input validation and output payloads of the accounts API (summary and settlements)."""
from decimal import Decimal

from rest_framework import serializers

from accounts.members import car_members, user_ref
from settlements.models import Settlement
from settlements.services.summary import (
    PeriodSummary,
    balance_text,
    cents,
    cents_to_str,
    consumption_l_100km,
)
from shifts.serializers import iso


def _consumption_str(value: Decimal | None) -> str | None:
    return f"{value:.1f}" if value is not None else None


def summary_payload(summary: PeriodSummary) -> dict:
    return {
        "period_start": iso(summary.period_start),
        "members": [user_ref(member) for member in summary.members],
        "total_amount": cents_to_str(summary.total_cents),
        "total_liters": f"{summary.total_liters:.2f}",
        "total_km": summary.total_km,
        "consumption_l_100km": _consumption_str(summary.consumption),
        "km_by_user": summary.km_by_user,
        "paid_by_user": {user_id: cents_to_str(value) for user_id, value in summary.paid_cents.items()},
        "share_by_user": {user_id: cents_to_str(value) for user_id, value in summary.share_cents.items()},
        "balance": {
            "debtor": summary.debtor.id if summary.debtor else None,
            "creditor": summary.creditor.id if summary.creditor else None,
            "amount": cents_to_str(summary.balance_cents),
            "text": summary.balance_text,
        },
    }


class ExpectedBalanceSerializer(serializers.Serializer):
    debtor = serializers.IntegerField(allow_null=True)
    creditor = serializers.IntegerField(allow_null=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))


class SettleSerializer(serializers.Serializer):
    """The balance the user saw and confirmed before settling (CA-10.1, plan D11)."""

    expected_balance = ExpectedBalanceSerializer(
        error_messages={"required": "Falta el saldo que has confirmado.", "null": "Falta el saldo que has confirmado."}
    )


def settlement_payload(settlement: Settlement) -> dict:
    total_km = sum(settlement.km_by_user.values())
    balance_cents = cents(settlement.balance_amount)
    return {
        "id": settlement.id,
        "closed_at": iso(settlement.closed_at),
        "closed_by": user_ref(settlement.closed_by),
        "period_start": iso(settlement.period_start),
        "period_end": iso(settlement.period_end),
        "members": [user_ref(member) for member in car_members()],
        "total_amount": f"{settlement.total_amount:.2f}",
        "total_liters": f"{settlement.liters:.2f}",
        "total_km": total_km,
        "consumption_l_100km": _consumption_str(consumption_l_100km(settlement.liters, total_km)),
        "km_by_user": settlement.km_by_user,
        "paid_by_user": settlement.paid_by_user,
        "share_by_user": settlement.share_by_user,
        "balance": {
            "debtor": settlement.debtor_id,
            "creditor": settlement.creditor_id,
            "amount": f"{settlement.balance_amount:.2f}",
            "text": balance_text(settlement.debtor, settlement.creditor, balance_cents),
        },
    }
