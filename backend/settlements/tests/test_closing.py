"""RF-10 — Saldar cuentas (servicio)."""
from decimal import Decimal

import pytest

from common.errors import DomainError
from fuel.models import Refuel
from settlements.models import Settlement
from settlements.services.closing import settle_accounts
from settlements.services.summary import open_period_summary
from shifts.models import Shift


@pytest.fixture
def plan_example(ana, luis, shift_of, refuel_of):
    """Ana 320 km, Luis 230 km, Luis paid 52.30 € → Ana owes Luis 30.43 €."""
    shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1000, end_km=1320)
    shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00", start_km=1320, end_km=1550)
    refuel_of(luis, amount="52.30", liters="34.10")


def test_ca_10_2_settling_saves_a_snapshot_of_the_period(plan_example, ana, luis) -> None:
    settlement = settle_accounts(ana, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)

    settlement.refresh_from_db()
    assert settlement.closed_by == ana
    assert settlement.period_start is None
    assert settlement.period_end == settlement.closed_at
    assert (settlement.total_amount, settlement.liters) == (Decimal("52.30"), Decimal("34.10"))
    assert settlement.km_by_user == {str(ana.id): 320, str(luis.id): 230}
    assert settlement.paid_by_user == {str(ana.id): "0.00", str(luis.id): "52.30"}
    assert settlement.share_by_user == {str(ana.id): "30.43", str(luis.id): "21.87"}
    assert (settlement.debtor, settlement.creditor, settlement.balance_amount) == (ana, luis, Decimal("30.43"))


def test_ca_10_2_after_settling_the_new_period_starts_at_zero(plan_example, ana, luis) -> None:
    settlement = settle_accounts(ana, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)

    summary = open_period_summary()
    assert (summary.total_km, summary.total_cents, summary.balance_cents) == (0, 0, 0)
    assert summary.debtor is None
    assert Shift.objects.filter(settlement=settlement).count() == 2
    assert Refuel.objects.filter(settlement=settlement).count() == 1


def test_ca_9_3_the_open_period_starts_at_the_last_settlement(plan_example, ana, luis, shift_of, refuel_of) -> None:
    settlement = settle_accounts(luis, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)
    shift_of(luis, "2027-01-20 08:00", "2027-01-20 14:00", start_km=1550, end_km=1600)
    refuel_of(ana, "2027-01-20", amount="10.00")

    summary = open_period_summary()

    assert summary.period_start == settlement.period_end
    assert summary.km_by_user == {ana.id: 0, luis.id: 50}
    assert summary.total_cents == 1000
    assert summary.balance_text == "Luis debe 10,00 € a Ana"


def test_ca_10_2_shifts_in_progress_or_scheduled_stay_in_the_new_period(ana, luis, shift_of) -> None:
    in_progress = shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=1000)
    scheduled = shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00")

    settle_accounts(ana, expected_debtor_id=None, expected_creditor_id=None, expected_cents=0)

    in_progress.refresh_from_db()
    scheduled.refresh_from_db()
    assert in_progress.settlement is None and scheduled.settlement is None


def test_ca_10_2_settling_without_data_is_allowed_and_recorded(ana, luis) -> None:
    settlement = settle_accounts(ana, expected_debtor_id=None, expected_creditor_id=None, expected_cents=0)

    assert Settlement.objects.get() == settlement
    assert settlement.total_amount == Decimal("0")
    assert settlement.debtor is None


def test_ca_10_1_a_balance_different_from_the_confirmed_one_is_not_settled(plan_example, ana, luis, refuel_of) -> None:
    refuel_of(ana, amount="5.00")  # added by the other person after Ana saw 30,43 €

    with pytest.raises(DomainError) as error:
        settle_accounts(ana, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)

    assert (error.value.code, error.value.status) == ("BALANCE_CHANGED", 409)
    assert error.value.message == "El saldo ha cambiado desde que lo consultaste. Revísalo antes de saldar."
    assert not Settlement.objects.exists()
    assert not Shift.objects.filter(settlement__isnull=False).exists()


def test_ca_10_1_settling_twice_with_the_same_confirmation_fails(plan_example, ana, luis) -> None:
    settle_accounts(ana, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)

    with pytest.raises(DomainError) as error:
        settle_accounts(luis, expected_debtor_id=ana.id, expected_creditor_id=luis.id, expected_cents=3043)

    assert error.value.code == "BALANCE_CHANGED"
    assert Settlement.objects.count() == 1
