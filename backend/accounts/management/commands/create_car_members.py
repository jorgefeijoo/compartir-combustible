"""Create or update the two people of the car.

    python manage.py create_car_members ana:Ana luis:Luis

Passwords are read from CAR_MEMBER_PASSWORD_1 / CAR_MEMBER_PASSWORD_2 or asked
interactively, so they never end up in the shell history.
"""
import os
from getpass import getpass

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from accounts.members import CAR_MEMBERS_GROUP


class Command(BaseCommand):
    help = 'Crea o actualiza las dos personas del coche. Formato: "usuario:Nombre usuario:Nombre".'

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("members", nargs="+", help='Dos miembros con el formato "usuario:Nombre".')

    def handle(self, *args, members: list[str], **options) -> None:
        if len(members) != 2:
            raise CommandError("Indica exactamente dos miembros, por ejemplo: ana:Ana luis:Luis")
        parsed = [self._parse(member) for member in members]
        if parsed[0][0] == parsed[1][0]:
            raise CommandError("Los dos miembros deben tener usuarios distintos.")

        group, _ = Group.objects.get_or_create(name=CAR_MEMBERS_GROUP)
        others = set(group.user_set.values_list("username", flat=True)) - {u for u, _ in parsed}
        if others:
            raise CommandError(
                f"El coche ya tiene otros miembros ({', '.join(sorted(others))}). Solo puede haber dos."
            )

        with transaction.atomic():
            for index, (username, name) in enumerate(parsed, start=1):
                user, created = User.objects.get_or_create(username=username)
                user.first_name = name
                password = self._password(index, username)
                try:
                    validate_password(password, user)
                except ValidationError as exc:
                    raise CommandError(f"Contraseña no válida para {username}: {' '.join(exc.messages)}")
                user.set_password(password)
                user.save()
                group.user_set.add(user)
                self.stdout.write(f"{'Creado' if created else 'Actualizado'}: {username} ({name})")

    @staticmethod
    def _parse(member: str) -> tuple[str, str]:
        username, _, name = member.partition(":")
        username = username.strip()
        if not username:
            raise CommandError(f'Formato no válido: "{member}". Usa "usuario:Nombre".')
        return username, (name.strip() or username)

    @staticmethod
    def _password(index: int, username: str) -> str:
        return os.environ.get(f"CAR_MEMBER_PASSWORD_{index}") or getpass(f"Contraseña para {username}: ")
