from django.urls import path

from settlements.views import SettlementDetailView, SettlementListView, SummaryView

urlpatterns = [
    path("summary", SummaryView.as_view(), name="summary"),
    path("settlements", SettlementListView.as_view(), name="settlement-list"),
    path("settlements/<int:pk>", SettlementDetailView.as_view(), name="settlement-detail"),
]
