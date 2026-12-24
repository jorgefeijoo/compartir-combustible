from django.urls import path, re_path

from shifts.views import (
    ChangeRequestActionView,
    ChangeRequestListView,
    OdometerView,
    ShiftDetailView,
    ShiftListView,
    ShiftPhotoView,
)

urlpatterns = [
    path("shifts", ShiftListView.as_view(), name="shift-list"),
    path("shifts/<int:pk>", ShiftDetailView.as_view(), name="shift-detail"),
    path("shifts/<int:pk>/departure", OdometerView.as_view(which="departure"), name="shift-departure"),
    path("shifts/<int:pk>/return", OdometerView.as_view(which="return"), name="shift-return"),
    re_path(r"^shifts/(?P<pk>[0-9]+)/photos/(?P<which>start|end)$", ShiftPhotoView.as_view(), name="shift-photo"),
    path("shift-requests", ChangeRequestListView.as_view(), name="shift-request-list"),
    *[
        path(f"shift-requests/<int:pk>/{verb}", ChangeRequestActionView.as_view(verb=verb), name=f"shift-request-{verb}")
        for verb in ("approve", "reject", "withdraw")
    ],
]
