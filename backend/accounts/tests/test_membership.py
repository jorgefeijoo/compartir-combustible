"""RF-11 — Solo las dos personas del coche acceden a los datos."""
import pytest
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from rest_framework.test import APIClient

from accounts.members import car_members
from conftest import PASSWORD

ME = "/api/v1/auth/me"
LOGIN = "/api/v1/auth/login"


def test_ca_11_2_a_logged_user_outside_the_car_gets_403(outsider) -> None:
    client = APIClient()
    client.force_login(outsider)

    response = client.get(ME)

    assert response.status_code == 403
    assert response.data["code"] == "NOT_CAR_MEMBER"
    assert response.data["message"] == "Tu usuario no tiene acceso a este coche."


def test_ca_11_2_login_of_a_user_outside_the_car_is_rejected(anon_client, outsider) -> None:
    response = anon_client.post(LOGIN, {"username": "marta", "password": PASSWORD}, format="json")

    assert response.status_code == 403
    assert response.data["code"] == "NOT_CAR_MEMBER"
    assert anon_client.get(ME).status_code == 401


def test_ca_11_2_members_access_and_see_both_members(ana_client, ana, luis) -> None:
    response = ana_client.get(ME)

    assert response.status_code == 200
    assert response.data["members"] == [{"id": ana.id, "name": "Ana"}, {"id": luis.id, "name": "Luis"}]


def test_ca_11_1_without_session_is_still_401_not_403(anon_client, db) -> None:
    assert anon_client.get(ME).status_code == 401


# --- create_car_members management command -------------------------------------------------


@pytest.fixture
def passwords(monkeypatch):
    monkeypatch.setenv("CAR_MEMBER_PASSWORD_1", "Primera-clave-2027")
    monkeypatch.setenv("CAR_MEMBER_PASSWORD_2", "Segunda-clave-2027")


def test_ca_11_2_command_creates_exactly_two_members(db, passwords) -> None:
    call_command("create_car_members", "ana:Ana", "luis:Luis")

    members = car_members()
    assert [(m.username, m.first_name) for m in members] == [("ana", "Ana"), ("luis", "Luis")]
    assert members[0].check_password("Primera-clave-2027")
    assert members[1].check_password("Segunda-clave-2027")


def test_command_requires_exactly_two_members(db, passwords) -> None:
    with pytest.raises(CommandError, match="exactamente dos"):
        call_command("create_car_members", "ana:Ana")
    assert User.objects.count() == 0


def test_command_is_idempotent_and_updates_names(db, passwords) -> None:
    call_command("create_car_members", "ana:Ana", "luis:Luis")
    call_command("create_car_members", "ana:Ana María", "luis:Luis")

    assert [m.first_name for m in car_members()] == ["Ana María", "Luis"]
    assert User.objects.count() == 2


def test_command_refuses_a_third_member(db, passwords) -> None:
    call_command("create_car_members", "ana:Ana", "luis:Luis")

    with pytest.raises(CommandError, match="Solo puede haber dos"):
        call_command("create_car_members", "ana:Ana", "marta:Marta")
    assert [m.username for m in car_members()] == ["ana", "luis"]


def test_command_rejects_weak_passwords(db, monkeypatch) -> None:
    monkeypatch.setenv("CAR_MEMBER_PASSWORD_1", "123")
    monkeypatch.setenv("CAR_MEMBER_PASSWORD_2", "Segunda-clave-2027")

    with pytest.raises(CommandError):
        call_command("create_car_members", "ana:Ana", "luis:Luis")
    assert User.objects.count() == 0
