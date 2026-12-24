from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.members import is_car_member
from accounts.serializers import LoginSerializer, me_payload
from common.permissions import IsCarMember
from common.errors import DomainError


@method_decorator([csrf_protect, ensure_csrf_cookie], name="dispatch")
class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            raise DomainError("INVALID_CREDENTIALS", "Usuario o contraseña incorrectos.")
        if not is_car_member(user):
            raise DomainError("NOT_CAR_MEMBER", IsCarMember.message, status=403)
        login(request, user)
        return Response(me_payload(user))


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        logout(request)
        return Response(status=204)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MeView(APIView):

    def get(self, request: Request) -> Response:
        return Response(me_payload(request.user))
