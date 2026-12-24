"""Shared pytest fixtures and helpers for the whole backend."""
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from accounts.members import add_car_member

PASSWORD = "Clave-de-prueba-2027"
MADRID = ZoneInfo("Europe/Madrid")


def at(text: str) -> datetime:
    """Aware datetime in Spain's time zone: at("2027-01-10 08:00")."""
    return datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=MADRID)


@pytest.fixture(autouse=True)
def _test_settings(settings, tmp_path):
    """Fast password hashing and a throwaway folder for uploaded photos."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def make_user(db):
    def _make(username: str, first_name: str = "", member: bool = True) -> User:
        user = User.objects.create_user(username=username, password=PASSWORD, first_name=first_name)
        if member:
            add_car_member(user)
        return user

    return _make


@pytest.fixture
def ana(make_user) -> User:
    return make_user("ana", "Ana")


@pytest.fixture
def luis(make_user) -> User:
    return make_user("luis", "Luis")


@pytest.fixture
def outsider(make_user) -> User:
    """A valid user who is not one of the two people of the car."""
    return make_user("marta", "Marta", member=False)


@pytest.fixture
def anon_client() -> APIClient:
    return APIClient()


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_login(user)
    return client


@pytest.fixture
def ana_client(ana) -> APIClient:
    return _client_for(ana)


@pytest.fixture
def luis_client(luis) -> APIClient:
    return _client_for(luis)


def make_photo(name: str = "cuentakilometros.jpg", size: tuple[int, int] = (64, 48)) -> SimpleUploadedFile:
    """A real JPEG generated in memory."""
    buffer = BytesIO()
    Image.new("RGB", size, color=(40, 90, 160)).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


@pytest.fixture
def shift_of(db):
    """shift_of(ana, "2027-01-10 08:00", "2027-01-10 14:00", start_km=100) -> Shift."""
    from shifts.models import Shift

    def _make(owner, start: str, end: str, **fields):
        return Shift.objects.create(owner=owner, start=at(start), end=at(end), **fields)

    return _make


@pytest.fixture
def refuel_of(db):
    """refuel_of(luis, "2027-01-10", amount="52.30", liters="34.10") -> Refuel."""
    from fuel.models import Refuel

    def _make(payer, day: str = "2027-01-10", amount: str = "50.00", liters: str = "30.00", **fields):
        return Refuel.objects.create(
            date=date.fromisoformat(day),
            amount=Decimal(amount),
            liters=Decimal(liters),
            paid_by=payer,
            created_by=payer,
            **fields,
        )

    return _make
