"""Admin API endpoints for dashboard overview."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from django.http import JsonResponse
from django.urls import path
from django.views import View

from apps.applications.models import Application
from apps.configs.models import AgentRun, AgentRun as AgentRunModel
from apps.notifications.models import PendingUserQuestion
from apps.configs.models import ProcessedJob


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


urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("recent-runs/", AdminRecentRunsView.as_view(), name="admin-recent-runs"),
]