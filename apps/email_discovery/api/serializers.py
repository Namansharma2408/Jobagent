"""API Serializers for Email Discovery."""

from __future__ import annotations

from rest_framework import serializers
from apps.email_discovery.models import (
    EmailCandidate,
    EmailVerificationResult,
    CompanyEmailPattern,
    EmailDiscoveryRun,
    DiscoverySourceEvidence,
)


class DiscoverySourceEvidenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscoverySourceEvidence
        fields = ["evidence_id", "source_type", "source_url", "evidence", "discovered_at"]


class EmailCandidateSerializer(serializers.ModelSerializer):
    source_evidence = DiscoverySourceEvidenceSerializer(many=True, read_only=True)
    verification_result = serializers.SerializerMethodField()

    class Meta:
        model = EmailCandidate
        fields = [
            "candidate_id",
            "contact",
            "email",
            "normalized_email",
            "discovery_method",
            "discovery_confidence",
            "identity_confidence",
            "verification_confidence",
            "verification_status",
            "source_url",
            "evidence_json",
            "first_discovered_at",
            "last_checked_at",
            "source_evidence",
            "verification_result",
        ]

    def get_verification_result(self, obj):
        try:
            vr = obj.verification_result
            return EmailVerificationResultSerializer(vr).data
        except EmailVerificationResult.DoesNotExist:
            return None


class EmailCandidateCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailCandidate
        fields = [
            "contact",
            "email",
            "discovery_method",
            "discovery_confidence",
            "identity_confidence",
            "verification_confidence",
            "source_url",
            "evidence_json",
        ]


class EmailVerificationResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailVerificationResult
        fields = [
            "result_id",
            "candidate",
            "syntax_valid",
            "mx_exists",
            "mx_hosts",
            "dns_health",
            "gravatar_exists",
            "smtp_verified",
            "catch_all",
            "port25_blocked",
            "disposable",
            "free_provider",
            "role_account",
            "verified_at",
            "verification_method",
        ]


class CompanyEmailPatternSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyEmailPattern
        fields = [
            "pattern_id",
            "company",
            "domain",
            "pattern",
            "supporting_examples",
            "confidence",
            "discovered_at",
            "updated_at",
        ]


class EmailDiscoveryRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDiscoveryRun
        fields = [
            "run_id",
            "status",
            "contacts_processed",
            "emails_discovered",
            "emails_verified",
            "emails_safe",
            "emails_risky",
            "emails_bad",
            "errors",
            "started_at",
            "completed_at",
            "checkpoint",
            "config_snapshot",
        ]


class EmailDiscoveryRunCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDiscoveryRun
        fields = ["config_snapshot"]


class BulkDiscoverRequestSerializer(serializers.Serializer):
    contact_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
    )
    limit = serializers.IntegerField(required=False, default=100)
    all_unresolved = serializers.BooleanField(required=False, default=False)