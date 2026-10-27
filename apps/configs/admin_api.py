"""Admin API endpoints for dashboard overview."""

from __future__ import annotations

from datetime import datetime, timezone

from django.http import JsonResponse
from django.urls import path
from django.views import View

from apps.applications.models import Application
from apps.configs.models import AgentRun
from apps.notifications.models import PendingUserQuestion
from apps.configs.models import ProcessedJob
from apps.discovery.models import DiscoveredJob, DiscoveryRun, JobSource


class AdminOverviewView(View):
    """API endpoint for admin dashboard overview."""

    def get(self, request):
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # Current running run
        current_run = AgentRun.objects.filter(status=AgentRun.Status.RUNNING).first()

        # Today's applications
        apps_today = Application.objects.filter(created_at__gte=today_start)
        applied_today = apps_today.filter(status="applied").count()
        successful_today = apps_today.filter(status="applied").count()
        failed_today = apps_today.filter(status="failed").count()

        # Pending HITL questions
        pending_hitl = PendingUserQuestion.objects.filter(
            status=PendingUserQuestion.Status.PENDING
        ).count()

        # Today's processed jobs
        jobs_today = ProcessedJob.objects.filter(first_seen_at__gte=today_start)
        jobs_discovered_today = jobs_today.count()
        jobs_skipped_today = jobs_today.filter(
            status__in=[ProcessedJob.Status.SKIPPED, ProcessedJob.Status.FAILED]
        ).count()

        return JsonResponse({
            "agent_status": "RUNNING" if current_run else "IDLE",
            "current_run": {
                "id": current_run.pk,
                "started_at": current_run.started_at.isoformat() if current_run else None,
            } if current_run else None,
            "applications_today": applied_today,
            "successful_today": successful_today,
            "failed_today": failed_today,
            "pending_hitl": pending_hitl,
            "jobs_discovered_today": jobs_discovered_today,
            "jobs_skipped_today": jobs_skipped_today,
        })


class AdminRecentRunsView(View):
    """API endpoint for recent runs."""

    def get(self, request):
        runs = AgentRun.objects.order_by("-started_at")[:10]

        def format_run(run):
            dur = run.duration_seconds
            if dur is None:
                duration = "—"
            elif dur < 60:
                duration = f"{dur:.0f}s"
            elif dur < 3600:
                duration = f"{dur/60:.1f}m"
            else:
                duration = f"{dur/3600:.1f}h"

            status_colors = {
                AgentRun.Status.RUNNING: "#28a745",
                AgentRun.Status.COMPLETED: "#007bff",
                AgentRun.Status.FAILED: "#dc3545",
                AgentRun.Status.STOPPING: "#ffc107",
                AgentRun.Status.IDLE: "#6c757d",
            }

            return {
                "id": run.pk,
                "status": run.status,
                "status_display": run.get_status_display(),
                "status_color": status_colors.get(run.status, "#6c757d"),
                "started_at": run.started_at.strftime("%Y-%m-%d %H:%M"),
                "duration": duration,
                "applications_submitted": run.applications_submitted,
                "applications_failed": run.applications_failed,
                "jobs_discovered": run.jobs_discovered,
                "questions_waiting": run.questions_waiting,
                "admin_url": f"/admin/configs/agentrun/{run.pk}/change/",
            }

        return JsonResponse({
            "runs": [format_run(r) for r in runs],
        })


class AdminDiscoveryOverviewView(View):
    """Discovery inventory, source health, and latest runs."""

    def get(self, request):
        from django.db.models import Count

        status_counts = {
            row["status"]: row["count"]
            for row in DiscoveredJob.objects.values("status").annotate(
                count=Count("id")
            )
        }
        source_health = {
            row["health_status"]: row["count"]
            for row in JobSource.objects.values("health_status").annotate(
                count=Count("id")
            )
        }
        latest_runs = list(
            DiscoveryRun.objects.order_by("-started_at").values(
                "run_id", "status", "started_at", "finished_at",
                "candidates", "unique_jobs", "duplicates", "failures",
            )[:5]
        )
        for run in latest_runs:
            if run["started_at"]:
                run["started_at"] = run["started_at"].isoformat()
            if run["finished_at"]:
                run["finished_at"] = run["finished_at"].isoformat()
        return JsonResponse({
            "job_status_counts": status_counts,
            "total_jobs": DiscoveredJob.objects.count(),
            "queued_jobs": DiscoveredJob.objects.filter(
                status="QUEUED"
            ).count(),
            "source_health": source_health,
            "enabled_sources": JobSource.objects.filter(enabled=True).count(),
            "failing_sources": JobSource.objects.filter(
                health_status=JobSource.HealthStatus.FAILING
            ).count(),
            "latest_runs": latest_runs,
        })


class AdminDiscoveryRunsView(View):
    """Recent discovery runs with counters."""

    def get(self, request):
        runs = DiscoveryRun.objects.order_by("-started_at")[:20]
        return JsonResponse({
            "runs": [
                {
                    "run_id": r.run_id,
                    "status": r.status,
                    "provider": r.provider,
                    "started_at": r.started_at.isoformat() if r.started_at else None,
                    "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                    "candidates": r.candidates,
                    "unique_jobs": r.unique_jobs,
                    "duplicates": r.duplicates,
                    "failures": r.failures,
                }
                for r in runs
            ]
        })




class AdminApplicationReviewView(View):
    """Jobs needing operator review, approval, or retry."""

    def get(self, request):
        from apps.discovery.models import DiscoveredJob
        from apps.pacing.state_machine import ApplicationState

        review_statuses = [
            ApplicationState.PREPARING.value,
            ApplicationState.READY.value,
            ApplicationState.AWAITING_HUMAN_REVIEW.value,
            ApplicationState.REQUIRES_HUMAN.value,
            ApplicationState.REQUIRES_VERIFICATION.value,
            ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
            ApplicationState.FAILED.value,
            ApplicationState.BLOCKED.value,
        ]
        jobs = DiscoveredJob.objects.filter(
            status__in=review_statuses
        ).order_by("-score", "-first_seen_at")[:100]
        payload = []
        for job in jobs:
            payload.append({
                "id": job.pk,
                "company": job.company,
                "title": job.title,
                "provider": job.provider,
                "status": job.status,
                "score": job.score,
                "application_url": job.application_url or job.canonical_url,
                "submission_unknown": job.submission_unknown,
                "claimed_by": job.claimed_by,
            })
        return JsonResponse({"jobs": payload, "count": len(payload)})


class AdminApproveApplicationView(View):
    """Record explicit per-job submission approval."""

    def post(self, request):
        import json as _json
        from apps.applications.readiness import approve, is_approved

        try:
            body = _json.loads(request.body or b"{}")
        except Exception:
            body = {}
        job_id = body.get("job_id")
        approver = (body.get("approver") or "operator").strip()
        if job_id is None:
            return JsonResponse(
                {"error": "job_id required"}, status=400)
        try:
            record = approve(int(job_id), approver)
        except (TypeError, ValueError) as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        return JsonResponse({
            "approved": True,
            "job_id": int(job_id),
            "record": record,
            "already": is_approved(int(job_id)),
        })

    def get(self, request):
        from apps.applications.readiness import is_approved

        job_id = request.GET.get("job_id")
        if job_id is None:
            return JsonResponse({"error": "job_id required"}, status=400)
        return JsonResponse({
            "job_id": int(job_id),
            "approved": is_approved(int(job_id)),
        })


class AdminRetryApplicationView(View):
    """Retry an eligible failed job by returning it to QUEUED."""

    def post(self, request):
        import json as _json
        from apps.discovery.models import DiscoveredJob
        from apps.pacing.state_machine import ApplicationState, can_transition

        try:
            body = _json.loads(request.body or b"{}")
        except Exception:
            body = {}
        job_id = body.get("job_id")
        if job_id is None:
            return JsonResponse({"error": "job_id required"}, status=400)
        try:
            job = DiscoveredJob.objects.get(pk=int(job_id))
        except DiscoveredJob.DoesNotExist:
            return JsonResponse({"error": "job not found"}, status=404)
        if job.submission_unknown:
            return JsonResponse(
                {"error": "unknown submission state; manual reconciliation required"},
                status=409)
        if not can_transition(
                ApplicationState(job.status),
                ApplicationState.QUEUED):
            return JsonResponse(
                {"error": f"cannot retry from {job.status}"},
                status=409)
        from apps.discovery import queue as discovery_queue

        ok = discovery_queue.release(
            job.pk, status=ApplicationState.QUEUED.value,
            claimed_by=job.claimed_by)
        if not ok and job.claimed_by is None:
            DiscoveredJob.objects.filter(pk=job.pk).update(
                status=ApplicationState.QUEUED.value)
            ok = True
        job.refresh_from_db()
        return JsonResponse({
            "job_id": job.pk,
            "status": job.status,
            "retried": bool(ok),
        })


urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("recent-runs/", AdminRecentRunsView.as_view(), name="admin-recent-runs"),
    path("discovery-overview/", AdminDiscoveryOverviewView.as_view(), name="admin-discovery-overview"),
    path("discovery-runs/", AdminDiscoveryRunsView.as_view(), name="admin-discovery-runs"),
    path("application-review/", AdminApplicationReviewView.as_view(), name="admin-application-review"),
    path("approve-application/", AdminApproveApplicationView.as_view(), name="admin-approve-application"),
    path("retry-application/", AdminRetryApplicationView.as_view(), name="admin-retry-application"),
]
