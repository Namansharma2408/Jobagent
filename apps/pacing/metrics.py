"""In-process metrics with optional export to the existing
observability collector."""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any

METRIC_NAMES = (
    "jobs_discovered",
    "jobs_filtered",
    "applications_queued",
    "applications_started",
    "applications_completed",
    "applications_failed",
    "applications_requiring_human_review",
    "applications_blocked",
    "rate_limit_events",
    "captcha_events",
    "verification_events",
    "retry_count",
    "duplicate_prevention_count",
    "provider_errors",
)


class MetricsRegistry:
    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        self._gauges: dict[str, float] = {}
        self._durations: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def increment(self, name: str, value: int = 1) -> None:
        with self._lock:
            self._counters[name] += value

    def record_duration(self, name: str, ms: float) -> None:
        with self._lock:
            self._durations[name].append(ms)

    def set_gauge(self, name: str, value: float) -> None:
        with self._lock:
            self._gauges[name] = value

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            averages = {
                name: (sum(vals) / len(vals) if vals else 0.0)
                for name, vals in self._durations.items()
            }
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "average_durations_ms": averages,
            }

    def export_counter(self, name: str, value: int = 1) -> None:
        try:
            from apps.observability.metrics import get_metrics_collector

            get_metrics_collector().increment(name, value)
        except Exception:
            pass


_registry: MetricsRegistry | None = None
_registry_lock = threading.Lock()


def get_metrics() -> MetricsRegistry:
    global _registry
    with _registry_lock:
        if _registry is None:
            _registry = MetricsRegistry()
        return _registry
