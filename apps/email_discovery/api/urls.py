"""Email Discovery API URLs."""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.email_discovery.api.views import (
    EmailCandidateViewSet,
    EmailVerificationResultViewSet,
    CompanyEmailPatternViewSet,
    EmailDiscoveryRunViewSet,
    EmailDiscoveryStatsViewSet,
)

router = DefaultRouter()
router.register(r"candidates", EmailCandidateViewSet, basename="email-candidate")
router.register(r"verifications", EmailVerificationResultViewSet, basename="email-verification")
router.register(r"patterns", CompanyEmailPatternViewSet, basename="company-email-pattern")
router.register(r"runs", EmailDiscoveryRunViewSet, basename="email-discovery-run")
router.register(r"stats", EmailDiscoveryStatsViewSet, basename="email-discovery-stats")

urlpatterns = [
    path("", include(router.urls)),
]