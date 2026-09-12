"""Tests for the observability infrastructure."""

import pytest
import time
from unittest.mock import MagicMock, patch

from apps.observability.context import (
    ObservabilityContext, get_current_context, set_current_context, use_context,
    set_current_observability_context, get_current_observability_context,
)
from apps.observability.events import (
    ObservabilityEvent, EventStatus, ErrorCode, ErrorSeverity, HealthState,
    ComponentHealth, HealthSnapshot,
)
from apps.observability.metrics import (
    MetricsCollector, get_metrics_collector, reset_metrics_collector,
    METRIC_NAMES, COUNTER_NAMES,
)
from apps.observability.health import (
    HealthMonitor, get_health_monitor, reset_health_monitor,
    HealthEvaluator, COMPONENT_NAMES,
)
from apps.observability.summary import (
    RunSummary, ApplicationSummary, FormSizeAggregation, FieldTypeAggregation,
    SourceAggregation, TransitionAggregation, WaitAggregation, BottleneckRanking,
    AlertEvent, SummaryBuilder, AlertManager, get_alert_manager,
)
from apps.observability.buffer import (
    RecentEventBuffer, get_recent_buffer, reset_recent_buffer,
    TrendAggregator, get_trend_aggregator, reset_trend_aggregator,
)
from apps.observability.output import (
    JSONReportGenerator, HumanReportGenerator, redact_pii, sanitize_dict,
)
from apps.observability.integration import (
    ObservabilityContext as IntegrationObservabilityContext,
    StageContext, create_observability_context, RunObservability,
    record_timing, increment_counter, record_error, timed_operation,
)


class TestObservabilityContext:
    """Tests for the core observability context."""

    def test_create_context(self):
        ctx = ObservabilityContext()
        assert ctx.run_id.startswith("R")
        assert ctx.application_id.startswith("A")
        assert ctx.job_id == ""
        assert ctx.stage == ""
        assert ctx.timing_ctx is not None

    def test_with_job(self):
        ctx = ObservabilityContext(run_id="R123", application_id="A456")
        new_ctx = ctx.with_job("job789", "TestCompany")
        assert new_ctx.run_id == "R123"
        assert new_ctx.application_id == "A456"
        assert new_ctx.job_id == "job789"
        assert new_ctx.timing_ctx.job_id == "job789"
        assert new_ctx.timing_ctx.company == "TestCompany"

    def test_with_stage(self):
        ctx = ObservabilityContext(run_id="R123", application_id="A456")
        new_ctx = ctx.with_stage("form_scanner")
        assert new_ctx.stage == "form_scanner"
        assert new_ctx.timing_ctx is ctx.timing_ctx

    def test_with_application(self):
        ctx = ObservabilityContext(run_id="R123", application_id="A456")
        new_ctx = ctx.with_application("A789")
        assert new_ctx.run_id == "R123"
        assert new_ctx.application_id == "A789"
        assert new_ctx.timing_ctx.app_id == "A789"

    def test_correlation_id(self):
        ctx = ObservabilityContext(
            run_id="R123", application_id="A456", job_id="J789", stage="test"
        )
        corr = ctx.correlation_id()
        assert "run=R123" in corr
        assert "app=A456" in corr
        assert "job=J789" in corr
        assert "stage=test" in corr


class TestContextVars:
    """Tests for context variable management."""

    def test_get_current_context(self):
        ctx = get_current_context()
        assert ctx is not None
        assert isinstance(ctx, ObservabilityContext)

    def test_set_current_context(self):
        custom = ObservabilityContext(run_id="R999")
        set_current_context(custom)
        assert get_current_context() is custom

    def test_use_context_manager(self):
        original = get_current_context()
        custom = ObservabilityContext(run_id="R888")
        with use_context(custom):
            assert get_current_context() is custom
        assert get_current_context() is original


class TestObservabilityEvent:
    """Tests for structured events."""

    def test_create_event(self):
        event = ObservabilityEvent(
            run_id="R1",
            application_id="A1",
            job_id="J1",
            stage="form",
            operation="scanner.bulk_dom_extract",
            duration_ms=150,
            status=EventStatus.OK,
        )
        assert event.duration_ms == 150
        assert event.status == EventStatus.OK
        assert event.error_code is None

    def test_event_with_error(self):
        event = ObservabilityEvent(
            run_id="R1",
            application_id="A1",
            operation="llm.http",
            duration_ms=5000,
            status=EventStatus.ERROR,
            error_code=ErrorCode.LLM_TIMEOUT,
            error_severity=ErrorSeverity.ERROR,
            error_message="Request timed out",
        )
        assert event.error_code == ErrorCode.LLM_TIMEOUT
        assert event.error_severity == ErrorSeverity.ERROR

    def test_event_to_dict(self):
        event = ObservabilityEvent(
            run_id="R1",
            application_id="A1",
            operation="test",
            duration_ms=100,
        )
        d = event.to_dict()
        assert d["run_id"] == "R1"
        assert d["operation"] == "test"
        assert d["duration_ms"] == 100
        assert d["status"] == "ok"


class TestMetricsCollector:
    """Tests for metrics collection and aggregation."""

    def setup_method(self):
        reset_metrics_collector()

    def test_record_and_get_metric(self):
        collector = get_metrics_collector()
        collector.record("test.metric", 100.0)
        collector.record("test.metric", 200.0)
        
        metric = collector.get_metric("test.metric")
        assert metric.count == 2
        assert metric.sum == 300.0
        assert metric.mean() == 150.0

    def test_increment_counter(self):
        collector = get_metrics_collector()
        collector.increment("test.counter", 1)
        collector.increment("test.counter", 2)
        
        assert collector.get_counter("test.counter") == 3

    def test_counter_with_labels(self):
        collector = get_metrics_collector()
        collector.increment("test.counter", 1, labels={"type": "success"})
        collector.increment("test.counter", 1, labels={"type": "error"})
        
        assert collector.get_counter("test.counter", {"type": "success"}) == 1
        assert collector.get_counter("test.counter", {"type": "error"}) == 1

    def test_snapshot(self):
        collector = get_metrics_collector()
        collector.record("op.latency", 100)
        collector.record("op.latency", 200)
        collector.increment("op.count", 5)
        
        snap = collector.snapshot()
        assert "metrics" in snap
        assert "counters" in snap
        assert snap["metrics"]["op.latency"]["count"] == 2
        assert snap["counters"]["op.count"] == 5

    def test_raw_values(self):
        collector = get_metrics_collector()
        collector.record("test.values", 10)
        collector.record("test.values", 20)
        collector.record("test.values", 30)
        
        values = collector.get_raw_values("test.values")
        assert values == [10, 20, 30]


class TestHealthMonitor:
    """Tests for health monitoring."""

    def setup_method(self):
        reset_health_monitor()

    def test_get_component(self):
        monitor = get_health_monitor()
        comp = monitor.get_component("browser")
        assert comp.name == "browser"
        assert comp.state == HealthState.HEALTHY

    def test_set_component_state(self):
        monitor = get_health_monitor()
        monitor.set_component_state("browser", HealthState.UNHEALTHY, error="Connection lost")
        
        comp = monitor.get_component("browser")
        assert comp.state == HealthState.UNHEALTHY
        assert comp.last_error == "Connection lost"
        assert comp.error_count == 1

    def test_record_error(self):
        monitor = get_health_monitor()
        monitor.record_error("llm", ErrorCode.LLM_TIMEOUT, "Timeout", ErrorSeverity.ERROR)
        
        comp = monitor.get_component("llm")
        assert comp.state == HealthState.DEGRADED
        assert comp.error_count == 1

    def test_record_warning(self):
        monitor = get_health_monitor()
        monitor.record_warning("scanner", "Slow scan detected")
        
        comp = monitor.get_component("scanner")
        assert comp.warning_count == 1

    def test_overall_health_healthy(self):
        monitor = get_health_monitor()
        assert monitor.get_overall_health() == HealthState.HEALTHY

    def test_overall_health_unhealthy_browser(self):
        monitor = get_health_monitor()
        monitor.set_component_state("browser", HealthState.UNHEALTHY)
        assert monitor.get_overall_health() == HealthState.UNHEALTHY

    def test_overall_health_blocked_session(self):
        monitor = get_health_monitor()
        monitor.set_component_state("session", HealthState.BLOCKED)
        assert monitor.get_overall_health() == HealthState.BLOCKED

    def test_overall_health_degraded_llm(self):
        monitor = get_health_monitor()
        monitor.set_component_state("llm", HealthState.DEGRADED)
        # LLM degraded alone should not make system unhealthy
        assert monitor.get_overall_health() == HealthState.DEGRADED

    def test_snapshot(self):
        monitor = get_health_monitor()
        monitor.set_component_state("browser", HealthState.UNHEALTHY)
        snap = monitor.snapshot()
        
        assert snap.overall == HealthState.UNHEALTHY
        assert "browser" in snap.components
        assert snap.components["browser"].state == HealthState.UNHEALTHY


class TestRecentEventBuffer:
    """Tests for the recent event ring buffer."""

    def setup_method(self):
        reset_recent_buffer()

    def test_add_and_get_recent(self):
        buffer = get_recent_buffer()
        for i in range(5):
            event = ObservabilityEvent(
                run_id="R1", application_id="A1",
                operation=f"op{i}", duration_ms=i*100
            )
            buffer.add(event)
        
        recent = buffer.get_recent(3)
        assert len(recent) == 3
        assert recent[-1].operation == "op4"

    def test_get_since(self):
        buffer = get_recent_buffer()
        t0 = time.monotonic()
        event = ObservabilityEvent(run_id="R1", application_id="A1", operation="op1")
        buffer.add(event)
        time.sleep(0.01)
        event2 = ObservabilityEvent(run_id="R1", application_id="A1", operation="op2")
        buffer.add(event2)
        
        since = buffer.get_since(t0)
        assert len(since) == 2

    def test_get_by_operation(self):
        buffer = get_recent_buffer()
        buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation="scan"))
        buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation="resolve"))
        buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation="scan"))
        
        scans = buffer.get_by_operation("scan")
        assert len(scans) == 2

    def test_get_by_status(self):
        buffer = get_recent_buffer()
        buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation="op1", status=EventStatus.OK))
        buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation="op2", status=EventStatus.ERROR))
        
        errors = buffer.get_by_status("error")
        assert len(errors) == 1

    def test_max_size(self):
        buffer = RecentEventBuffer(max_size=3)
        for i in range(5):
            buffer.add(ObservabilityEvent(run_id="R1", application_id="A1", operation=f"op{i}"))
        
        assert len(buffer) == 3
        recent = buffer.get_recent()
        assert recent[0].operation == "op2"  # oldest removed


class TestTrendAggregator:
    """Tests for cross-run trend aggregation."""

    def setup_method(self):
        reset_trend_aggregator()

    def test_add_run_and_get_trend(self):
        aggregator = get_trend_aggregator()
        
        # Create mock run summaries with all required fields
        class MockRun:
            def __init__(self, run_id, duration_ms, resolution_rate):
                self.run_id = run_id
                self.start_time = time.time()
                self.duration_ms = duration_ms
                self.health = HealthState.HEALTHY
                self.applications_attempted = 1
                self.applications_completed = 1
                self.applications_failed = 0
                self.resolution_rate = resolution_rate
                self.required_resolution_rate = 0.9
                self.llm_rate = 0.1
                self.error_rate = 0.0
                self.top_bottlenecks = []
        
        for i in range(5):
            run = MockRun(f"run_{i}", 10000 + i*1000, 0.8 + i*0.02)
            aggregator.add_run(run)
        
        trend = aggregator.get_trend("duration_ms")
        assert len(trend) == 5
        assert trend[0]["value"] == 10000
        assert trend[-1]["value"] == 14000

    def test_compute_statistics(self):
        aggregator = get_trend_aggregator()
        
        class MockRun:
            def __init__(self, run_id, duration_ms):
                self.run_id = run_id
                self.start_time = time.time()
                self.duration_ms = duration_ms
                self.health = HealthState.HEALTHY
                self.applications_attempted = 1
                self.applications_completed = 1
                self.applications_failed = 0
                self.resolution_rate = 0.8
                self.required_resolution_rate = 0.9
                self.llm_rate = 0.1
                self.error_rate = 0.0
                self.top_bottlenecks = []
        
        for dur in [10000, 11000, 12000, 13000, 14000]:
            aggregator.add_run(MockRun(f"run_{dur}", dur))
        
        stats = aggregator.compute_trend_statistics("duration_ms", limit=5)
        assert stats["count"] == 5
        assert stats["mean"] == 12000
        assert stats["latest"] == 14000
        assert stats["change"] > 0


class TestPIIRedaction:
    """Tests for PII sanitization."""

    def test_redact_email(self):
        text = "Contact me at user@example.com for details"
        result = redact_pii(text)
        assert "[EMAIL]" in result
        assert "user@example.com" not in result

    def test_redact_phone(self):
        text = "Call 555-123-4567 or 5551234567"
        result = redact_pii(text)
        assert "[PHONE]" in result

    def test_redact_answer(self):
        text = 'answer="secret value"'
        result = redact_pii(text)
        assert "[REDACTED]" in result
        assert "secret value" not in result

    def test_redact_prompt(self):
        text = 'prompt="Please fill in your details"'
        result = redact_pii(text)
        assert "[REDACTED]" in result

    def test_sanitize_dict(self):
        data = {
            "email": "user@test.com",
            "nested": {"phone": "555-123-4567"},
            "list": ['answer="secret"', "safe"],
        }
        result = sanitize_dict(data)
        assert result["email"] == "[EMAIL]"
        assert result["nested"]["phone"] == "[PHONE]"
        assert "[REDACTED]" in result["list"][0]


class TestIntegrationContext:
    """Tests for the integration-level observability context."""

    def test_create_observability_context(self):
        ctx = create_observability_context(run_id="R1", app_id="A1", job_id="J1")
        assert ctx.run_id == "R1"
        assert ctx.application_id == "A1"
        assert ctx.job_id == "J1"

    def test_record_timing(self):
        ctx = create_observability_context()
        ctx.record("test.operation", 150, extra="data")
        
        metrics = get_metrics_collector()
        metric = metrics.get_metric("test.operation")
        assert metric is not None
        assert metric.count == 1

    def test_count(self):
        ctx = create_observability_context()
        ctx.count("test.counter", 5)
        
        metrics = get_metrics_collector()
        assert metrics.get_counter("test.counter") == 5

    def test_error_recording(self):
        ctx = create_observability_context()
        ctx.error("test.op", ErrorCode.LLM_TIMEOUT, "Timeout", ErrorSeverity.ERROR)
        
        metrics = get_metrics_collector()
        assert metrics.get_counter("errors.LLM_TIMEOUT") == 1
        
        health = get_health_monitor()
        comp = health.get_component("unknown")
        assert comp.error_count == 1

    def test_warning_recording(self):
        ctx = create_observability_context()
        ctx.warning("test.op", "Something odd", component="scanner")
        
        health = get_health_monitor()
        comp = health.get_component("scanner")
        assert comp.warning_count == 1

    def test_stage_context_exclusive_time(self):
        ctx = create_observability_context()
        
        with ctx.stage("parent") as parent:
            time.sleep(0.01)  # 10ms
            with ctx.stage("child") as child:
                time.sleep(0.01)  # 10ms
        
        # After parent context exits
        child_inclusive = ctx.get_inclusive_time("child")
        parent_inclusive = ctx.get_inclusive_time("parent")
        
        # Allow some tolerance
        assert child_inclusive >= 8  # At least 8ms
        assert parent_inclusive >= 18  # At least 18ms (parent includes child)


class TestRunObservability:
    """Tests for run-level observability."""

    def test_run_lifecycle(self):
        run_obs = RunObservability(run_id="R123")
        
        # Start application
        app_ctx = run_obs.start_application(app_id="A1", job_id="J1", company="TestCo")
        assert app_ctx.application_id == "A1"
        assert app_ctx.job_id == "J1"
        
        # Record some operations
        app_ctx.record("form.scan", 500)
        app_ctx.count("fields_seen", 10)
        
        # End application
        app_summary = run_obs.end_application(
            status="applied",
            terminal_reason="Success",
            stage_timings={"form": 2000},
            counters={"fields_seen": 10},
        )
        
        assert app_summary.status == "applied"
        assert app_summary.application_id == "A1"
        
        # End run
        run_summary = run_obs.end_run()
        assert run_summary.run_id == "R123"
        assert run_summary.applications_attempted == 1


class TestSummaryBuilder:
    """Tests for summary generation."""

    def setup_method(self):
        reset_metrics_collector()
        reset_health_monitor()

    def test_build_run_summary(self):
        # Add some metrics
        metrics = get_metrics_collector()
        metrics.increment("applications_attempted", 5)
        metrics.increment("applications_completed", 3)
        metrics.increment("applications_failed", 1)
        metrics.increment("fields_seen", 100)
        metrics.increment("fields_resolved", 80)
        metrics.increment("required_resolved", 40)
        metrics.increment("required_unresolved", 5)
        metrics.increment("llm_calls", 10)
        
        health = get_health_monitor()
        health.set_component_state("browser", HealthState.HEALTHY)
        
        builder = SummaryBuilder()
        run_summary = builder.build_run_summary("R1", time.time() - 10)
        
        assert run_summary.run_id == "R1"
        assert run_summary.applications_attempted == 5
        assert run_summary.applications_completed == 3
        assert run_summary.resolution_rate == 0.8


class TestReportGenerators:
    """Tests for report generation."""

    def setup_method(self):
        reset_metrics_collector()
        reset_health_monitor()

    def test_json_report(self):
        builder = SummaryBuilder()
        run_summary = builder.build_run_summary("R1", time.time() - 10)
        
        gen = JSONReportGenerator()
        report = gen.generate_run_report(run_summary)
        
        assert report["report_type"] == "run_summary"
        assert "run" in report
        assert "health" in report
        assert "metrics" in report

    def test_human_report(self):
        builder = SummaryBuilder()
        run_summary = builder.build_run_summary("R1", time.time() - 10)
        
        gen = HumanReportGenerator()
        report = gen.generate_run_report(run_summary)
        
        assert "SYSTEM HEALTH" in report
        assert "RUN SUMMARY" in report
        assert "R1" in report


class TestTimingContextIntegration:
    """Tests that existing TimingContext integrates with observability."""

    def test_timing_context_records_to_obs(self):
        # This tests the monkey-patched TimingContext
        from apps.applications.timing import create_timing_context
        
        ctx = create_timing_context(run_id="R1", app_id="A1")
        ctx.record("test.op", 100)
        ctx.count("test.counter", 1)
        
        # Should not raise
        summary = ctx.get_summary()
        assert summary["run_id"] == "R1"
        assert summary["timings"]["test.op"] == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])