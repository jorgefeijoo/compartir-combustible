from django.db import connection


def test_smoke_database_is_postgresql(db) -> None:
    assert connection.vendor == "postgresql"
