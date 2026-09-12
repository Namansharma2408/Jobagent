from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from apps.observability.events import ObservabilityEvent


@dataclass
class RecentEventBuffer:
    """Bounded ring buffer for recent events."""

    max_size: int = 1000
    _events: deque = field(default_factory=deque, init=False)
    _lock: threading.RLock = field(default_factory=threading.RLock, init=False)

    def __post_init__(self):
        self._events = deque(maxlen=self.max_size)

    def add(self, event: ObservabilityEvent) -> None:
        with self._lock:
            self._events.append(event)

    def add_many(self, events: list[ObservabilityEvent]) -> None:
        with self._lock:
            self._events.extend(events)

    def get_recent(self, count: int | None = None) -> list[ObservabilityEvent]:
        with self._lock:
            if count is None or count >= len(self._events):
                return list(self._events)
            return list(self._events)[-count:]

    def get_since(self, timestamp: float) -> list[ObservabilityEvent]:
        with self._lock:
            return [e for e in self._events if e.timestamp >= timestamp]

    def get_by_operation(self, operation: str, count: int | None = None) -> list[ObservabilityEvent]:
        with self._lock:
            result = [e for e in self._events if e.operation == operation]
            if count is not None and count < len(result):
                return result[-count:]
            return result

    def get_by_status(self, status: str, count: int | None = None) -> list[ObservabilityEvent]:
        with self._lock:
            result = [e for e in self._events if e.status.value == status]
            if count is not None and count < len(result):
                return result[-count:]
            return result

    def get_by_error_code(self, error_code: str, count: int | None = None) -> list[ObservabilityEvent]:
        with self._lock:
            result = [e for e in self._events if e.error_code and e.error_code.value == error_code]
            if count is not None and count < len(result):
                return result[-count:]
            return result

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._events)

    def __iter__(self):
        with self._lock:
            return iter(list(self._events))


# Global recent event buffer
_recent_buffer: RecentEventBuffer | None = None
_buffer_lock = threading.Lock()


def get_recent_buffer() -> RecentEventBuffer:
    global _recent_buffer
    if _recent_buffer is None:
        with _buffer_lock:
            if _recent_buffer is None:
                _recent_buffer = RecentEventBuffer(max_size=1000)
    return _recent_buffer


def reset_recent_buffer() -> None:
    global _recent_buffer
    with _buffer_lock:
        _recent_buffer = RecentEventBuffer(max_size=1000)


@dataclass
class TrendDataPoint:
    """Single trend data point for aggregation across runs."""

    run_id: str
    timestamp: float
    metric_name: str
    value: float
    labels: dict[str, str] = field(default_factory=dict)


class TrendAggregator:
    """Aggregates metrics across runs for trend analysis."""

    def __init__(self, max_runs: int = 100):
        self.max_runs = max_runs
        self._runs: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def add_run(self, run_summary: Any) -> None:
        """Add a run summary for trend tracking."""
        with self._lock:
            run_data = {
                "run_id": run_summary.run_id,
                "timestamp": run_summary.start_time,
                "duration_ms": run_summary.duration_ms,
                "health": run_summary.health.value,
                "applications_attempted": run_summary.applications_attempted,
                "applications_completed": run_summary.applications_completed,
                "applications_failed": run_summary.applications_failed,
                "resolution_rate": run_summary.resolution_rate,
                "required_resolution_rate": run_summary.required_resolution_rate,
                "llm_rate": run_summary.llm_rate,
                "error_rate": run_summary.error_rate,
                "top_bottlenecks": run_summary.top_bottlenecks,
            }
            self._runs[run_summary.run_id] = run_data

            # Trim old runs
            if len(self._runs) > self.max_runs:
                oldest = min(self._runs.values(), key=lambda r: r["timestamp"])
                del self._runs[oldest["run_id"]]

    def get_trend(self, metric: str, limit: int | None = None) -> list[dict[str, Any]]:
        """Get trend data for a metric across runs."""
        with self._lock:
            runs = sorted(self._runs.values(), key=lambda r: r["timestamp"])
            if limit:
                runs = runs[-limit:]

            return [
                {"run_id": r["run_id"], "timestamp": r["timestamp"], "value": r.get(metric, 0)}
                for r in runs
            ]

    def get_application_median_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        """Get application median duration trend."""
        return self.get_trend("duration_ms", limit)

    def get_resolution_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("resolution_rate", limit)

    def get_required_resolution_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("required_resolution_rate", limit)

    def get_llm_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("llm_rate", limit)

    def get_failure_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("error_rate", limit)

    def get_mapping_hit_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("mapping_hit_rate", limit)

    def get_rule_hit_rate_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("rule_hit_rate", limit)

    def get_scanner_timing_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("scanner.total", limit)

    def get_transition_timing_trend(self, limit: int | None = None) -> list[dict[str, Any]]:
        return self.get_trend("transition.total", limit)

    def get_all_trends(self, limit: int | None = None) -> dict[str, list[dict[str, Any]]]:
        """Get all trend metrics."""
        return {
            "application_median": self.get_application_median_trend(limit),
            "resolution_rate": self.get_resolution_rate_trend(limit),
            "required_resolution_rate": self.get_required_resolution_rate_trend(limit),
            "llm_rate": self.get_llm_rate_trend(limit),
            "llm_timeout_rate": self.get_trend("llm_timeout_rate", limit),
            "failure_rate": self.get_failure_rate_trend(limit),
            "mapping_hit_rate": self.get_mapping_hit_rate_trend(limit),
            "rule_hit_rate": self.get_rule_hit_rate_trend(limit),
            "scanner_timing": self.get_scanner_timing_trend(limit),
            "transition_timing": self.get_transition_timing_trend(limit),
        }

    def compute_trend_statistics(self, metric: str, limit: int = 10) -> dict[str, float]:
        """Compute statistics for a trend metric."""
        trend = self.get_trend(metric, limit)
        if not trend:
            return {}

        values = [p["value"] for p in trend]
        if not values:
            return {}

        import statistics
        return {
            "count": len(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values),
            "max": max(values),
            "latest": values[-1] if values else 0,
            "previous": values[-2] if len(values) > 1 else 0,
            "change": (values[-1] - values[-2]) if len(values) > 1 else 0,
            "change_pct": ((values[-1] - values[-2]) / values[-2] * 100) if len(values) > 1 and values[-2] != 0 else 0,
        }

    def clear(self) -> None:
        with self._lock:
            self._runs.clear()


# Global trend aggregator
_trend_aggregator: TrendAggregator | None = None
_trend_lock = threading.Lock()


def get_trend_aggregator() -> TrendAggregator:
    global _trend_aggregator
    if _trend_aggregator is None:
        with _trend_lock:
            if _trend_aggregator is None:
                _trend_aggregator = TrendAggregator(max_runs=100)
    return _trend_aggregator


def reset_trend_aggregator() -> None:
    global _trend_aggregator
    with _trend_lock:
        _trend_aggregator = TrendAggregator(max_runs=100)