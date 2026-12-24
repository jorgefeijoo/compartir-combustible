"""Consumption and cost sharing of the open period (RF-8, RF-9).

A pure calculation over the registered data: the same data always gives the
same result (spec RNF-4). Money is handled in integer cents so the split always
adds up exactly to what was paid (CA-9.2, plan D5).
"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth.models import User

from accounts.members import car_members, display_name
from common.errors import DomainError
from fuel.models import Refuel
from settlements.models import Settlement
from shifts.models import Shift

ONE_DECIMAL = Decimal("0.1")
NO_DEBT_TEXT = "No hay deudas pendientes."


@dataclass(frozen=True)
class PeriodSummary:
    members: list[User]
    period_start: datetime | None
    km_by_user: dict[int, int]
    total_km: int
    total_liters: Decimal
    consumption: Decimal | None
    total_cents: int
    paid_cents: dict[int, int]
    share_cents: dict[int, int]
    debtor: User | None
    creditor: User | None
    balance_cents: int
    shift_ids: list[int] = field(default_factory=list)
    refuel_ids: list[int] = field(default_factory=list)

    @property
    def balance_text(self) -> str:
        return balance_text(self.debtor, self.creditor, self.balance_cents)


def cents(amount: Decimal) -> int:
    return int((Decimal(amount) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def cents_to_str(amount_cents: int) -> str:
    """5230 -> "52.30" (money is always sent and stored as a string with 2 decimals)."""
    sign = "-" if amount_cents < 0 else ""
    amount_cents = abs(amount_cents)
    return f"{sign}{amount_cents // 100}.{amount_cents % 100:02d}"


def format_euros(amount_cents: int) -> str:
    """3043 -> "30,43 €"; 123456 -> "1.234,56 €"."""
    text = f"{amount_cents / 100:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{text} €"


def balance_text(debtor: User | None, creditor: User | None, amount_cents: int) -> str:
    if debtor is None or creditor is None or amount_cents == 0:
        return NO_DEBT_TEXT
    return f"{display_name(debtor)} debe {format_euros(amount_cents)} a {display_name(creditor)}"


def consumption_l_100km(liters: Decimal, km: int) -> Decimal | None:
    """CA-8.1: liters / km * 100, one decimal; CA-8.2: None without km."""
    if km <= 0:
        return None
    return (Decimal(liters) * 100 / km).quantize(ONE_DECIMAL, rounding=ROUND_HALF_UP)


def split_cents(total_cents: int, km_a: int, km_b: int) -> tuple[int, int]:
    """Share of each person in proportion to their km (CA-9.1).

    The first share is rounded half up and the second one takes the rest, so
    both always add up to the total (CA-9.2). Without km, half each (assumption 2).
    """
    km_total = km_a + km_b
    if km_total == 0:
        share_a = total_cents // 2
    else:
        share_a = (2 * total_cents * km_a + km_total) // (2 * km_total)
    return share_a, total_cents - share_a


def _members() -> list[User]:
    members = car_members()
    if len(members) != 2:
        raise DomainError(
            "CAR_NOT_CONFIGURED", "La app necesita exactamente dos personas configuradas en el coche.", status=409
        )
    return members


def last_settlement() -> Settlement | None:
    return Settlement.objects.order_by("-closed_at", "-id").first()


def open_period_summary() -> PeriodSummary:
    """Everything not settled yet (CA-9.3). Shifts count only once completed."""
    member_a, member_b = members = _members()
    shifts = list(
        Shift.objects.filter(settlement__isnull=True, end_km__isnull=False).only(
            "id", "owner_id", "start_km", "end_km"
        )
    )
    refuels = list(Refuel.objects.filter(settlement__isnull=True).only("id", "amount", "liters", "paid_by_id"))
    previous = last_settlement()

    km_by_user = {member.id: 0 for member in members}
    for shift in shifts:
        km_by_user[shift.owner_id] = km_by_user.get(shift.owner_id, 0) + shift.distance_km
    total_km = sum(km_by_user.values())

    paid_cents = {member.id: 0 for member in members}
    for refuel in refuels:
        paid_cents[refuel.paid_by_id] = paid_cents.get(refuel.paid_by_id, 0) + cents(refuel.amount)
    total_cents = sum(paid_cents.values())
    total_liters = sum((refuel.liters for refuel in refuels), Decimal("0.00"))

    share_a, share_b = split_cents(total_cents, km_by_user[member_a.id], km_by_user[member_b.id])
    net_a = paid_cents[member_a.id] - share_a  # > 0: A is owed money; < 0: A owes it
    if net_a > 0:
        debtor, creditor = member_b, member_a
    elif net_a < 0:
        debtor, creditor = member_a, member_b
    else:
        debtor = creditor = None

    return PeriodSummary(
        members=members,
        period_start=previous.period_end if previous else None,
        km_by_user=km_by_user,
        total_km=total_km,
        total_liters=total_liters,
        consumption=consumption_l_100km(total_liters, total_km),
        total_cents=total_cents,
        paid_cents=paid_cents,
        share_cents={member_a.id: share_a, member_b.id: share_b},
        debtor=debtor,
        creditor=creditor,
        balance_cents=abs(net_a),
        shift_ids=[shift.id for shift in shifts],
        refuel_ids=[refuel.id for refuel in refuels],
    )
