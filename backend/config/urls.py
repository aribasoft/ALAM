from django.urls import path
from drf_spectacular.views import SpectacularAPIView
from rest_framework.permissions import IsAuthenticated

from api.views import Liveness, Metadata, Readiness

handler404 = "api.errors.missing"
handler500 = "api.errors.failed"
urlpatterns = [
    path("api/v1/health/", Liveness.as_view()),
    path("api/v1/health/ready/", Readiness.as_view()),
    path("api/v1/meta/", Metadata.as_view()),
    path(
        "api/schema/", SpectacularAPIView.as_view(permission_classes=[IsAuthenticated])
    ),
]
