"""RF-8 / RF-9 — Consumo y reparto del periodo abierto (cálculo)."""
from decimal import Decimal

import pytest

from common.errors import DomainError
from settlements.services.summary import open_period_summary


def completed(shift_of, owner, day: str, km: int, start_km: int = 1000):
    return shift_of(owner, f"{day} 08:00", f"{day} 14:00", start_km=start_km, end_km=start_km + km)


# --- RF-8: consumption ------------------------------------------------------------------------


def test_ca_8_1_consumption_is_liters_per_100_km(ana, luis, shift_of, refuel_of) -> None:
    completed(shift_of, ana, "2027-01-10", 320)
    completed(shift_of, luis, "2027-01-11", 230)
    refuel_of(luis, liters="34.10", amount="52.30")

    summary = open_period_summary()

    assert summary.total_km == 550
    assert summary.total_liters == Decimal("34.10")
    assert summary.consumption == Decimal("6.2")  # 34.10 / 550 * 100 = 6.2


@pytest.mark.parametrize(("liters", "km", "expected"), [("10", 300, "3.3"), ("10", 150, "6.7"), ("6.25", 100, "6.3")])
def test_ca_8_1_consumption_is_rounded_to_one_decimal(ana, luis, shift_of, refuel_of, liters, km, expected) -> None:
    completed(shift_of, ana, "2027-01-10", km)
    refuel_of(ana, liters=liters)

    assert open_period_summary().consumption == Decimal(expected)


def test_ca_8_1_with_km_but_no_refuels_the_consumption_is_zero(ana, luis, shift_of) -> None:
    completed(shift_of, ana, "2027-01-10", 100)

    assert open_period_summary().consumption == Decimal("0.0")


def test_ca_8_2_without_km_there_is_no_consumption(ana, luis, refuel_of) -> None:
    refuel_of(ana, liters="30")

    summary = open_period_summary()

    assert summary.total_km == 0
    assert summary.consumption is None


# --- km per person ----------------------------------------------------------------------------


def test_ca_9_1_km_are_counted_per_person(ana, luis, shift_of) -> None:
    completed(shift_of, ana, "2027-01-10", 300)
    completed(shift_of, ana, "2027-01-12", 20)
    completed(shift_of, luis, "2027-01-11", 230)

    assert open_period_summary().km_by_user == {ana.id: 320, luis.id: 230}


def test_ca_9_1_shifts_in_progress_or_scheduled_do_not_count(ana, luis, shift_of) -> None:
    completed(shift_of, ana, "2027-01-10", 100)
    shift_of(luis, "2027-01-11 08:00", "2027-01-11 14:00", start_km=5000)  # in progress
    shift_of(luis, "2027-01-12 08:00", "2027-01-12 14:00")  # scheduled

    assert open_period_summary().km_by_user == {ana.id: 100, luis.id: 0}


def test_the_summary_needs_the_two_people_of_the_car(ana) -> None:
    with pytest.raises(DomainError) as error:
        open_period_summary()

    assert (error.value.code, error.value.status) == ("CAR_NOT_CONFIGURED", 409)


# --- RF-9: cost sharing in proportion to the km ----------------------------------------------

from settlements.services.summary import format_euros, split_cents  # noqa: E402


def test_ca_9_1_the_plan_example_ana_owes_luis(ana, luis, shift_of, refuel_of) -> None:
    completed(shift_of, ana, "2027-01-10", 320)
    completed(shift_of, luis, "2027-01-11", 230)
    refuel_of(luis, amount="52.30", liters="34.10")

    summary = open_period_summary()

    assert summary.total_cents == 5230
    assert summary.paid_cents == {ana.id: 0, luis.id: 5230}
    assert summary.share_cents == {ana.id: 3043, luis.id: 2187}  # 52.30 * 320/550 = 30.429…
    assert (summary.debtor, summary.creditor, summary.balance_cents) == (ana, luis, 3043)
    assert summary.balance_text == "Ana debe 30,43 € a Luis"


def test_ca_9_1_both_paid_part_of_it(ana, luis, shift_of, refuel_of) -> None:
    completed(shift_of, ana, "2027-01-10", 100)
    completed(shift_of, luis, "2027-01-11", 300)
    refuel_of(ana, amount="60.00")
    refuel_of(luis, amount="20.00")

    summary = open_period_summary()

    assert summary.share_cents == {ana.id: 2000, luis.id: 6000}
    assert (summary.debtor, summary.creditor, summary.balance_cents) == (luis, ana, 4000)
    assert summary.balance_text == "Luis debe 40,00 € a Ana"


@pytest.mark.parametrize(
    ("total", "km_a", "km_b", "expected"),
    [
        (5231, 0, 0, (2615, 2616)),  # no km: half each, the odd cent to the second person
        (5230, 0, 0, (2615, 2615)),
        (1000, 1, 2, (333, 667)),  # 333.33… rounds down
        (1000, 2, 1, (667, 333)),  # 666.66… rounds up
        (1001, 1, 1, (501, 500)),  # 500.5 rounds half up
        (9999, 0, 120, (0, 9999)),  # only one person drove: 100 %
        (9999, 120, 0, (9999, 0)),
        (0, 10, 20, (0, 0)),
    ],
)
def test_ca_9_2_the_split_always_adds_up_to_the_total(total, km_a, km_b, expected) -> None:
    shares = split_cents(total, km_a, km_b)

    assert shares == expected
    assert sum(shares) == total


def test_ca_9_2_without_km_the_cost_is_split_in_half(ana, luis, refuel_of) -> None:
    refuel_of(ana, amount="52.31")

    summary = open_period_summary()

    assert summary.share_cents == {ana.id: 2615, luis.id: 2616}
    assert (summary.debtor, summary.creditor, summary.balance_cents) == (luis, ana, 2616)


def test_ca_9_2_if_only_one_person_drove_they_pay_everything(ana, luis, shift_of, refuel_of) -> None:
    completed(shift_of, luis, "2027-01-11", 230)
    refuel_of(ana, amount="45.00")

    summary = open_period_summary()

    assert summary.share_cents == {ana.id: 0, luis.id: 4500}
    assert summary.balance_text == "Luis debe 45,00 € a Ana"


def test_ca_9_2_a_zero_balance_has_no_debtor(ana, luis, shift_of, refuel_of) -> None:
    completed(shift_of, ana, "2027-01-10", 100)
    completed(shift_of, luis, "2027-01-11", 100)
    refuel_of(ana, amount="20.00")
    refuel_of(luis, amount="20.00")

    summary = open_period_summary()

    assert (summary.debtor, summary.creditor, summary.balance_cents) == (None, None, 0)
    assert summary.balance_text == "No hay deudas pendientes."


@pytest.mark.parametrize(("cents", "text"), [(0, "0,00 €"), (5, "0,05 €"), (3043, "30,43 €"), (123456, "1.234,56 €")])
def test_euros_are_formatted_in_spanish(cents, text) -> None:
    assert format_euros(cents) == text
