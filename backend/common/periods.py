from django.db.models import Model

from common.errors import DomainError

PERIOD_CLOSED_MESSAGE = "Este periodo ya está saldado y no se puede modificar."


def ensure_open_period(record: Model) -> None:
    """Records of a settled period are frozen (CA-10.3)."""
    if getattr(record, "settlement_id", None) is not None:
        raise DomainError("PERIOD_CLOSED", PERIOD_CLOSED_MESSAGE, status=409)
