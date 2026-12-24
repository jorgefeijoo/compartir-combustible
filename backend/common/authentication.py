from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request


class SessionAuthenticationWith401(SessionAuthentication):
    """Session authentication that answers 401 (not 403) when there is no session.

    DRF only uses 401 if the authenticator declares a WWW-Authenticate value.
    """

    def authenticate_header(self, request: Request) -> str:
        return 'Session realm="api"'
