"""API Views for Email Discovery."""

from __future__ import annotations

import asyncio
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from apps.email_discovery.models import (
    EmailCandidate,
    EmailVerificationResult,
    CompanyEmailPattern,
    EmailDiscoveryRun,
)
from apps.email_discovery.api.serializers import (
    EmailCandidateSerializer,
    EmailVerificationResultSerializer,
    CompanyEmailPatternSerializer,
    EmailDiscoveryRunSerializer,
    EmailDiscoveryRunCreateSerializer,
)
from apps.email_discovery.config import get_email_discovery_config
from apps.email_discovery.providers import build_providers, build_mcp_client
from apps.email_discovery.processing import run_batch_discovery
from apps.leadgen.models import Contact


class EmailCandidateViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for email candidates."""
    queryset = EmailCandidate.objects.select_related("contact", "contact__company").all()
    serializer_class = EmailCandidateSerializer
    lookup_field = "candidate_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        contact_id = self.request.query_params.get("contact_id")
        verification_status = self.request.query_params.get("verification_status")
        discovery_method = self.request.query_params.get("discovery_method")

        if contact_id:
            queryset = queryset.filter(contact_id=contact_id)
        if verification_status:
            queryset = queryset.filter(verification_status=verification_status)
        if discovery_method:
            queryset = queryset.filter(discovery_method=discovery_method)

        return queryset.order_by("-first_discovered_at")

    @action(detail=True, methods=["post"])
    def verify(self, request, candidate_id=None):
        """Trigger verification for a specific candidate."""
        from apps.email_discovery.core.verification import VerificationEngine, DomainMemory
        from apps.email_discovery.providers import build_mcp_client

        candidate = get_object_or_404(EmailCandidate, candidate_id=candidate_id)
        config = get_email_discovery_config()
        mcp_client = build_mcp_client(config) if config.verification.smtp else None

        domain_memory = DomainMemory(
            ttl_seconds=config.verification.cache_ttl_days * 86400
        )
        engine = VerificationEngine(
            domain_memory=domain_memory,
            config=config,
            mcp_client=mcp_client,
        )

        deep = request.data.get("deep", False)
        verification = engine.verify_candidate(
            candidate, candidate.contact, candidate.contact.company, deep=deep
        )

        if mcp_client:
            asyncio.run(mcp_client.close())

        return Response(EmailCandidateSerializer(candidate).data)


class EmailVerificationResultViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for verification results."""
    queryset = EmailVerificationResult.objects.select_related("candidate").all()
    serializer_class = EmailVerificationResultSerializer
    lookup_field = "result_id"


class CompanyEmailPatternViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for company email patterns."""
    queryset = CompanyEmailPattern.objects.select_related("company").all()
    serializer_class = CompanyEmailPatternSerializer
    lookup_field = "pattern_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        company_id = self.request.query_params.get("company_id")
        domain = self.request.query_params.get("domain")

        if company_id:
            queryset = queryset.filter(company_id=company_id)
        if domain:
            queryset = queryset.filter(domain__iexact=domain)

        return queryset.order_by("-confidence")


class EmailDiscoveryRunViewSet(viewsets.ModelViewSet):
    """ViewSet for discovery runs."""
    queryset = EmailDiscoveryRun.objects.all().order_by("-started_at")
    serializer_class = EmailDiscoveryRunSerializer
    lookup_field = "run_id"

    def get_serializer_class(self):
        if self.action == "create":
            return EmailDiscoveryRunCreateSerializer
        return EmailDiscoveryRunSerializer

    def create(self, request, *args, **kwargs):
        """Start a new discovery run."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Create run
        run = EmailDiscoveryRun.objects.create(
            status=EmailDiscoveryRun.STATUS_PENDING,
            config_snapshot=serializer.validated_data.get("config_snapshot", {}),
        )

        # Determine contacts to process
        contact_ids = request.data.get("contact_ids")
        all_unresolved = request.data.get("all_unresolved", False)
        limit = request.data.get("limit", 100)

        if contact_ids:
            contacts = list(Contact.objects.filter(contact_id__in=contact_ids))
        elif all_unresolved:
            contacts = list(Contact.objects.exclude(
                email_candidates__verification_status__in=["verified", "publicly_confirmed"]
            ).distinct()[:limit])
        else:
            return Response(
                {"error": "Specify contact_ids or all_unresolved=true"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not contacts:
            run.status = EmailDiscoveryRun.STATUS_COMPLETED
            run.save()
            return Response(self.get_serializer(run).data, status=status.HTTP_201_CREATED)

        # Run asynchronously
        config = get_email_discovery_config()
        providers = build_providers(config)
        mcp_client = build_mcp_client(config)

        # Update run status
        run.status = EmailDiscoveryRun.STATUS_RUNNING
        run.save()

        # Run in background (simplified - in production use Celery or similar)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            run, stats = loop.run_until_complete(run_batch_discovery(
                contacts=contacts,
                config=config,
                mcp_client=mcp_client,
                run_id=str(run.run_id),
            ))
        finally:
            loop.close()
            if mcp_client:
                loop.run_until_complete(mcp_client.close())

        return Response(self.get_serializer(run).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def retry(self, request, run_id=None):
        """Retry a failed or partial run."""
        run = get_object_or_404(EmailDiscoveryRun, run_id=run_id)

        if run.status not in [EmailDiscoveryRun.STATUS_FAILED, EmailDiscoveryRun.STATUS_PARTIAL]:
            return Response(
                {"error": "Can only retry failed or partial runs"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Reset run status
        run.status = EmailDiscoveryRun.STATUS_PENDING
        run.errors = []
        run.save()

        # Re-run (would need to store original contacts)
        return Response({"error": "Retry not fully implemented - needs original contacts"}, status=501)


class EmailDiscoveryStatsViewSet(viewsets.ViewSet):
    """ViewSet for discovery statistics."""

    def list(self, request):
        """Get overall statistics."""
        from apps.leadgen.models import Contact
        from django.db.models import Count, Avg

        total_contacts = Contact.objects.count()
        total_candidates = EmailCandidate.objects.count()

        verified = EmailCandidate.objects.filter(
            verification_status__in=["verified", "publicly_confirmed"]
        ).count()
        safe = EmailCandidate.objects.filter(verification_status="verified").count()
        risky = EmailCandidate.objects.filter(
            verification_status__in=["pattern_guess", "catch_all_guess"]
        ).count()
        bad = EmailCandidate.objects.filter(
            verification_status__in=["none", "invalid", "bad"]
        ).count()
        unknown = EmailCandidate.objects.filter(
            verification_status="unknown"
        ).count()

        method_stats = list(EmailCandidate.objects.values("discovery_method").annotate(
            count=Count("candidate_id")
        ).order_by("-count"))

        avg_scores = EmailCandidate.objects.aggregate(
            avg_discovery=Avg("discovery_confidence"),
            avg_identity=Avg("identity_confidence"),
            avg_verification=Avg("verification_confidence"),
        )

        recent_runs = list(EmailDiscoveryRun.objects.order_by("-started_at")[:5].values(
            "run_id", "status", "emails_discovered", "emails_verified",
            "emails_safe", "emails_risky", "emails_bad", "started_at"
        ))

        return Response({
            "total_contacts": total_contacts,
            "total_candidates": total_candidates,
            "verification": {
                "verified": verified,
                "safe": safe,
                "risky": risky,
                "bad": bad,
                "unknown": unknown,
            },
            "by_method": method_stats,
            "avg_confidence": {
                "discovery": avg_scores["avg_discovery"],
                "identity": avg_scores["avg_identity"],
                "verification": avg_scores["avg_verification"],
            },
            "recent_runs": recent_runs,
        })