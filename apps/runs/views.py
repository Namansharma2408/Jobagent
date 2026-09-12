"""Agent run control: start, stop, status.

Port of the FastAPI ``/api/run/*`` endpoints. A module-level
:class:`RunState` singleton guarded by a lock tracks the spawned agent
process; logs stream to ``logs/run_dashboard_<ts>.log``.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from django import forms
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.core.api import ApiError, api, body_json, iso_from_timestamp, query_int, read_log_tail
from apps.core.layout import AVAILABLE_BOARDS, LOGS_DIR, ROOT


class RunState:
    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None
        self.started_at: float | None = None
        self.command: list[str] = []
        self.log_file: Path | None = None
        self.lock = threading.Lock()
        self.last_exit_code: int | None = None
        self.last_finished_at: float | None = None


class RunForm(forms.Form):
    boards = forms.MultipleChoiceField(
        choices=[(b, b) for b in AVAILABLE_BOARDS],
        initial=["linkedin"],
        widget=forms.CheckboxSelectMultiple(attrs={"class": "board-check"}),
    )
    career_pages = forms.BooleanField(required=False, label="Apply on career pages (config list)")
    outreach = forms.BooleanField(required=False, label="HR outreach on LinkedIn")
    headless = forms.BooleanField(required=False, label="Headless browser")
    auto_submit = forms.BooleanField(required=False, label="Auto-submit applications", initial=True)
    limit = forms.IntegerField(required=False, min_value=0, help_text="0 = unlimited (use search_config default)")
    career_url = forms.URLField(required=False, widget=forms.TextInput(attrs={"placeholder": "https://... careers URL"}), help_text="Optional: single career page URL")
    
    def __init__(self, data=None, initial=None):
        super().__init__(data=data, initial=initial)
        self.fields["boards"].initial = initial.get("boards", ["linkedin"]) if initial else ["linkedin"]
        if initial:
            for field_name, default_value in initial.items():
                if field_name in self.fields and not data:
                    self.fields[field_name].initial = default_value
    
    def clean_boards(self):
        boards = self.cleaned_data["boards"]
        invalid_boards = [b for b in boards if b not in AVAILABLE_BOARDS]
        if invalid_boards:
            raise forms.ValidationError(f"Invalid boards: {invalid_boards}")
        return boards
    
    def clean_limit(self):
        limit = self.cleaned_data["limit"]
        if limit is not None and limit < 0:
            raise forms.ValidationError("limit must be >= 0 (0 = unlimited)")
        return limit
    
    def to_api_payload(self):
        payload = {
            "boards": self.cleaned_data.get("boards", []),
            "career_pages": self.cleaned_data.get("career_pages", False),
            "outreach": self.cleaned_data.get("outreach", False),
            "headless": self.cleaned_data.get("headless", False),
            "auto_submit": self.cleaned_data.get("auto_submit", True),
        }
        career_url = self.cleaned_data.get("career_url")
        if career_url:
            payload["career_url"] = career_url
        limit = self.cleaned_data.get("limit")
        if limit is not None:
            if limit == 0:
                payload["limit"] = None  # unlimited
            else:
                payload["limit"] = limit
        return payload


RUN = RunState()


def _run_log_path() -> Path:
    LOGS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return LOGS_DIR / f"run_dashboard_{ts}.log"


def _build_command(payload: dict) -> list[str]:
    boards_raw = payload.get("boards") or []
    if not isinstance(boards_raw, list):
        raise ApiError("boards must be a list", status=400)
    boards = [str(b).strip().lower() for b in boards_raw if b and str(b).strip()]
    for board in boards:
        if board not in AVAILABLE_BOARDS:
            raise ApiError(f"unknown board: {board}", status=400)

    cmd = [sys.executable, "-u", "main.py", "--boards", ",".join(boards) if boards else ""]
    career_url = payload.get("career_url")
    if career_url:
        cmd += ["--career-url", str(career_url).strip()]
    elif payload.get("career_pages"):
        cmd.append("--career-pages")
    if payload.get("outreach"):
        cmd.append("--outreach")
    if payload.get("headless"):
        cmd.append("--headless")
    auto_submit = payload.get("auto_submit", True)
    if auto_submit:
        cmd.append("--auto-submit")
    limit = payload.get("limit")
    if limit is not None:
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            raise ApiError("limit must be an integer", status=400)
        if limit < 0:
            raise ApiError("limit must be >= 0 (0 = unlimited)", status=400)
        cmd += ["--limit", str(limit)]
    return cmd


@csrf_exempt
@api
def run_start(request: HttpRequest) -> JsonResponse:
    # Handle both JSON (from JS) and form-encoded data
    if request.content_type == "application/json":
        payload = body_json(request)
    else:
        form = RunForm(request.POST or None)
        if not form.is_valid():
            raise ApiError(f"Invalid run configuration: {form.errors.as_json()}", status=400)
        payload = form.to_api_payload()

    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)

    with RUN.lock:
        if RUN.process is not None and RUN.process.poll() is None:
            raise ApiError("A run is already active. Stop it first.", status=409)
        if not (
            payload.get("boards")
            or payload.get("career_pages")
            or payload.get("career_url")
            or payload.get("outreach")
        ):
            raise ApiError(
                "Select at least one board or enable career pages / outreach.",
                status=400,
            )

        cmd = _build_command(payload)
        log_path = _run_log_path()
        env = {**os.environ, "PYTHONUNBUFFERED": "1"}
        try:
            RUN.process = subprocess.Popen(
                cmd,
                cwd=str(ROOT),
                stdout=open(log_path, "a", encoding="utf-8"),
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
            )
        except OSError as exc:
            raise ApiError(f"failed to launch agent: {exc}", status=500)

        RUN.started_at = time.time()
        RUN.command = cmd
        RUN.log_file = log_path
        RUN.last_exit_code = None

    return JsonResponse(
        {
            "started": True,
            "pid": RUN.process.pid,
            "command": cmd,
            "log_file": log_path.name,
        }
    )


@csrf_exempt
@api
def run_stop(request: HttpRequest) -> JsonResponse:
    with RUN.lock:
        proc = RUN.process
        if proc is None or proc.poll() is not None:
            return JsonResponse({"stopped": False, "detail": "no active run"})
        try:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        except OSError as exc:
            raise ApiError(f"failed to stop: {exc}", status=500)
        RUN.last_exit_code = proc.returncode
        RUN.last_finished_at = time.time()
        return JsonResponse({"stopped": True, "exit_code": proc.returncode})


@api
def run_status(request: HttpRequest) -> JsonResponse:
    lines = query_int(request, "lines", default=120, ge=10, le=1000)

    with RUN.lock:
        proc = RUN.process
        running = proc is not None and proc.poll() is None
        exit_code = None
        if proc is not None and proc.poll() is not None:
            exit_code = proc.returncode
            RUN.last_exit_code = exit_code
            RUN.last_finished_at = time.time()
        started_at = RUN.started_at
        command = list(RUN.command)
        log_name = RUN.log_file.name if RUN.log_file else None
        last_exit_code = RUN.last_exit_code

    tail: list[str] = []
    error_lines: list[str] = []
    if log_name:
        path = LOGS_DIR / log_name
        if path.exists():
            try:
                tail, error_lines = read_log_tail(path, lines, None, 50)
            except OSError:
                pass

    return JsonResponse(
        {
            "running": running,
            "exit_code": exit_code,
            "last_exit_code": last_exit_code,
            "started_at": (
                datetime.fromtimestamp(started_at, tz=timezone.utc).isoformat()
                if started_at
                else None
            ),
            "elapsed_seconds": (
                round(time.time() - started_at, 1) if started_at and running else None
            ),
            "command": command,
            "log_file": log_name,
            "lines": tail,
            "error_lines": error_lines,
        }
    )
