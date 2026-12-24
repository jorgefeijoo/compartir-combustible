"""RF-11 — Acceso: login, logout y usuario actual."""
from rest_framework.test import APIClient

from conftest import PASSWORD

LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"


def test_ca_11_1_login_with_valid_credentials_starts_a_session(anon_client, ana) -> None:
    response = anon_client.post(LOGIN, {"username": "ana", "password": PASSWORD}, format="json")

    assert response.status_code == 200
    assert response.data["username"] == "ana"
    assert response.data["name"] == "Ana"
    assert anon_client.get(ME).status_code == 200


def test_ca_11_1_login_with_wrong_password_is_rejected_in_spanish(anon_client, ana) -> None:
    response = anon_client.post(LOGIN, {"username": "ana", "password": "mala"}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "INVALID_CREDENTIALS"
    assert response.data["message"] == "Usuario o contraseña incorrectos."


def test_ca_11_1_login_requires_username_and_password(anon_client, db) -> None:
    response = anon_client.post(LOGIN, {"username": "ana"}, format="json")

    assert response.status_code == 400
    assert response.data["code"] == "VALIDATION_ERROR"
    assert "password" in response.data["fields"]


def test_ca_11_1_me_without_session_is_401(anon_client, db) -> None:
    response = anon_client.get(ME)

    assert response.status_code == 401
    assert response.data["code"] == "NOT_AUTHENTICATED"
    assert response.data["message"] == "Tienes que iniciar sesión."


def test_ca_11_1_me_returns_the_current_user(ana_client, ana) -> None:
    response = ana_client.get(ME)

    assert response.status_code == 200
    assert response.data["id"] == ana.id
    assert response.data["name"] == "Ana"


def test_ca_11_1_logout_ends_the_session(anon_client, ana) -> None:
    anon_client.post(LOGIN, {"username": "ana", "password": PASSWORD}, format="json")

    assert anon_client.post(LOGOUT).status_code == 204
    assert anon_client.get(ME).status_code == 401


def test_logout_without_session_is_401(anon_client, db) -> None:
    assert anon_client.post(LOGOUT).status_code == 401


def test_me_sets_the_csrf_cookie_even_without_session(anon_client, db) -> None:
    response = anon_client.get(ME)

    assert "csrftoken" in response.cookies


def test_login_is_protected_against_csrf(ana) -> None:
    client = APIClient(enforce_csrf_checks=True)

    rejected = client.post(LOGIN, {"username": "ana", "password": PASSWORD}, format="json")
    assert rejected.status_code == 403
    assert rejected.json()["code"] == "CSRF_FAILED"

    token = client.get(ME).cookies["csrftoken"].value
    accepted = client.post(
        LOGIN, {"username": "ana", "password": PASSWORD}, format="json", HTTP_X_CSRFTOKEN=token
    )
    assert accepted.status_code == 200
