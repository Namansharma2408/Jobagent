from __future__ import annotations

import contextvars
import uuid
from dataclasses import dataclass, field
from typing import Any

from apps.applications.timing import TimingContext


@dataclass
class ObservabilityContext:
    """Unified observability context carrying correlation IDs and hierarchical stages."""

    run_id: str = field(default_factory=lambda: f"R{uuid.uuid4().hex[:8]}")
    application_id: str = field(default_factory=lambda: f"A{uuid.uuid4().hex[:8]}")
    job_id: str = ""
    stage: str = ""
    field_id: str = ""
    form_pass: int = 0
    state: str = ""
    timing_ctx: TimingContext | None = None

    def __post_init__(self):
        if self.timing_ctx is None:
            self.timing_ctx = TimingContext(
                run_id=self.run_id,
                app_id=self.application_id,
                job_id=self.job_id,
            )

    def with_job(self, job_id: str, company: str = "") -> ObservabilityContext:
        return ObservabilityContext(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=job_id,
            stage=self.stage,
            timing_ctx=TimingContext(
                run_id=self.run_id,
                app_id=self.application_id,
                job_id=job_id,
                company=company,
            ),
        )

    def with_stage(self, stage: str) -> ObservabilityContext:
        return ObservabilityContext(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=stage,
            timing_ctx=self.timing_ctx,
        )

    def with_application(self, application_id: str) -> ObservabilityContext:
        return ObservabilityContext(
            run_id=self.run_id,
            application_id=application_id,
            job_id=self.job_id,
            stage=self.stage,
            timing_ctx=TimingContext(
                run_id=self.run_id,
                app_id=application_id,
                job_id=self.job_id,
            ),
        )

    def correlation_id(self) -> str:
        parts = [f"run={self.run_id}", f"app={self.application_id}"]
        if self.job_id:
            parts.append(f"job={self.job_id}")
        if self.stage:
            parts.append(f"stage={self.stage}")
        if self.form_pass:
            parts.append(f"pass={self.form_pass}")
        if self.field_id:
            parts.append(f"field={self.field_id[:12]}")
        if self.state:
            parts.append(f"state={self.state}")
        return " ".join(parts)

    def log_prefix(self) -> str:
        """Phase 0: `[run=.. app=.. job=.. pass=.. field=.. state=..]` prefix."""
        from apps.observability.field_trace import format_prefix

        return format_prefix(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            form_pass=self.form_pass,
            field_id=self.field_id,
            state=self.state or self.stage,
        )

    def with_field(self, field_id: str, form_pass: int = 0, state: str = "") -> ObservabilityContext:
        return ObservabilityContext(
            run_id=self.run_id,
            application_id=self.application_id,
            job_id=self.job_id,
            stage=self.stage,
            field_id=field_id,
            form_pass=form_pass or self.form_pass,
            state=state or self.state,
            timing_ctx=self.timing_ctx,
        )


_current_context: contextvars.ContextVar[ObservabilityContext | None] = contextvars.ContextVar(
    "observability_context", default=None
)


def get_current_context() -> ObservabilityContext:
    ctx = _current_context.get()
    if ctx is None:
        ctx = ObservabilityContext()
        _current_context.set(ctx)
    return ctx


def set_current_context(ctx: ObservabilityContext) -> None:
    _current_context.set(ctx)


def clear_current_context() -> None:
    _current_context.set(None)


class ObservabilityContextManager:
    """Context manager for observability context."""

    def __init__(self, ctx: ObservabilityContext):
        self.ctx = ctx
        self.previous: ObservabilityContext | None = None

    def __enter__(self) -> ObservabilityContext:
        self.previous = _current_context.get()
        _current_context.set(self.ctx)
        return self.ctx

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.previous is not None:
            _current_context.set(self.previous)
        else:
            _current_context.set(None)


def use_context(ctx: ObservabilityContext) -> ObservabilityContextManager:
    return ObservabilityContextManager(ctx)


# Integration context (different from core context)
_integration_context: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "integration_observability_context", default=None
)


def get_current_observability_context():
    """Get the integration-level observability context."""
    return _integration_context.get()


def set_current_observability_context(ctx) -> None:
    _integration_context.set(ctx)