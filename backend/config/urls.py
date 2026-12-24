from django.urls import include, path

from config.views import ApiRootView

urlpatterns = [
    path("api/v1/", ApiRootView.as_view(), name="api-root"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/", include("shifts.urls")),
    path("api/v1/", include("fuel.urls")),
    path("api/v1/", include("settlements.urls")),
]
