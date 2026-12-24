"""RF-10 — Modelo de cierre de periodo (Settlement)."""
from decimal import Decimal

import pytest
from django.db.models import ProtectedError
from django.utils import timezone

from settlements.models import Settlement


@pytest.fixture
def settlement(ana, luis) -> Settlement:
    now = timezone.now()
    return Settlement.objects.create(
        closed_at=now,
        closed_by=ana,
        period_start=None,
        period_end=now,
        total_amount=Decimal("52.30"),
        liters=Decimal("34.10"),
        km_by_user={str(ana.id): 320, str(luis.id): 230},
        paid_by_user={str(ana.id): "0.00", str(luis.id): "52.30"},
        share_by_user={str(ana.id): "30.43", str(luis.id): "21.87"},
        debtor=ana,
        creditor=luis,
        balance_amount=Decimal("30.43"),
    )


def test_ca_9_3_new_shifts_and_refuels_belong_to_the_open_period(ana, shift_of, refuel_of) -> None:
    shift = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00")
    refuel = refuel_of(ana)

    assert shift.settlement is None
    assert refuel.settlement is None


def test_ca_10_2_a_settlement_keeps_a_snapshot_of_the_period(settlement, ana, luis) -> None:
    settlement.refresh_from_db()

    assert settlement.km_by_user == {str(ana.id): 320, str(luis.id): 230}
    assert settlement.share_by_user[str(ana.id)] == "30.43"
    assert (settlement.debtor, settlement.creditor, settlement.balance_amount) == (ana, luis, Decimal("30.43"))


def test_a_settlement_with_records_cannot_be_deleted(settlement, ana, shift_of, refuel_of) -> None:
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1, end_km=2, settlement=settlement)
    refuel_of(ana, settlement=settlement)

    with pytest.raises(ProtectedError):
        settlement.delete()


def test_settlements_are_listed_newest_first(settlement, ana, luis) -> None:
    newer = Settlement.objects.create(
        closed_at=timezone.now(),
        closed_by=luis,
        period_start=settlement.period_end,
        period_end=timezone.now(),
        total_amount=Decimal("0"),
        liters=Decimal("0"),
        balance_amount=Decimal("0"),
    )

    assert list(Settlement.objects.all()) == [newer, settlement]
