from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from apps.observability.events import ErrorCode, ErrorSeverity, EventStatus, HealthState, ObservabilityEvent
from apps.observability.metrics import MetricsCollector, get_metrics_collector
from apps.observability.health import HealthMonitor, get_health_monitor, HealthSnapshot


@dataclass
class RunSummary:
    """Run-level summary."""

    run_id: str
    start_time: float
    end_time: float
    duration_ms: int
    health: HealthState
    applications_attempted: int = 0
    applications_completed: int = 0
    applications_skipped: int = 0
    applications_failed: int = 0
    applications_needs_review: int = 0
    resolution_rate: float = 0.0
    required_resolution_rate: float = 0.0
    llm_rate: float = 0.0
    error_rate: float = 0.0
    top_bottlenecks: list[dict[str, Any]] = field(default_factory=list)
    component_health: dict[str, str] = field(default_factory=dict)
    error_summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "health": self.health.value,
            "applications_attempted": self.applications_attempted,
            "applications_completed": self.applications_completed,
            "applications_skipped": self.applications_skipped,
            "applications_failed": self.applications_failed,
            "applications_needs_review": self.applications_needs_review,
            "resolution_rate": self.resolution_rate,
            "required_resolution_rate": self.required_resolution_rate,
            "llm_rate": self.llm_rate,
            "error_rate": self.error_rate,
            "top_bottlenecks": self.top_bottlenecks,
            "component_health": self.component_health,
            "error_summary": self.error_summary,
        }


@dataclass
class ApplicationSummary:
    """Application-level summary."""

    application_id: str
    job_id: str
    run_id: str
    start_time: float
    end_time: float
    duration_ms: int
    status: str
    terminal_reason: str
    stage_timings: dict[str, int] = field(default_factory=dict)
    counters: dict[str, int] = field(default_factory=dict)
    top_slow_operations: list[dict[str, Any]] = field(default_factory=list)
    health_changes: list[dict[str, Any]] = field(default_factory=list)
    resolution_sources: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "application_id": self.application_id,
            "job_id": self.job_id,
            "run_id": self.run_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "terminal_reason": self.terminal_reason,
            "stage_timings": self.stage_timings,
            "counters": self.counters,
            "top_slow_operations": self.top_slow_operations,
            "health_changes": self.health_changes,
            "resolution_sources": self.resolution_sources,
        }


@dataclass
class FormSizeAggregation:
    """Aggregation by form size buckets."""

    bucket: str
    count: int = 0
    median_ms: float = 0.0
    p95_ms: float = 0.0
    max_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "bucket": self.bucket,
            "count": self.count,
            "median_ms": self.median_ms,
            "p95_ms": self.p95_ms,
            "max_ms": self.max_ms,
        }


@dataclass
class FieldTypeAggregation:
    """Aggregation by field type."""

    field_type: str
    count: int = 0
    resolve_ms: float = 0.0
    locate_ms: float = 0.0
    interaction_ms: float = 0.0
    verify_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_type": self.field_type,
            "count": self.count,
            "resolve_ms": self.resolve_ms,
            "locate_ms": self.locate_ms,
            "interaction_ms": self.interaction_ms,
            "verify_ms": self.verify_ms,
        }


@dataclass
class SourceAggregation:
    """Aggregation by resolution source."""

    source: str
    count: int = 0
    resolved: int = 0
    unresolved: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "count": self.count,
            "resolved": self.resolved,
            "unresolved": self.unresolved,
        }


@dataclass
class TransitionAggregation:
    """Aggregation by transition type."""

    transition_type: str
    count: int = 0
    total_duration_ms: int = 0
    polls: int = 0
    timeouts: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "transition_type": self.transition_type,
            "count": self.count,
            "avg_duration_ms": self.total_duration_ms // self.count if self.count > 0 else 0,
            "polls": self.polls,
            "timeouts": self.timeouts,
        }


@dataclass
class WaitAggregation:
    """Aggregation by wait type."""

    wait_type: str
    total_ms: int = 0
    count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "wait_type": self.wait_type,
            "total_ms": self.total_ms,
            "avg_ms": self.total_ms // self.count if self.count > 0 else 0,
        }


@dataclass
class BottleneckRanking:
    """Ranked bottleneck entry."""

    rank: int
    operation: str
    exclusive_time_ms: int
    percentage: float
    call_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "operation": self.operation,
            "exclusive_time_ms": self.exclusive_time_ms,
            "percentage": round(self.percentage, 2),
            "call_count": self.call_count,
        }


@dataclass
class AlertEvent:
    """Structured alert event."""

    alert_type: str
    component: str
    severity: ErrorSeverity
    message: str
    timestamp: float = field(default_factory=time.monotonic)
    metadata: dict[str, Any] = field(default_factory=dict)
    occurrences: int = 1
    first_seen: float = field(default_factory=time.monotonic)
    last_seen: float = field(default_factory=time.monotonic)

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_type": self.alert_type,
            "component": self.component,
            "severity": self.severity.value,
            "message": self.message,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
            "occurrences": self.occurrences,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
        }


class SummaryBuilder:
    """Builds run and application summaries from collected data."""

    def __init__(
        self,
        metrics: MetricsCollector | None = None,
        health: HealthMonitor | None = None,
    ):
        self.metrics = metrics or get_metrics_collector()
        self.health = health or get_health_monitor()

    def build_run_summary(
        self,
        run_id: str,
        start_time: float,
        events: list[ObservabilityEvent] | None = None,
    ) -> RunSummary:
        end_time = time.monotonic()
        duration_ms = int((end_time - start_time) * 1000)

        health_snapshot = self.health.snapshot()

        # Get counters
        counters = self.metrics.get_all_counters()

        applications_attempted = counters.get("applications_attempted", 0)
        applications_completed = counters.get("applications_completed", 0)
        applications_skipped = counters.get("applications_skipped", 0)
        applications_failed = counters.get("applications_failed", 0)
        applications_needs_review = counters.get("applications_needs_review", 0)

        fields_seen = counters.get("fields_seen", 0)
        fields_resolved = counters.get("fields_resolved", 0)
        fields_unresolved = counters.get("fields_unresolved", 0)
        required_resolved = counters.get("required_resolved", 0)
        required_unresolved = counters.get("required_unresolved", 0)
        llm_calls = counters.get("llm_calls", 0)

        resolution_rate = fields_resolved / fields_seen if fields_seen > 0 else 0.0
        required_resolution_rate = required_resolved / (required_resolved + required_unresolved) if (required_resolved + required_unresolved) > 0 else 0.0
        llm_rate = llm_calls / fields_seen if fields_seen > 0 else 0.0

        error_count = sum(
            counters.get(f"errors.{code.value}", 0) for code in ErrorCode
        )
        error_rate = error_count / applications_attempted if applications_attempted > 0 else 0.0

        # Build error summary
        error_summary = {}
        for code in ErrorCode:
            count = counters.get(f"errors.{code.value}", 0)
            if count > 0:
                error_summary[code.value] = count

        # Build top bottlenecks
        top_bottlenecks = self._build_bottlenecks()

        # Component health
        component_health = {
            name: comp.state.value
            for name, comp in health_snapshot.components.items()
        }

        return RunSummary(
            run_id=run_id,
            start_time=start_time,
            end_time=end_time,
            duration_ms=duration_ms,
            health=health_snapshot.overall,
            applications_attempted=applications_attempted,
            applications_completed=applications_completed,
            applications_skipped=applications_skipped,
            applications_failed=applications_failed,
            applications_needs_review=applications_needs_review,
            resolution_rate=resolution_rate,
            required_resolution_rate=required_resolution_rate,
            llm_rate=llm_rate,
            error_rate=error_rate,
            top_bottlenecks=top_bottlenecks,
            component_health=component_health,
            error_summary=error_summary,
        )

    def build_application_summary(
        self,
        application_id: str,
        job_id: str,
        run_id: str,
        start_time: float,
        status: str,
        terminal_reason: str,
        stage_timings: dict[str, int] | None = None,
        counters: dict[str, int] | None = None,
        resolution_sources: dict[str, int] | None = None,
    ) -> ApplicationSummary:
        end_time = time.monotonic()
        duration_ms = int((end_time - start_time) * 1000)

        # Get operation timings from metrics
        all_metrics = self.metrics.get_all_metrics()
        operation_times = {}
        for name, metric in all_metrics.items():
            if metric.count > 0:
                operation_times[name] = int(metric.sum)

        # Sort by exclusive time (we'll use total time as proxy)
        slow_ops = sorted(
            operation_times.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:10]

        top_slow = [
            {"operation": op, "duration_ms": dur, "percentage": (dur / duration_ms * 100) if duration_ms > 0 else 0}
            for op, dur in slow_ops
        ]

        return ApplicationSummary(
            application_id=application_id,
            job_id=job_id,
            run_id=run_id,
            start_time=start_time,
            end_time=end_time,
            duration_ms=duration_ms,
            status=status,
            terminal_reason=terminal_reason,
            stage_timings=stage_timings or {},
            counters=counters or {},
            top_slow_operations=top_slow,
            resolution_sources=resolution_sources or {},
        )

    def _build_bottlenecks(self) -> list[dict[str, Any]]:
        all_metrics = self.metrics.get_all_metrics()
        total_time = sum(m.sum for m in all_metrics.values() if m.count > 0)

        bottlenecks = []
        for name, metric in all_metrics.items():
            if metric.count > 0:
                bottlenecks.append(BottleneckRanking(
                    rank=0,  # Will be set after sorting
                    operation=name,
                    exclusive_time_ms=int(metric.sum),
                    percentage=(metric.sum / total_time * 100) if total_time > 0 else 0,
                    call_count=metric.count,
                ))

        bottlenecks.sort(key=lambda b: b.exclusive_time_ms, reverse=True)
        for i, b in enumerate(bottlenecks[:10]):
            b.rank = i + 1

        return [b.to_dict() for b in bottlenecks[:10]]

    def build_form_size_aggregation(self) -> list[FormSizeAggregation]:
        """Aggregate by form size buckets."""
        # This would need form size data from events
        return []

    def build_field_type_aggregation(self) -> list[FieldTypeAggregation]:
        """Aggregate by field type."""
        # This would need field type data from events
        return []

    def build_source_aggregation(self) -> list[SourceAggregation]:
        """Aggregate by resolution source."""
        sources = [
            "runtime_cache", "mapping", "rule", "fact",
            "knowledge", "retrieval", "llm", "unresolved"
        ]
        return [SourceAggregation(source=s) for s in sources]

    def build_transition_aggregation(self) -> list[TransitionAggregation]:
        """Aggregate by transition type."""
        transitions = ["next", "review", "submit", "confirmation"]
        return [TransitionAggregation(transition_type=t) for t in transitions]

    def build_wait_aggregation(self) -> list[WaitAggregation]:
        """Aggregate by wait type."""
        wait_types = [
            "fixed_sleep_ms", "stabilization_wait_ms",
            "transition_wait_ms", "llm_wait_ms", "confirmation_wait_ms"
        ]
        return [WaitAggregation(wait_type=w) for w in wait_types]


class AlertManager:
    """Manages alert conditions and deduplication."""

    def __init__(self):
        self._alerts: dict[str, AlertEvent] = {}
        self._lock = threading.RLock()
        self._thresholds = self._default_thresholds()

    def _default_thresholds(self) -> dict[str, dict[str, Any]]:
        return {
            "performance_regression": {
                "metric": "application.total",
                "threshold_pct": 50,  # 50% increase
                "window": 10,  # last 10 runs
            },
            "resolution_regression": {
                "metric": "resolution_rate",
                "threshold_pct": -20,  # 20% decrease
                "window": 10,
            },
            "llm_degradation": {
                "metric": "llm_errors",
                "threshold": 5,  # 5 errors in window
                "window": 10,
            },
            "browser_degradation": {
                "metric": "navigation_errors",
                "threshold": 3,
                "window": 10,
            },
            "knowledge_degradation": {
                "metric": "knowledge_misses",
                "threshold_pct": 100,  # 100% increase
                "window": 10,
            },
            "schema_drift": {
                "metric": "scanner_errors",
                "threshold": 10,
                "window": 5,
            },
        }

    def check_conditions(self, run_summary: RunSummary) -> list[AlertEvent]:
        """Check alert conditions against run summary."""
        alerts = []
        with self._lock:
            # Performance regression check
            if run_summary.duration_ms > 300000:  # 5 minutes
                alerts.append(self._get_or_create_alert(
                    "performance_regression",
                    "application",
                    ErrorSeverity.WARNING,
                    f"Application duration {run_summary.duration_ms}ms exceeds threshold",
                    {"duration_ms": run_summary.duration_ms},
                ))

            # Resolution regression
            if run_summary.resolution_rate < 0.7:
                alerts.append(self._get_or_create_alert(
                    "resolution_regression",
                    "resolver",
                    ErrorSeverity.WARNING,
                    f"Resolution rate {run_summary.resolution_rate:.1%} below threshold",
                    {"resolution_rate": run_summary.resolution_rate},
                ))

            # LLM degradation
            if run_summary.error_summary.get("LLM_TIMEOUT", 0) > 3:
                alerts.append(self._get_or_create_alert(
                    "llm_degradation",
                    "llm",
                    ErrorSeverity.ERROR,
                    "Multiple LLM timeouts detected",
                    {"llm_timeouts": run_summary.error_summary.get("LLM_TIMEOUT", 0)},
                ))

            # Health-based alerts
            if run_summary.health == HealthState.UNHEALTHY:
                alerts.append(self._get_or_create_alert(
                    "system_unhealthy",
                    "overall",
                    ErrorSeverity.CRITICAL,
                    "System health is UNHEALTHY",
                    {"health": run_summary.health.value},
                ))
            elif run_summary.health == HealthState.DEGRADED:
                alerts.append(self._get_or_create_alert(
                    "system_degraded",
                    "overall",
                    ErrorSeverity.WARNING,
                    "System health is DEGRADED",
                    {"health": run_summary.health.value},
                ))
            elif run_summary.health == HealthState.BLOCKED:
                alerts.append(self._get_or_create_alert(
                    "system_blocked",
                    "session",
                    ErrorSeverity.ERROR,
                    "System health is BLOCKED (auth checkpoint)",
                    {"health": run_summary.health.value},
                ))

        return alerts

    def _get_or_create_alert(
        self,
        alert_type: str,
        component: str,
        severity: ErrorSeverity,
        message: str,
        metadata: dict[str, Any],
    ) -> AlertEvent:
        key = f"{alert_type}:{component}"
        if key in self._alerts:
            alert = self._alerts[key]
            alert.occurrences += 1
            alert.last_seen = time.monotonic()
            alert.metadata.update(metadata)
            if severity.value in ("error", "critical") and alert.severity.value not in ("error", "critical"):
                alert.severity = severity
            return alert

        alert = AlertEvent(
            alert_type=alert_type,
            component=component,
            severity=severity,
            message=message,
            metadata=metadata,
        )
        self._alerts[key] = alert
        return alert

    def get_active_alerts(self) -> list[AlertEvent]:
        with self._lock:
            return list(self._alerts.values())

    def clear_alert(self, alert_type: str, component: str) -> None:
        with self._lock:
            key = f"{alert_type}:{component}"
            self._alerts.pop(key, None)

    def clear_all(self) -> None:
        with self._lock:
            self._alerts.clear()


# Global alert manager
_alert_manager: AlertManager | None = None
_alert_lock = threading.Lock()


def get_alert_manager() -> AlertManager:
    global _alert_manager
    if _alert_manager is None:
        with _alert_lock:
            if _alert_manager is None:
                _alert_manager = AlertManager()
    return _alert_manager