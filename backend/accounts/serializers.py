from django.contrib.auth.models import User
from rest_framework import serializers

from accounts.members import car_members, display_name, user_ref


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


def me_payload(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "name": display_name(user),
        "members": [user_ref(member) for member in car_members()],
    }
