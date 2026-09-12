from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Generator

from apps.applications.timing import TimingContext, StageTimer
from apps.observability.context import ObservabilityContext, get_current_context, set_current_context, use_context, set_current_observability_context
from apps.observability.events import (
    ComponentHealth, ErrorCode, ErrorSeverity, EventStatus, HealthState, ObservabilityEvent
)
from apps.observability.metrics import MetricsCollector, get_metrics_collector, COUNTER_NAMES, METRIC_NAMES
from apps.observability.health import HealthMonitor, get_health_monitor
from apps.observability.summary import SummaryBuilder, AlertManager, get_alert_manager
from apps.observability.buffer import RecentEventBuffer, get_recent_buffer, TrendAggregator, get_trend_aggregator
from apps.observability.output import JSONReportGenerator, HumanReportGenerator, sanitize_dict


class ObservabilityContext:
    """Extended timing context with full observability integration."""

    def __init__(
        self,
        run_id: str | None = None,
        app_id: str | None = None,
        job_id: str | None = None,
        company: str | None = None,
        stage: str = "",
        timing_ctx: TimingContext | None = None,
    ):
        import uuid

        self.run_id = run_id or f"R{uuid.uuid4().hex[:8]}"
        self.application_id = app_id or f"A{uuid.uuid4().hex[:8]}"
        self.job_id = job_id or ""
        self.company = company or ""
        self._stage = stage

        self._timing_ctx = timing_ctx or TimingContext(
            run_id=self.run_id,
            app_id=self.application_id,
            job_id=self.job_id,
            company=self.company,
        )

        # Integration with observability systems
        self._metrics = get_metrics_collector()
        self._health = get_health_monitor()
        self._alert_manager = get_alert_manager()
        self._recent_buffer = get_recent_buffer()
        self._summary_builder = SummaryBuilder(self._metrics, self._health)

        # Exclusive time tracking
        self._exclusive_times: dict[str, int] = {}
        self._inclusive_times: dict[str, int] = {}
        self._stage_stack: list[tuple[str, float, int]] = []  # (name, start_time, children_time)

        # Set as current integration context
        set_current_observability_context(self)

    @property
    def timing_ctx(self) -> TimingContext:
        return self._timing_ctx

    def correlation_id(self) -> str:
        parts = [f"run={self.run_id}", f"app={self.application_id}"]
        if self.job_id:
            parts.append(f"job={self.job_id}")
        if self._stage:
            parts.append(f"stage={self._stage}")
        return " ".join(parts)

    def with_application(self, application_id: str) -> "ObservabilityContext":
        return ObservabilityContext(
            run_id=self.run_id,
            app_id=application_id,
            job_id=self.job_id,
            company=self.company,
            stage=self._stage,
            timing_ctx=TimingContext(
                run_id=self.run_id,
                app_id=application_id,
                job_id=self.job_id,
                company=self.company,
            ),
        )

    def with_job(self, job_id: str, company: str = "") -> "ObservabilityContext":
        return ObservabilityContext(
            run_id=self.run_id,
            app_id=self.application_id,
            job_id=job_id,
            company=company,
            stage=self._stage,
            timing_ctx=TimingContext(
                run_id=self.run_id,
                app_id=self.application_id,
                job_id=job_id,
                company=company,
            ),
        )

    def with_stage(self, stage: str) -> "ObservabilityContext":
        return ObservabilityContext(
            run_id=self.run_id,
            app_id=self.application_id,
            job_id=self.job_id,
            company=self.company,
            stage=stage,
            timing_ctx=self._timing_ctx,
        )

    @contextmanager
    def stage(self, name: str) -> Generator["StageContext", None, None]:
        """Enter a timed stage with exclusive/inclusive tracking."""
        stage_ctx = StageContext(self, name)
        stage_ctx.__enter__()
        try:
            yield stage_ctx
        finally:
            stage_ctx.__exit__(None, None, None)

    def record(self, name: str, ms: int, **metadata: Any) -> None:
        """Record a timing measurement."""
        self._timing_ctx.record(name, ms, **metadata)
        self._metrics.record(METRIC_NAMES.get(name, name), ms)

        # Emit event
        event = ObservabilityEvent(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=self._stage,
            operation=name,
            duration_ms=ms,
            status=EventStatus.OK,
            metadata=metadata,
        )
        self._recent_buffer.add(event)

    def count(self, name: str, value: int = 1, labels: dict[str, str] | None = None) -> None:
        """Increment a counter."""
        counter_name = COUNTER_NAMES.get(name, name)
        self._timing_ctx.count(name, value)
        self._metrics.increment(counter_name, value, labels)

        # Emit counter event
        event = ObservabilityEvent(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=self._stage,
            operation=f"counter.{name}",
            duration_ms=0,
            status=EventStatus.OK,
            metadata={"value": value, "labels": labels or {}},
        )
        self._recent_buffer.add(event)

    def error(
        self,
        operation: str,
        error_code: ErrorCode,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        duration_ms: int = 0,
        **metadata: Any,
    ) -> None:
        """Record an error event."""
        self.count(f"errors.{error_code.value}", 1)

        self._health.record_error(
            component=metadata.get("component", "unknown"),
            error_code=error_code,
            message=message,
            severity=severity,
        )

        event = ObservabilityEvent(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=self._stage,
            operation=operation,
            duration_ms=duration_ms,
            status=EventStatus.ERROR,
            error_code=error_code,
            error_severity=severity,
            error_message=message,
            metadata=metadata,
        )
        self._recent_buffer.add(event)

    def warning(
        self,
        operation: str,
        message: str,
        component: str = "unknown",
        **metadata: Any,
    ) -> None:
        """Record a warning event."""
        self._health.record_warning(component, message)

        event = ObservabilityEvent(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=self._stage,
            operation=operation,
            duration_ms=0,
            status=EventStatus.OK,
            error_code=ErrorCode.UNKNOWN_ERROR,
            error_severity=ErrorSeverity.WARNING,
            error_message=message,
            metadata={**metadata, "component": component},
        )
        self._recent_buffer.add(event)

    def set_component_health(
        self,
        component: str,
        state: HealthState,
        error: str | None = None,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Set component health state."""
        self._health.set_component_state(component, state, error, severity, metadata)

    def get_summary(self) -> dict[str, Any]:
        """Get timing summary."""
        return self._timing_ctx.get_summary()

    def get_exclusive_time(self, operation: str) -> int:
        return self._exclusive_times.get(operation, 0)

    def get_inclusive_time(self, operation: str) -> int:
        return self._inclusive_times.get(operation, 0)


class StageContext:
    """Context manager for a timed stage with exclusive time tracking."""

    def __init__(self, ctx: ObservabilityContext, name: str):
        self.ctx = ctx
        self.name = name
        self.start_time = 0.0
        self.children_time = 0
        self._parent_children_time = 0

    def __enter__(self) -> "StageContext":
        self.start_time = time.monotonic()
        self.ctx._timing_ctx.timer.begin(self.name)

        # Get parent's accumulated children time
        if self.ctx._stage_stack:
            self.children_time = self.ctx._stage_stack[-1][2]
        else:
            self.children_time = 0

        self.ctx._stage_stack.append((self.name, self.start_time, 0))
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        elapsed = int((time.monotonic() - self.start_time) * 1000)
        self.ctx._timing_ctx.timer.end(self.name)

        # Pop from stack
        if self.ctx._stage_stack:
            self.ctx._stage_stack.pop()

        # Exclusive time = total - children
        exclusive = elapsed - self.children_time
        self.ctx._exclusive_times[self.name] = self.ctx._exclusive_times.get(self.name, 0) + exclusive
        self.ctx._inclusive_times[self.name] = self.ctx._inclusive_times.get(self.name, 0) + elapsed

        # Add to parent's children time
        if self.ctx._stage_stack:
            parent_name, parent_start, parent_children = self.ctx._stage_stack[-1]
            self.ctx._stage_stack[-1] = (parent_name, parent_start, parent_children + elapsed)

        # Record timing
        status = EventStatus.OK if exc_type is None else EventStatus.ERROR
        self.ctx.record(self.name, elapsed, status=status.value)

        if exc_type is not None:
            self.ctx.error(
                self.name,
                ErrorCode.UNKNOWN_ERROR,
                f"{exc_type.__name__}: {exc_val}",
                ErrorSeverity.ERROR,
                duration_ms=elapsed,
            )

    def record_field(self, kind: str, *args: Any, **kwargs: Any) -> None:
        # Handle unexpected positional args gracefully (defensive)
        if args:
            import os
            if os.getenv("PERFORMANCE_DEBUG", "0") not in {"0", "false", "no", "off", ""}:
                print(
                    f"[obs][warn] record_field called with unexpected positional args: "
                    f"kind={kind!r}, args={args!r}; treating as kwargs"
                )
            # If args look like key-value pairs, merge into kwargs
            if len(args) == 1 and isinstance(args[0], dict):
                kwargs.update(args[0])
            elif len(args) == 2 and isinstance(args[0], str):
                # Possible (key, value) pair
                kwargs[args[0]] = args[1]
        
        elapsed = int((time.monotonic() - self.start_time) * 1000)
        self.ctx.record(self.name, elapsed, field_kind=kind, **kwargs)


def create_observability_context(
    run_id: str | None = None,
    app_id: str | None = None,
    job_id: str | None = None,
    company: str | None = None,
    stage: str = "",
) -> ObservabilityContext:
    """Factory for creating observability context."""
    return ObservabilityContext(
        run_id=run_id,
        app_id=app_id,
        job_id=job_id,
        company=company,
        stage=stage,
    )


class RunObservability:
    """Manages observability for an entire run."""

    def __init__(self, run_id: str | None = None):
        import uuid
        self.run_id = run_id or f"R{uuid.uuid4().hex[:8]}"
        self.start_time = time.monotonic()
        self.application_summaries: list[Any] = []
        self._ctx = create_observability_context(run_id=self.run_id)
        self._metrics = get_metrics_collector()
        self._health = get_health_monitor()
        self._alert_manager = get_alert_manager()
        self._summary_builder = SummaryBuilder(self._metrics, self._health)
        self._json_gen = JSONReportGenerator(self._metrics, self._health)
        self._human_gen = HumanReportGenerator(self._metrics, self._health)

    @property
    def context(self) -> ObservabilityContext:
        return self._ctx

    def start_application(self, app_id: str | None = None, job_id: str | None = None, company: str | None = None) -> ObservabilityContext:
        """Start a new application context."""
        import uuid
        app_id = app_id or f"A{uuid.uuid4().hex[:8]}"
        self._ctx = self._ctx.with_application(app_id).with_job(job_id or "", company or "")
        return self._ctx

    def end_application(
        self,
        status: str,
        terminal_reason: str,
        stage_timings: dict[str, int] | None = None,
        counters: dict[str, int] | None = None,
        resolution_sources: dict[str, int] | None = None,
    ) -> Any:
        """End current application and create summary."""
        # Record application attempt
        self._ctx.count("applications_attempted", 1)
        if status == "applied":
            self._ctx.count("applications_completed", 1)
        elif status == "failed":
            self._ctx.count("applications_failed", 1)
        elif status == "skipped":
            self._ctx.count("applications_skipped", 1)
        elif status == "needs_review":
            self._ctx.count("applications_needs_review", 1)
        
        app_summary = self._summary_builder.build_application_summary(
            application_id=self._ctx.application_id,
            job_id=self._ctx.job_id,
            run_id=self.run_id,
            start_time=self.start_time,
            status=status,
            terminal_reason=terminal_reason,
            stage_timings=stage_timings,
            counters=counters,
            resolution_sources=resolution_sources,
        )
        self.application_summaries.append(app_summary)
        return app_summary

    def end_run(self) -> Any:
        """End run and create run summary."""
        run_summary = self._summary_builder.build_run_summary(
            run_id=self.run_id,
            start_time=self.start_time,
        )

        # Check alerts
        alerts = self._alert_manager.check_conditions(run_summary)

        # Add to trend aggregator
        get_trend_aggregator().add_run(run_summary)

        return run_summary

    def generate_json_report(self, run_summary: Any, filepath: str) -> None:
        """Generate JSON report."""
        self._json_gen.generate_diagnostic_report(run_summary, self.application_summaries)
        self._json_gen.write_json(
            self._json_gen.generate_diagnostic_report(run_summary, self.application_summaries),
            filepath,
        )

    def generate_human_report(self, run_summary: Any, filepath: str | None = None) -> str:
        """Generate human-readable report."""
        report = self._human_gen.generate_full_report(run_summary, self.application_summaries)
        if filepath:
            self._human_gen.write_text(report, filepath)
        return report


# Convenience functions for integration with existing code
def record_timing(
    ctx: TimingContext | ObservabilityContext,
    operation: str,
    duration_ms: int,
    **metadata: Any,
) -> None:
    """Record timing from any context."""
    if isinstance(ctx, ObservabilityContext):
        ctx.record(operation, duration_ms, **metadata)
    else:
        # Legacy TimingContext
        ctx.record(operation, duration_ms, **metadata)


def increment_counter(
    ctx: TimingContext | ObservabilityContext,
    counter: str,
    value: int = 1,
    labels: dict[str, str] | None = None,
) -> None:
    """Increment counter from any context."""
    if isinstance(ctx, ObservabilityContext):
        ctx.count(counter, value, labels)
    else:
        ctx.count(counter, value)


def record_error(
    ctx: ObservabilityContext,
    operation: str,
    error_code: ErrorCode,
    message: str,
    severity: ErrorSeverity = ErrorSeverity.ERROR,
    duration_ms: int = 0,
    **metadata: Any,
) -> None:
    """Record error from observability context."""
    ctx.error(operation, error_code, message, severity, duration_ms, **metadata)


# Decorator for automatic timing
def timed_operation(operation_name: str):
    """Decorator to automatically time a function."""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            ctx = get_current_context() if hasattr(args[0], '__dict__') else None
            start = time.monotonic()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                elapsed = int((time.monotonic() - start) * 1000)
                if ctx and hasattr(ctx, 'record'):
                    ctx.record(operation_name, elapsed)
        return wrapper
    return decorator