from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class StageTimer:
    """Lightweight per-job elapsed-time telemetry.

    Records only durations (milliseconds) and stage names — never
    applicant answers, secrets, or page content.
    """

    _t0: float = field(
        default_factory=time.monotonic,
        repr=False,
    )
    _open: dict[str, float] = field(
        default_factory=dict,
        repr=False,
    )
    _spent_ms: dict[str, int] = field(
        default_factory=dict,
        repr=False,
    )
    _counters: dict[str, int] = field(
        default_factory=dict,
        repr=False,
    )

    def begin(self, stage: str) -> None:
        self._open[stage] = time.monotonic()

    def end(self, stage: str) -> int:
        started = self._open.pop(stage, None)
        if started is None:
            return 0
        spent = int(
            (time.monotonic() - started) * 1000
        )
        self._spent_ms[stage] = (
            self._spent_ms.get(stage, 0) + spent
        )
        return spent

    def record(self, stage: str, ms: int) -> None:
        self._spent_ms[stage] = (
            self._spent_ms.get(stage, 0)
            + max(0, int(ms))
        )

    def increment(self, counter: str, value: int = 1) -> None:
        self._counters[counter] = self._counters.get(counter, 0) + value

    def get_counter(self, counter: str) -> int:
        return self._counters.get(counter, 0)

    def elapsed_ms(self) -> int:
        return int(
            (time.monotonic() - self._t0) * 1000
        )

    def snapshot(self) -> dict[str, int]:
        data = dict(self._spent_ms)
        data["total_ms"] = self.elapsed_ms()
        return data

    def snapshot_counters(self) -> dict[str, int]:
        return dict(self._counters)


class TimingContext:
    """Structured timing context with correlation IDs and hierarchical stages.

    Usage:
        ctx = TimingContext(run_id="R12", app_id="A7", job_id="123456")
        with ctx.stage("form.scanner"):
            # do work
        ctx.record("form.scanner.fields", 8)
    """

    def __init__(
        self,
        run_id: str | None = None,
        app_id: str | None = None,
        job_id: str | None = None,
        company: str | None = None,
        stage_timer: StageTimer | None = None,
    ) -> None:
        self.run_id = run_id or f"R{uuid.uuid4().hex[:6]}"
        self.app_id = app_id or f"A{uuid.uuid4().hex[:6]}"
        self.job_id = job_id or ""
        self.company = company or ""
        self.timer = stage_timer or StageTimer()
        self._stage_stack: list[tuple[str, float]] = []

        # Optional observability integration
        self._obs_ctx = None
        try:
            from apps.observability.integration import get_current_observability_context
            self._obs_ctx = get_current_observability_context()
        except Exception:
            pass

    def correlation_id(self) -> str:
        parts = [f"run={self.run_id}", f"app={self.app_id}"]
        if self.job_id:
            parts.append(f"job={self.job_id}")
        if self.company:
            parts.append(f"company={self.company[:30]}")
        return " ".join(parts)

    def stage(self, name: str) -> "_StageContext":
        return _StageContext(self, name)

    def record(self, name: str, ms: int, **kwargs: Any) -> None:
        self.timer.record(name, ms)
        self._log_timing(name, ms, **kwargs)

        # Forward to observability if available
        if self._obs_ctx:
            try:
                self._obs_ctx.record(name, ms, **kwargs)
            except Exception:
                pass

    def count(self, name: str, value: int = 1) -> None:
        self.timer.increment(name, value)
        self._log_counter(name, value)

        # Forward to observability if available
        if self._obs_ctx:
            try:
                self._obs_ctx.count(name, value)
            except Exception:
                pass

    def _log_timing(self, operation: str, duration_ms: int, **kwargs: Any) -> None:
        if not _should_log_performance():
            return
        parts = [
            f"[TIMING] {self.correlation_id()}",
            f"operation={operation}",
            f"duration_ms={duration_ms}",
        ]
        for k, v in kwargs.items():
            if v is not None:
                parts.append(f"{k}={v}")
        print(" ".join(parts))

    def _log_counter(self, counter: str, value: int) -> None:
        if not _should_log_performance():
            return
        print(f"[COUNTER] {self.correlation_id()} {counter}={value}")

    def get_summary(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "app_id": self.app_id,
            "job_id": self.job_id,
            "company": self.company,
            "timings": self.timer.snapshot(),
            "counters": self.timer.snapshot_counters(),
            "total_ms": self.timer.elapsed_ms(),
        }


class _StageContext:
    def __init__(self, ctx: TimingContext, name: str) -> None:
        self.ctx = ctx
        self.name = name
        self.start_time = 0.0

    def __enter__(self) -> "_StageContext":
        self.start_time = time.monotonic()
        self.ctx.timer.begin(self.name)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        elapsed = int((time.monotonic() - self.start_time) * 1000)
        self.ctx.timer.end(self.name)
        if _should_log_performance():
            self.ctx._log_timing(self.name, elapsed, status="ok" if exc_type is None else "error")

    def record_field(self, kind: str, *args: Any, **kwargs: Any) -> None:
        # Handle unexpected positional args gracefully (defensive)
        if args:
            if _should_log_performance():
                print(
                    f"[timing][warn] record_field called with unexpected positional args: "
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


def _should_log_performance() -> bool:
    """Check if performance logging is enabled."""
    return os.getenv("PERFORMANCE_DEBUG", "0") not in {"0", "false", "no", "off", ""}


def create_timing_context(
    run_id: str | None = None,
    app_id: str | None = None,
    job_id: str | None = None,
    company: str | None = None,
) -> TimingContext:
    """Factory for creating a new timing context."""
    return TimingContext(
        run_id=run_id,
        app_id=app_id,
        job_id=job_id,
        company=company,
    )


# Backward compatibility: allow observability to set context
def _set_observability_context(obs_ctx) -> None:
    """Internal hook for observability integration."""
    pass
