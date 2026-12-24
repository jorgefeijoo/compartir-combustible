from __future__ import annotations

from typing import TYPE_CHECKING

from rest_framework.permissions import BasePermission

from accounts.members import is_car_member

if TYPE_CHECKING:  # avoid a circular import: DRF loads this module while importing its views
    from rest_framework.request import Request
    from rest_framework.views import APIView


class IsCarMember(BasePermission):
    """Only the two people of the car can use the API (RF-11)."""

    message = "Tu usuario no tiene acceso a este coche."
    code = "not_car_member"

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and is_car_member(user))
