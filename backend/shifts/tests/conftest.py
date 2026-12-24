"""Fixtures shared by the shifts tests."""
import pytest

from conftest import at
from shifts.models import Shift, ShiftChangeRequest


@pytest.fixture
def change_request(db):
    """change_request(requested_by=ana, target_owner=luis, action="create", start=..., end=...)."""

    def _make(
        *,
        requested_by,
        target_owner,
        action: str = "create",
        shift: Shift | None = None,
        start: str | None = None,
        end: str | None = None,
        **fields,
    ) -> ShiftChangeRequest:
        return ShiftChangeRequest.objects.create(
            requested_by=requested_by,
            target_owner=target_owner,
            action=action,
            shift=shift,
            proposed_start=at(start) if start else None,
            proposed_end=at(end) if end else None,
            **fields,
        )

    return _make
