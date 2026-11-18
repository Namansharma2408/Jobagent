"""Admin API endpoints for company intelligence dashboards.

Read-only JSON; no mutations. Follows the existing ``/admin/api/`` style.
"""

from __future__ import annotations


from django.db.models import Count, Q
from django.http import JsonResponse
from django.urls import path
from django.views import View

from apps.company_intel.models import (
    CompanyEnrichment,
    CompanyJobOpportunity,
    CompanyQualification,
    CompanySource,
    CompanySourceRecord,
    CompanyTargetingRun,
)
from apps.leadgen.models import Company


def _iso(value):
    return value.isoformat() if value else None


def _waas_records():
    return CompanySourceRecord.objects.filter(source__provider="workatastartup")


class AdminCompanyIntelOverviewView(View):
    """Headline numbers for the company intelligence dashboard section."""

    def get(self, request):
        records = _waas_records()
        tracked = records.values("company").distinct().count()
        hiring = records.filter(is_hiring=True).values("company").distinct().count()
        active_opportunities = CompanyJobOpportunity.objects.filter(
            status=CompanyJobOpportunity.Status.ACTIVE
        ).values("company").distinct().count()

        qualifications = {
            row["status"]: row["count"]
            for row in CompanyQualification.objects.values("status").annotate(
                count=Count("id")
            )
        }
        enriched_ok = CompanyEnrichment.objects.filter(
            status__in=["succeeded", "partial"]
        ).count()
        needs_enrichment = tracked - enriched_ok

        run_states = {
            row["state"]: row["count"]
            for row in CompanyTargetingRun.objects.values("state").annotate(
                count=Count("id")
            )
        }

        recent_records = list(
            records.select_related("company", "source")
            .order_by("-observed_at")[:8]
            .values(
                "company__name",
                "company__normalized_name",
                "yc_batch",
                "yc_slug",
                "is_hiring",
                "visible_jobs",
                "profile_url",
                "observed_at",
            )
        )
        for row in recent_records:
            row["observed_at"] = _iso(row["observed_at"])

        sources = list(
            CompanySource.objects.values(
                "provider", "name", "enabled", "health_status",
                "last_success_at", "consecutive_failures",
            )
        )
        for row in sources:
            row["last_success_at"] = _iso(row["last_success_at"])

        queue = list(
            CompanyQualification.objects.filter(
                status__in=["priority_a", "priority_b"]
            )
            .select_related("company")
            .order_by("-score")[:10]
            .values(
                "company__name",
                "company__industry",
                "score",
                "status",
            )
        )

        return JsonResponse(
            {
                "tracked_companies": tracked,
                "actively_hiring": hiring,
                "verified_hiring": active_opportunities,
                "qualifications": qualifications,
                "enriched_ok": enriched_ok,
                "needs_enrichment": max(needs_enrichment, 0),
                "run_states": run_states,
                "recent": recent_records,
                "priority_queue": queue,
                "sources": sources,
            }
        )


class AdminCompanyExplorerView(View):
    """Filterable company list (YC batch / industry / hiring / status / search)."""

    def get(self, request):
        queryset = Company.objects.filter(source_records__source__provider="workatastartup").distinct()

        batch = request.GET.get("batch", "").strip()
        industry = request.GET.get("industry", "").strip()
        hiring = request.GET.get("hiring", "").strip().lower()
        status = request.GET.get("status", "").strip().lower()
        search = request.GET.get("q", "").strip()

        if batch:
            queryset = queryset.filter(source_records__yc_batch__iexact=batch)
        if industry:
            queryset = queryset.filter(industry__icontains=industry)
        if hiring == "true":
            queryset = queryset.filter(source_records__is_hiring=True)
        elif hiring == "false":
            queryset = queryset.exclude(source_records__is_hiring=True)
        if status:
            queryset = queryset.filter(qualification__status=status)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(normalized_name__icontains=search)
                | Q(domain__icontains=search)
            )

        limit = min(int(request.GET.get("limit", 50) or 50), 100)
        rows = []
        for company in queryset.order_by("name")[:limit]:
            record = company.source_records.filter(
                source__provider="workatastartup"
            ).order_by("-observed_at").first()
            try:
                qualification = company.qualification
            except CompanyQualification.DoesNotExist:
                qualification = None
            rows.append(
                {
                    "company_id": str(company.pk),
                    "name": company.name,
                    "domain": company.domain,
                    "industry": company.industry,
                    "batch": record.yc_batch if record else None,
                    "is_hiring": record.is_hiring if record else None,
                    "visible_jobs": record.visible_jobs if record else 0,
                    "team_size": company.employee_count_exact,
                    "status": qualification.status if qualification else None,
                    "score": qualification.score if qualification else None,
                    "profile_url": record.profile_url if record else None,
                }
            )
        return JsonResponse({"companies": rows, "count": len(rows)})


class AdminCompanyDetailView(View):
    """Everything persisted about one company."""

    def get(self, request, company_id):
        try:
            company = Company.objects.get(pk=company_id)
        except (Company.DoesNotExist, ValueError):
            return JsonResponse({"error": "company_not_found"}, status=404)

        records = list(
            company.source_records.values(
                "source__provider", "yc_slug", "yc_batch", "is_hiring",
                "visible_jobs", "website_display", "profile_url", "observed_at",
            )
        )
        for row in records:
            row["observed_at"] = _iso(row["observed_at"])

        enrichment = CompanyEnrichment.objects.filter(company=company).first()
        try:
            qualification = company.qualification
            qualification_json = {
                "status": qualification.status,
                "score": qualification.score,
                "breakdown": qualification.breakdown,
                "rejection_reasons": qualification.rejection_reasons,
                "scored_at": _iso(qualification.scored_at),
            }
        except CompanyQualification.DoesNotExist:
            qualification_json = None

        opportunities = list(
            company.opportunities.values(
                "id", "title", "location", "remote", "employment_type",
                "salary_min", "salary_max", "status", "last_seen_at",
            ).order_by("-last_seen_at")
        )
        for row in opportunities:
            row["last_seen_at"] = _iso(row["last_seen_at"])
            row["id"] = str(row["id"])

        employments = list(
            company.employments.filter(is_current=True)
            .select_related("contact")
            .values(
                "contact__full_name",
                "contact__current_job_title",
                "role_category",
                "source",
                "confidence",
                "contact__linkedin_profile_url",
                "contact__verification_status",
                "contact__outreach_status",
            )
        )

        try:
            run = company.targeting_run
            run_json = {
                "state": run.state,
                "status": run.status,
                "current_step": run.current_step,
                "error": run.error,
                "events": run.events.count(),
            }
        except CompanyTargetingRun.DoesNotExist:
            run_json = None

        return JsonResponse(
            {
                "company": {
                    "id": str(company.pk),
                    "name": company.name,
                    "domain": company.domain,
                    "website": company.website,
                    "industry": company.industry,
                    "team_size": company.employee_count_exact,
                    "country": company.country,
                    "verification_status": company.verification_status,
                },
                "sources": records,
                "enrichment": {
                    "status": enrichment.status,
                    "website_verified": enrichment.website_verified,
                    "careers_url": enrichment.careers_url,
                    "careers_found_via": enrichment.careers_found_via,
                    "ats_provider": enrichment.ats_provider,
                    "ats_identifier": enrichment.ats_identifier,
                    "ats_supported": enrichment.ats_supported,
                    "social_urls": enrichment.social_urls,
                    "error": enrichment.error,
                }
                if enrichment
                else None,
                "qualification": qualification_json,
                "opportunities": opportunities,
                "people": employments,
                "targeting_run": run_json,
            }
        )


urlpatterns = [
    path("overview/", AdminCompanyIntelOverviewView.as_view(), name="company-intel-overview"),
    path("explorer/", AdminCompanyExplorerView.as_view(), name="company-intel-explorer"),
    path("detail/<uuid:company_id>/", AdminCompanyDetailView.as_view(), name="company-intel-detail"),
]
