from django.urls import path

from fuel.views import RefuelDetailView, RefuelListView, RefuelTicketView

urlpatterns = [
    path("refuels", RefuelListView.as_view(), name="refuel-list"),
    path("refuels/<int:pk>", RefuelDetailView.as_view(), name="refuel-detail"),
    path("refuels/<int:pk>/ticket", RefuelTicketView.as_view(), name="refuel-ticket"),
]
