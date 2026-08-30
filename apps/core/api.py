"""Small API utilities shared by the dashboard-layer apps.

``api`` decorates JSON views so they can raise :class:`ApiError` and get
FastAPI-style JSON error bodies (``{"detail": ...}``) without repeating
try/except blocks everywhere.
"""

from __future__ import annotations

import functools
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from django.http import HttpRequest, HttpResponse, JsonResponse

from .layout import BACKUP_DIR


class ApiError(Exception):
    """Raise inside an ``@api``-decorated view to return a JSON error."""

    def __init__(self, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status = status


def api(fn: Callable) -> Callable:
    """Wrap a view: catch ApiError, always return an HttpResponse."""

    @functools.wraps(fn)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        try:
            return fn(request, *args, **kwargs)
        except ApiError as exc:
            return JsonResponse({"detail": exc.detail}, status=exc.status)

    return wrapper


def dispatch_methods(methods: dict[str, Callable]) -> Callable:
    """Route one URL path to different views by HTTP method.

    ``methods`` maps uppercase verbs (GET/POST/PUT/DELETE) to already
    ``@api``-decorated views; unmatched verbs get a 405 JSON error with
    an Allow header. Preserves legacy API shapes such as
    ``GET`` + ``PUT /api/config/search``.
    """

    @functools.wraps(next(iter(methods.values())))
    def router(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        handler = methods.get(request.method)
        if handler is None:
            allowed = ", ".join(sorted(methods))
            response = JsonResponse(
                {"detail": f"method {request.method} not allowed"}, status=405
            )
            response["Allow"] = allowed
            return response
        return handler(request, *args, **kwargs)

    return router


def body_json(request: HttpRequest) -> Any:
    """Parse the request body as JSON; raise ApiError on garbage."""
    try:
        return json.loads(request.body.decode("utf-8") or "null")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ApiError(f"invalid JSON body: {exc}", status=400)


def query_int(
    request: HttpRequest,
    name: str,
    default: int,
    ge: int | None = None,
    le: int | None = None,
) -> int:
    raw = request.GET.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(f"{name} must be an integer", status=400)
    if ge is not None and value < ge:
        raise ApiError(f"{name} must be >= {ge}", status=400)
    if le is not None and value > le:
        raise ApiError(f"{name} must be <= {le}", status=400)
    return value


def query_str(request: HttpRequest, name: str) -> str | None:
    raw = request.GET.get(name)
    return raw if raw else None


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def iso_from_timestamp(ts: float | None) -> str | None:
    return (
        datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else None
    )


def parse_ts(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def read_json_list(path: Path) -> list[dict]:
    """Tolerant loader for JSON-array log files (applied/outreach)."""
    if not path.exists():
        return []
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def backup_and_write(path: Path, content: str) -> str:
    """Backup then atomically replace ``path``; returns the backup name."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_name = f"{path.name}.{datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
    if path.exists():
        shutil.copy2(path, BACKUP_DIR / backup_name)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)
    return backup_name


ERROR_LINE_RE = re.compile(
    r"error|exception|traceback|failed|critical|warn", re.I
)


def read_log_tail(
    path: Path,
    lines: int,
    error_scan_limit: int | None,
    max_error_lines: int,
) -> tuple[list[str], list[str]]:
    """Return ``(tail, error_lines)`` for a log file.

    ``error_scan_limit`` bounds how much of the file is scanned for
    error lines (None = whole file); ``max_error_lines`` caps how many
    are returned.
    """
    content = path.read_text(encoding="utf-8", errors="replace")
    all_lines = content.splitlines()
    tail = all_lines[-lines:]
    scan_window = all_lines if error_scan_limit is None else all_lines[-error_scan_limit:]
    error_lines = [
        ln for ln in scan_window if ERROR_LINE_RE.search(ln)
    ][-max_error_lines:]
    return tail, error_lines
