from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.http import HttpResponseRedirect,JsonResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from apps.applications.models import Application
from apps.notifications.models import PendingUserQuestion
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from .models import (
    AgentError,
    AgentRun,
    CareerPage,
    JobAgentConfig,
    ProcessedJob,
    SearchKeyword,
    SearchRunStat,
)


# ---------------------------------------------------------------------------
# ADMIN RUNNER
# ---------------------------------------------------------------------------

class AdminRunController:
    """
    Local development runner for Django Admin.

    Intentionally supports one active subprocess per Django process.
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.process: subprocess.Popen | None = None
        self.run_id: int | None = None


ADMIN_RUNNER = AdminRunController()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _log_path(run_id: int) -> Path:
    from apps.core.layout import LOGS_DIR

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return LOGS_DIR / f"run_admin_{run_id}_{timestamp}.log"


def _build_run_command(run: AgentRun) -> list[str]:
    """
    Translate AgentRun runtime options into main.py CLI arguments.

    Search configuration itself is read by main.py from the canonical
    Django-backed configuration.
    """

    boards = run.requested_boards or ["linkedin"]

    command = [
        sys.executable,
        "-u",
        "main.py",
        "--boards",
        ",".join(boards),
    ]

    if run.career_url:
        command.extend(
            [
                "--career-url",
                run.career_url,
            ]
        )
    elif run.career_pages_enabled:
        command.append("--career-pages")

    if run.outreach_enabled:
        command.append("--outreach")

    if run.headless:
        command.append("--headless")

    if run.auto_submit:
        command.append("--auto-submit")

    max_applications = (
        run.config_snapshot.get(
            "max_applications_per_run"
        )
        if run.config_snapshot
        else None
    )

    if max_applications:
        command.extend(
            [
                "--limit",
                str(max_applications),
            ]
        )

    return command


def _start_agent_process(run_id: int) -> None:
    close_old_connections()

    try:
        run = AgentRun.objects.get(pk=run_id)
    except AgentRun.DoesNotExist:
        return

    log_path = _log_path(run_id)

    try:
        command = _build_run_command(run)

        environment = {
            **os.environ,
            "PYTHONUNBUFFERED": "1",
        }

        with open(
            log_path,
            "a",
            encoding="utf-8",
        ) as log_file:

            process = subprocess.Popen(
                command,
                cwd=str(_repo_root()),
                stdout=log_file,
                stderr=subprocess.STDOUT,
                env=environment,
                start_new_session=True,
            )

        with ADMIN_RUNNER.lock:
            ADMIN_RUNNER.process = process
            ADMIN_RUNNER.run_id = run_id

        run.log_file = log_path.name

        run.status = AgentRun.Status.RUNNING

        run.save(
            update_fields=[
                "log_file",
                "status",
            ]
        )

        exit_code = process.wait()

        run.finished_at = datetime.now(timezone.utc)
        run.exit_code = exit_code

        run.status = (
            AgentRun.Status.COMPLETED
            if exit_code == 0
            else AgentRun.Status.FAILED
        )

        run.save(
            update_fields=[
                "finished_at",
                "exit_code",
                "status",
            ]
        )

    except Exception as exc:

        try:
            run.finished_at = datetime.now(timezone.utc)
            run.status = AgentRun.Status.FAILED
            run.save(
                update_fields=[
                    "finished_at",
                    "status",
                ]
            )

            AgentError.objects.create(
                run=run,
                component="admin_runner",
                severity=AgentError.Severity.CRITICAL,
                exception_type=type(exc).__name__,
                message=str(exc),
            )

        except Exception:
            pass

    finally:

        with ADMIN_RUNNER.lock:

            ADMIN_RUNNER.process = None
            ADMIN_RUNNER.run_id = None

        close_old_connections()


def _launch_run(run: AgentRun) -> bool:
    """
    Launch exactly one Admin-controlled run.
    """

    with ADMIN_RUNNER.lock:

        if (
            ADMIN_RUNNER.process is not None
            and ADMIN_RUNNER.process.poll() is None
        ):
            return False

        ADMIN_RUNNER.run_id = run.pk

    thread = threading.Thread(
        target=_start_agent_process,
        args=(run.pk,),
        daemon=True,
        name=f"jobagent-run-{run.pk}",
    )

    thread.start()

    return True


def _create_run_from_config() -> AgentRun:
    """Create a new LinkedIn run using the current configuration."""

    config = JobAgentConfig.get_config()

    snapshot = {
        field.name: getattr(config, field.name)
        for field in config._meta.fields
        if field.name not in {
            "id",
            "created_at",
            "updated_at",
        }
    }

    run = AgentRun.objects.create(
        status=AgentRun.Status.IDLE,
        requested_boards=["linkedin"],

        # Headful browser
        headless=False,

        auto_submit=bool(config.auto_submit),

        career_pages_enabled=False,
        career_url="",
        outreach_enabled=False,

        config_snapshot=snapshot,
    )

    return run

# ---------------------------------------------------------------------------
# JOB AGENT CONFIGURATION
# ---------------------------------------------------------------------------

@admin.register(JobAgentConfig)
class JobAgentConfigAdmin(admin.ModelAdmin):

    save_on_top = True

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Search Targets",
            {
                "fields": (
                    "keywords",
                    "location",
                ),
                "description": (
                    "The agent searches every enabled keyword against "
                    "this location."
                ),
            },
        ),
        (
            "Job Filters",
            {
                "fields": (
                    "easy_apply_only",
                    "allow_external_applications",
                    "job_types",
                    "min_salary",
                    "experience_levels",
                    "date_posted",
                    "workplace_types",
                    "industries",
                ),
                "description": (
                    "Leave list filters empty to avoid over-filtering. "
                    "For maximum discovery, keep only the filters you "
                    "actually require."
                ),
            },
        ),
        (
            "Discovery Strategy",
            {
                "fields": (
                    "max_pages_per_keyword",
                    "max_jobs_per_company",
                    "max_jobs_to_discover",
                    "prioritize_easy_apply",
                    "skip_processed_jobs",
                ),
                "description": (
                    "Controls how aggressively the agent discovers jobs."
                ),
            },
        ),
        (
            "Application Strategy",
            {
                "fields": (
                    "auto_submit",
                    "max_applications_per_run",
                    "max_applications_per_day",
                    "max_applications_per_company",
                    "target_confirmed_applications",
                    "max_attempts_per_run",
                ),
                "description": (
                    "Controls application throughput. "
                    "max_attempts is the discovery/application attempt ceiling; "
                    "target_confirmed controls the desired successful count."
                ),
            },
        ),
        (
            "Human-in-the-Loop",
            {
                "fields": (
                    "telegram_enabled",
                    "pause_on_unresolved_question",
                    "use_telegram_hitl",
                    "allow_ai_generated_answers",
                    "use_knowledge_base_answers",
                    "max_agent_steps_per_job",
                ),
            },
        ),
        (
            "Remote",
            {
                "fields": (
                    "remote_only",
                ),
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def has_add_permission(self, request):
        return not JobAgentConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(
        self,
        request,
        extra_context=None,
    ):
        config = JobAgentConfig.get_config()

        return HttpResponseRedirect(
            reverse(
                "admin:configs_jobagentconfig_change",
                args=[config.pk],
            )
        )


# ---------------------------------------------------------------------------
# KEYWORDS
# ---------------------------------------------------------------------------

@admin.register(SearchKeyword)
class SearchKeywordAdmin(admin.ModelAdmin):

    list_display = (
        "keyword",
        "enabled",
        "priority",
        "times_used",
        "new_jobs_found",
        "duplicate_jobs_found",
        "unique_ratio",
        "last_used_at",
    )

    list_filter = (
        "enabled",
    )

    search_fields = (
        "keyword",
    )

    list_editable = (
        "enabled",
        "priority",
    )

    ordering = (
        "-priority",
        "keyword",
    )

    readonly_fields = (
        "times_used",
        "new_jobs_found",
        "duplicate_jobs_found",
        "last_used_at",
        "created_at",
        "updated_at",
    )

    actions = (
        "enable_selected",
        "disable_selected",
        "reset_statistics",
    )

    @admin.display(
        description="Unique"
    )
    def unique_ratio(self, obj):

        ratio = obj.unique_job_ratio

        return format_html(
            '<span style="font-weight:600;">{:.1%}</span>',
            ratio,
        )

    @admin.action(
        description="Enable selected keywords"
    )
    def enable_selected(
        self,
        request,
        queryset,
    ):
        queryset.update(enabled=True)

    @admin.action(
        description="Disable selected keywords"
    )
    def disable_selected(
        self,
        request,
        queryset,
    ):
        queryset.update(enabled=False)

    @admin.action(
        description="Reset keyword statistics"
    )
    def reset_statistics(
        self,
        request,
        queryset,
    ):
        queryset.update(
            times_used=0,
            new_jobs_found=0,
            duplicate_jobs_found=0,
            last_used_at=None,
        )


# ---------------------------------------------------------------------------
# SEARCH STATS
# ---------------------------------------------------------------------------

class SearchRunStatInline(admin.TabularInline):

    model = SearchRunStat

    extra = 0

    can_delete = False

    readonly_fields = (
        "keyword",
        "raw_count",
        "new_count",
        "duplicate_count",
        "unique_companies",
        "easy_apply_count",
        "rejected_non_remote",
        "capped_by_company",
        "created_at",
    )

    ordering = (
        "-new_count",
    )


@admin.register(SearchRunStat)
class SearchRunStatAdmin(admin.ModelAdmin):

    list_display = (
        "run",
        "keyword",
        "raw_count",
        "new_count",
        "duplicate_count",
        "unique_companies",
        "easy_apply_count",
        "rejected_non_remote",
        "capped_by_company",
        "unique_ratio",
    )

    list_filter = (
        "keyword",
    )

    search_fields = (
        "keyword",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = (
        "-run__started_at",
        "-new_count",
    )

    @admin.display(
        description="Unique"
    )
    def unique_ratio(self, obj):
        return f"{obj.unique_job_ratio:.1%}"
    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False

# ---------------------------------------------------------------------------
# PROCESSED JOBS
# ---------------------------------------------------------------------------

@admin.register(ProcessedJob)
class ProcessedJobAdmin(admin.ModelAdmin):

    list_display = (
        "job_id",
        "board",
        "title_display",
        "company",
        "status_display",
        "search_keyword",
        "first_seen_at",
        "last_seen_at",
    )

    list_filter = (
        "status",
        "board",
        "search_keyword",
        "first_seen_at",
    )

    search_fields = (
        "job_id",
        "title",
        "company",
        "url",
        "search_keyword",
    )

    ordering = (
        "-first_seen_at",
    )

    date_hierarchy = "first_seen_at"

    readonly_fields = (
        "first_seen_at",
        "last_seen_at",
        "applied_at",
    )

    actions = (
        "reset_to_discovered",
        "mark_skipped",
    )

    @admin.display(
        description="Title"
    )
    def title_display(self, obj):
        return obj.title or "—"

    @admin.display(
        description="Status"
    )
    def status_display(self, obj):

        return format_html(
            "<strong>{}</strong>",
            obj.get_status_display(),
        )

    @admin.action(
        description="Reset selected jobs to discovered"
    )
    def reset_to_discovered(
        self,
        request,
        queryset,
    ):

        count = queryset.update(
            status=ProcessedJob.Status.DISCOVERED,
            applied_at=None,
        )

        self.message_user(
            request,
            f"Reset {count} job(s).",
            messages.SUCCESS,
        )

    @admin.action(
        description="Mark selected jobs as skipped"
    )
    def mark_skipped(
        self,
        request,
        queryset,
    ):

        count = queryset.update(
            status=ProcessedJob.Status.SKIPPED,
        )

        self.message_user(
            request,
            f"Marked {count} job(s) as skipped.",
            messages.SUCCESS,
        )


# ---------------------------------------------------------------------------
# AGENT RUNS
# ---------------------------------------------------------------------------

@admin.register(AgentRun)
class AgentRunAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "status_display",
        "started_at",
        "finished_at",
        "duration_display",
        "jobs_discovered",
        "applications_attempted",
        "applications_submitted",
        "applications_failed",
        "questions_waiting",
        "error_count",
        "run_controls",
    )

    list_filter = (
        "status",
        "headless",
        "auto_submit",
        "started_at",
    )

    search_fields = (
        "log_file",
    )

    ordering = (
        "-started_at",
    )

    date_hierarchy = "started_at"

    readonly_fields = (
        "started_at",
        "finished_at",
        "config_snapshot",
        "duration_display",
        "log_file",
    )

    inlines = (
        SearchRunStatInline,
    )

    fieldsets = (
        (
            "Status",
            {
                "fields": (
                    "status",
                    "started_at",
                    "finished_at",
                    "duration_display",
                    "exit_code",
                )
            },
        ),
        (
            "Runtime",
            {
                "fields": (
                    "requested_boards",
                    "headless",
                    "auto_submit",
                    "career_pages_enabled",
                    "career_url",
                    "outreach_enabled",
                )
            },
        ),
        (
            "Results",
            {
                "fields": (
                    "applications_attempted",
                    "applications_submitted",
                    "applications_failed",
                    "jobs_discovered",
                    "jobs_skipped",
                    "questions_waiting",
                    "error_count",
                )
            },
        ),
        (
            "Configuration Snapshot",
            {
                "fields": (
                    "config_snapshot",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
        (
            "Log",
            {
                "fields": (
                    "log_file",
                )
            },
        ),
    )

    change_form_template = "admin/config/agentrun/change_form.html"

    @admin.display(
        description="Status"
    )
    def status_display(self, obj):

        return format_html(
            "<strong>{}</strong>",
            obj.get_status_display(),
        )

    @admin.display(
        description="Duration"
    )
    def duration_display(self, obj):

        duration = obj.duration_seconds

        if duration is None:
            return "—"

        if duration < 60:
            return f"{duration:.0f}s"

        if duration < 3600:
            return f"{duration / 60:.1f}m"

        return f"{duration / 3600:.1f}h"

    @admin.display(
        description="Controls"
    )
    def run_controls(self, obj):

        if (
            ADMIN_RUNNER.process is not None
            and ADMIN_RUNNER.run_id == obj.pk
            and ADMIN_RUNNER.process.poll() is None
        ):

            return format_html(
                '<span style="color:#b91c1c;font-weight:600;">RUNNING</span>'
            )

        return format_html(
            '<a class="button" href="{}">Open</a>',
            reverse(
                "admin:configs_agentrun_change",
                args=[obj.pk],
            ),
        )

    def get_urls(self):
        urls = super().get_urls()

        custom = [
            path(
                "<int:object_id>/start/",
                self.admin_site.admin_view(
                    self.start_run_view
                ),
                name="configs_agentrun_start",
            ),
            path(
                "<int:object_id>/stop/",
                self.admin_site.admin_view(
                    self.stop_run_view
                ),
                name="configs_agentrun_stop",
            ),
            path(
                "dashboard/start/",
                self.admin_site.admin_view(
                    self.start_new_run_view
                ),
                name="configs_agentrun_dashboard_start",
            ),
            path(
                "dashboard/overview/",
                self.admin_site.admin_view(
                    self.dashboard_overview_view
                ),
                name="configs_agentrun_dashboard_overview",
            ),
            path(
                "dashboard/recent-runs/",
                self.admin_site.admin_view(
                    self.dashboard_recent_runs_view
                ),
                name="configs_agentrun_dashboard_recent_runs",
            ),
        ]

        return custom + urls


    def start_run_view(
        self,
        request,
        object_id,
    ):

        if request.method != "POST":
            return HttpResponseRedirect(
                reverse(
                    "admin:configs_agentrun_change",
                    args=[object_id],
                )
            )

        run = self.get_object(
            request,
            object_id,
        )

        if run is None:
            self.message_user(
                request,
                "Run does not exist.",
                messages.ERROR,
            )
            return HttpResponseRedirect(
                reverse(
                    "admin:configs_agentrun_changelist"
                )
            )

        if not _launch_run(run):
            self.message_user(
                request,
                "Another JobAgent run is already running.",
                messages.WARNING,
            )

        else:

            self.message_user(
                request,
                f"Run #{run.pk} started.",
                messages.SUCCESS,
            )

        return HttpResponseRedirect(
            reverse(
                "admin:configs_agentrun_change",
                args=[run.pk],
            )
        )

    def stop_run_view(
        self,
        request,
        object_id,
    ):

        if request.method != "POST":
            return HttpResponseRedirect(
                reverse(
                    "admin:configs_agentrun_change",
                    args=[object_id],
                )
            )

        run = self.get_object(
            request,
            object_id,
        )

        if run is None:
            return HttpResponseRedirect(
                reverse(
                    "admin:configs_agentrun_changelist"
                )
            )

        with ADMIN_RUNNER.lock:

            process = ADMIN_RUNNER.process
            running_id = ADMIN_RUNNER.run_id

            if (
                process is None
                or running_id != run.pk
                or process.poll() is not None
            ):

                self.message_user(
                    request,
                    "No active Admin-controlled process exists for this run.",
                    messages.WARNING,
                )

            else:

                try:
                    run.status = AgentRun.Status.STOPPING
                    run.save(
                        update_fields=[
                            "status",
                        ]
                    )

                    process.terminate()

                    self.message_user(
                        request,
                        f"Stop requested for run #{run.pk}.",
                        messages.SUCCESS,
                    )

                except OSError as exc:

                    self.message_user(
                        request,
                        str(exc),
                        messages.ERROR,
                    )

        return HttpResponseRedirect(
            reverse(
                "admin:configs_agentrun_change",
                args=[run.pk],
            )
        )

    def has_add_permission(
        self,
        request,
    ):
        return False

    def has_delete_permission(
        self,
        request,
        obj=None,
    ):
        return False

    def dashboard_overview_view(self, request):
        """Return live dashboard summary and current configuration."""

        from datetime import timedelta
        from django.utils import timezone

        now = timezone.now()

        today = now - timedelta(
            hours=now.hour,
            minutes=now.minute,
            seconds=now.second,
            microseconds=now.microsecond,
        )

        config = JobAgentConfig.get_config()

        running_run = (
            AgentRun.objects
            .filter(
                status__in=[
                    AgentRun.Status.RUNNING,
                    AgentRun.Status.STOPPING,
                ]
            )
            .order_by("-started_at")
            .first()
        )

        applications_today = Application.objects.filter(
            created_at__gte=today
        )

        pending_hitl = PendingUserQuestion.objects.filter(
            status=PendingUserQuestion.Status.PENDING
        ).count()

        return JsonResponse(
            {
                "agent_status": (
                    "RUNNING"
                    if running_run
                    else "IDLE"
                ),

                "current_run": (
                    {
                        "id": running_run.id,
                        "status": running_run.status,
                    }
                    if running_run
                    else None
                ),

                "applications_today": applications_today.count(),

                "successful_today": applications_today.filter(
                    status="applied"
                ).count(),

                "failed_today": applications_today.filter(
                    status="failed"
                ).count(),

                "pending_hitl": pending_hitl,

                "jobs_discovered_today": ProcessedJob.objects.filter(
                    first_seen_at__gte=today
                ).count(),

                "jobs_skipped_today": ProcessedJob.objects.filter(
                    first_seen_at__gte=today,
                    status=ProcessedJob.Status.SKIPPED,
                ).count(),

                # Current LinkedIn configuration
                "config": {
                    "easy_apply_only": config.easy_apply_only,
                    "remote_only": config.remote_only,
                    "auto_submit": config.auto_submit,
                    "max_applications_per_run": (
                        config.max_applications_per_run
                    ),
                    "max_attempts_per_run": (
                        config.max_attempts_per_run
                    ),
                    "location": config.location,
                },
            }
        )
    

    def dashboard_recent_runs_view(self, request):
        """Return recent JobAgent runs for the dashboard."""

        runs = (
            AgentRun.objects
            .order_by("-started_at")
            .all()[:10]
        )

        data = []

        for run in runs:

            if run.status == AgentRun.Status.RUNNING:
                status_color = "#22c55e"
            elif run.status == AgentRun.Status.COMPLETED:
                status_color = "#3b82f6"
            elif run.status == AgentRun.Status.FAILED:
                status_color = "#ef4444"
            elif run.status == AgentRun.Status.STOPPING:
                status_color = "#f59e0b"
            else:
                status_color = "#94a3b8"

            duration = run.duration_seconds

            if duration is None:
                duration_display = "—"
            elif duration < 60:
                duration_display = f"{duration:.0f}s"
            elif duration < 3600:
                duration_display = f"{duration / 60:.1f}m"
            else:
                duration_display = f"{duration / 3600:.1f}h"

            data.append(
                {
                    "id": run.id,
                    "status": run.status,
                    "status_display": run.get_status_display(),
                    "status_color": status_color,
                    "started_at": run.started_at.strftime(
                        "%d %b %Y, %H:%M"
                    ),
                    "duration": duration_display,
                    "applications_attempted": run.applications_attempted,
                    "applications_submitted": run.applications_submitted,
                    "applications_failed": run.applications_failed,
                    "jobs_discovered": run.jobs_discovered,
                    "questions_waiting": run.questions_waiting,
                    "admin_url": reverse(
                        "admin:configs_agentrun_change",
                        args=[run.pk],
                    ),
                }
            )

        return JsonResponse(
            {
                "runs": data,
            }
        )
        
    def start_new_run_view(self, request):
        """Create a fresh run from current configuration and start it."""

        if request.method != "POST":
            return HttpResponseRedirect(
                reverse("admin:index")
            )

        with ADMIN_RUNNER.lock:
            if (
                ADMIN_RUNNER.process is not None
                and ADMIN_RUNNER.process.poll() is None
            ):
                self.message_user(
                    request,
                    "A JobAgent run is already running.",
                    messages.WARNING,
                )
                return HttpResponseRedirect(
                    reverse("admin:index")
                )

        try:
            run = _create_run_from_config()
        except Exception as exc:
            self.message_user(
                request,
                f"Could not create run: {exc}",
                messages.ERROR,
            )
            return HttpResponseRedirect(
                reverse("admin:index")
            )

        if not _launch_run(run):
            self.message_user(
                request,
                "Another JobAgent run started before this run could launch.",
                messages.WARNING,
            )
            return HttpResponseRedirect(
                reverse("admin:index")
            )

        self.message_user(
            request,
            f"LinkedIn JobAgent run #{run.pk} started.",
            messages.SUCCESS,
        )

        return HttpResponseRedirect(
            reverse("admin:index")
        )
    # apps/configs/admin.py

def dashboard_start_view(self, request):
    if request.method != "POST":
        return HttpResponseRedirect(
            reverse("admin:index")
        )

    run = _create_run_from_config()

    if not _launch_run(run):
        run.status = AgentRun.Status.FAILED
        run.save(update_fields=["status"])

        self.message_user(
            request,
            "Another JobAgent run is already running.",
            messages.WARNING,
        )
    else:
        self.message_user(
            request,
            f"Run #{run.pk} started.",
            messages.SUCCESS,
        )

    return HttpResponseRedirect(
        reverse("admin:index")
    )
    
# ---------------------------------------------------------------------------
# ERRORS
# ---------------------------------------------------------------------------

@admin.register(AgentError)
class AgentErrorAdmin(admin.ModelAdmin):

    list_display = (
        "timestamp",
        "run",
        "component",
        "severity_display",
        "exception_type",
        "message_display",
    )

    list_filter = (
        "severity",
        "component",
        "timestamp",
    )

    search_fields = (
        "message",
        "exception_type",
        "stacktrace",
        "company",
        "title",
    )

    ordering = (
        "-timestamp",
    )

    date_hierarchy = "timestamp"

    readonly_fields = (
        "timestamp",
        "stacktrace_display",
    )

    fieldsets = (
        (
            "Error",
            {
                "fields": (
                    "run",
                    "timestamp",
                    "component",
                    "severity",
                    "exception_type",
                    "message",
                )
            },
        ),
        (
            "Job Context",
            {
                "fields": (
                    "job_id",
                    "company",
                    "title",
                    "url",
                )
            },
        ),
        (
            "Stacktrace",
            {
                "fields": (
                    "stacktrace_display",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )

    @admin.display(
        description="Severity"
    )
    def severity_display(self, obj):
        return format_html(
            "<strong>{}</strong>",
            obj.get_severity_display(),
        )

    @admin.display(
        description="Message"
    )
    def message_display(self, obj):
        return obj.message[:120] + (
            "..."
            if len(obj.message) > 120
            else ""
        )

    @admin.display(
        description="Stacktrace"
    )
    def stacktrace_display(self, obj):

        if not obj.stacktrace:
            return "—"

        return mark_safe(
            "<pre style='white-space:pre-wrap;'>"
            f"{obj.stacktrace}"
            "</pre>"
        )


# ---------------------------------------------------------------------------
# CAREER PAGES
# ---------------------------------------------------------------------------

@admin.register(CareerPage)
class CareerPageAdmin(admin.ModelAdmin):

    list_display = (
        "url",
        "enabled",
        "comment_display",
        "last_checked_at",
        "last_job_found_at",
    )

    list_filter = (
        "enabled",
        "last_checked_at",
    )

    search_fields = (
        "url",
        "comment",
    )

    list_editable = (
        "enabled",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "last_checked_at",
        "last_job_found_at",
    )

    ordering = (
        "-created_at",
    )

    @admin.display(
        description="Comment"
    )
    def comment_display(self, obj):

        if not obj.comment:
            return "—"

        return obj.comment[:80] + (
            "..."
            if len(obj.comment) > 80
            else ""
        )
    def has_module_permission(self, request):
        return False