from __future__ import annotations

import json
import re
import time
from dataclasses import asdict
from typing import Any

from apps.observability.events import ErrorCode, ErrorSeverity, EventStatus, HealthState, ObservabilityEvent
from apps.observability.metrics import MetricsCollector, get_metrics_collector
from apps.observability.health import HealthMonitor, get_health_monitor, HealthSnapshot
from apps.observability.summary import (
    RunSummary, ApplicationSummary, AlertEvent,
    FormSizeAggregation, FieldTypeAggregation, SourceAggregation,
    TransitionAggregation, WaitAggregation, BottleneckRanking,
    SummaryBuilder, get_alert_manager,
)


# PII patterns to redact
PII_PATTERNS = [
    (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), '[EMAIL]'),
    (re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'), '[PHONE]'),
    (re.compile(r'\b\d{10}\b'), '[PHONE]'),
    (re.compile(r'answer["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'answer=[REDACTED]'),
    (re.compile(r'prompt["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'prompt=[REDACTED]'),
    (re.compile(r'response["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'response=[REDACTED]'),
    (re.compile(r'input_value["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'input_value=[REDACTED]'),
    (re.compile(r'profile["\']?\s*[:=]\s*\{[^}]+\}'), 'profile=[REDACTED]'),
    (re.compile(r'cookie[s]?["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'cookies=[REDACTED]'),
    (re.compile(r'token["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'token=[REDACTED]'),
    (re.compile(r'password["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'password=[REDACTED]'),
    (re.compile(r'secret["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'secret=[REDACTED]'),
    (re.compile(r'api[_-]?key["\']?\s*[:=]\s*["\'][^"\']+["\']'), 'api_key=[REDACTED]'),
]


def redact_pii(text: str) -> str:
    """Redact PII from text."""
    result = text
    for pattern, replacement in PII_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def sanitize_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Recursively sanitize a dictionary of PII."""
    result = {}
    for key, value in data.items():
        if isinstance(value, str):
            result[key] = redact_pii(value)
        elif isinstance(value, dict):
            result[key] = sanitize_dict(value)
        elif isinstance(value, list):
            result[key] = [
                sanitize_dict(item) if isinstance(item, dict)
                else redact_pii(item) if isinstance(item, str)
                else item
                for item in value
            ]
        else:
            result[key] = value
    return result


class JSONReportGenerator:
    """Generates machine-readable JSON reports."""

    def __init__(
        self,
        metrics: MetricsCollector | None = None,
        health: HealthMonitor | None = None,
    ):
        self.metrics = metrics or get_metrics_collector()
        self.health = health or get_health_monitor()
        self.summary_builder = SummaryBuilder(metrics, health)

    def generate_run_report(self, run_summary: RunSummary) -> dict[str, Any]:
        """Generate complete run report as JSON-serializable dict."""
        health_snapshot = self.health.snapshot()
        metrics_snapshot = self.metrics.snapshot()

        report = {
            "report_type": "run_summary",
            "generated_at": time.monotonic(),
            "run": run_summary.to_dict(),
            "health": health_snapshot.to_dict(),
            "metrics": metrics_snapshot,
            "alerts": [a.to_dict() for a in get_alert_manager().get_active_alerts()],
        }

        return sanitize_dict(report)

    def generate_application_report(self, app_summary: ApplicationSummary) -> dict[str, Any]:
        """Generate application report as JSON-serializable dict."""
        report = {
            "report_type": "application_summary",
            "generated_at": time.monotonic(),
            "application": app_summary.to_dict(),
        }
        return sanitize_dict(report)

    def generate_diagnostic_report(
        self,
        run_summary: RunSummary,
        app_summaries: list[ApplicationSummary] | None = None,
    ) -> dict[str, Any]:
        """Generate comprehensive diagnostic report."""
        health_snapshot = self.health.snapshot()
        metrics_snapshot = self.metrics.snapshot()

        report = {
            "report_type": "diagnostic",
            "generated_at": time.monotonic(),
            "run": run_summary.to_dict(),
            "health": health_snapshot.to_dict(),
            "metrics": metrics_snapshot,
            "applications": [a.to_dict() for a in (app_summaries or [])],
            "alerts": [a.to_dict() for a in get_alert_manager().get_active_alerts()],
        }
        return sanitize_dict(report)

    def write_json(self, report: dict[str, Any], filepath: str) -> None:
        """Write JSON report to file."""
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)


class HumanReportGenerator:
    """Generates human-readable text reports."""

    def __init__(
        self,
        metrics: MetricsCollector | None = None,
        health: HealthMonitor | None = None,
    ):
        self.metrics = metrics or get_metrics_collector()
        self.health = health or get_health_monitor()
        self.summary_builder = SummaryBuilder(metrics, health)

    def generate_run_report(self, run_summary: RunSummary) -> str:
        """Generate human-readable run report."""
        lines = []
        lines.append("=" * 60)
        lines.append("SYSTEM HEALTH")
        lines.append("=" * 60)
        health_snapshot = self.health.snapshot()
        lines.append(f"Overall: {health_snapshot.overall.value}")
        for name, comp in health_snapshot.components.items():
            if comp.state != HealthState.HEALTHY:
                lines.append(f"  {name}: {comp.state.value}")
                if comp.last_error:
                    lines.append(f"    Last error: {comp.last_error}")

        lines.append("")
        lines.append("=" * 60)
        lines.append("RUN SUMMARY")
        lines.append("=" * 60)
        lines.append(f"Run ID: {run_summary.run_id}")
        lines.append(f"Duration: {run_summary.duration_ms}ms ({run_summary.duration_ms/1000:.1f}s)")
        lines.append(f"Health: {run_summary.health.value}")
        lines.append(f"Applications Attempted: {run_summary.applications_attempted}")
        lines.append(f"Applications Completed: {run_summary.applications_completed}")
        lines.append(f"Applications Skipped: {run_summary.applications_skipped}")
        lines.append(f"Applications Failed: {run_summary.applications_failed}")
        lines.append(f"Applications Needs Review: {run_summary.applications_needs_review}")
        lines.append(f"Resolution Rate: {run_summary.resolution_rate:.1%}")
        lines.append(f"Required Resolution Rate: {run_summary.required_resolution_rate:.1%}")
        lines.append(f"LLM Rate: {run_summary.llm_rate:.1%}")
        lines.append(f"Error Rate: {run_summary.error_rate:.1%}")

        if run_summary.top_bottlenecks:
            lines.append("")
            lines.append("TOP BOTTLENECKS")
            for b in run_summary.top_bottlenecks:
                lines.append(f"  {b['rank']}. {b['operation']}: {b['exclusive_time_ms']}ms ({b['percentage']:.1f}%)")

        if run_summary.error_summary:
            lines.append("")
            lines.append("TOP ERRORS")
            for code, count in sorted(run_summary.error_summary.items(), key=lambda x: -x[1]):
                lines.append(f"  {code}: {count}")

        return "\n".join(lines)

    def generate_application_report(self, app_summary: ApplicationSummary) -> str:
        """Generate human-readable application report."""
        lines = []
        lines.append("=" * 60)
        lines.append("APPLICATION SUMMARY")
        lines.append("=" * 60)
        lines.append(f"Application ID: {app_summary.application_id}")
        lines.append(f"Job ID: {app_summary.job_id}")
        lines.append(f"Run ID: {app_summary.run_id}")
        lines.append(f"Duration: {app_summary.duration_ms}ms ({app_summary.duration_ms/1000:.1f}s)")
        lines.append(f"Status: {app_summary.status}")
        lines.append(f"Terminal Reason: {app_summary.terminal_reason}")

        if app_summary.stage_timings:
            lines.append("")
            lines.append("STAGE TIMINGS")
            for stage, ms in sorted(app_summary.stage_timings.items(), key=lambda x: -x[1]):
                lines.append(f"  {stage}: {ms}ms")

        if app_summary.counters:
            lines.append("")
            lines.append("COUNTERS")
            for key, val in sorted(app_summary.counters.items()):
                lines.append(f"  {key}: {val}")

        if app_summary.top_slow_operations:
            lines.append("")
            lines.append("TOP SLOW OPERATIONS")
            for op in app_summary.top_slow_operations[:5]:
                lines.append(f"  {op['operation']}: {op['duration_ms']}ms ({op['percentage']:.1f}%)")

        if app_summary.resolution_sources:
            lines.append("")
            lines.append("RESOLUTION SOURCES")
            for source, count in sorted(app_summary.resolution_sources.items(), key=lambda x: -x[1]):
                lines.append(f"  {source}: {count}")

        if app_summary.health_changes:
            lines.append("")
            lines.append("HEALTH CHANGES")
            for change in app_summary.health_changes:
                lines.append(f"  {change}")

        return "\n".join(lines)

    def generate_full_report(
        self,
        run_summary: RunSummary,
        app_summaries: list[ApplicationSummary] | None = None,
    ) -> str:
        """Generate complete human-readable report."""
        lines = []
        lines.append(self.generate_run_report(run_summary))
        lines.append("")

        if app_summaries:
            lines.append("=" * 60)
            lines.append("APPLICATION SUMMARIES")
            lines.append("=" * 60)
            for app in app_summaries:
                lines.append("")
                lines.append(self.generate_application_report(app))
                lines.append("")

        # Resolution Summary
        lines.append("=" * 60)
        lines.append("RESOLUTION SUMMARY")
        lines.append("=" * 60)
        counters = self.metrics.get_all_counters()
        lines.append(f"Fields Seen: {counters.get('fields_seen', 0)}")
        lines.append(f"Fields Resolved: {counters.get('fields_resolved', 0)}")
        lines.append(f"Fields Unresolved: {counters.get('fields_unresolved', 0)}")
        lines.append(f"Required Resolved: {counters.get('required_resolved', 0)}")
        lines.append(f"Required Unresolved: {counters.get('required_unresolved', 0)}")

        # LLM Summary
        lines.append("")
        lines.append("=" * 60)
        lines.append("LLM SUMMARY")
        lines.append("=" * 60)
        lines.append(f"LLM Calls: {counters.get('llm_calls', 0)}")
        lines.append(f"LLM Timeouts: {counters.get('llm_timeouts', 0)}")
        lines.append(f"LLM Errors: {counters.get('llm_errors', 0)}")

        # Knowledge Summary
        lines.append("")
        lines.append("=" * 60)
        lines.append("KNOWLEDGE SUMMARY")
        lines.append("=" * 60)
        lines.append(f"Knowledge Hits: {counters.get('knowledge_hits', 0)}")
        lines.append(f"Knowledge Misses: {counters.get('knowledge_misses', 0)}")
        lines.append(f"Mapping Hits: {counters.get('mapping_hits', 0)}")
        lines.append(f"Mapping Misses: {counters.get('mapping_misses', 0)}")
        lines.append(f"Rule Hits: {counters.get('rule_hits', 0)}")
        lines.append(f"Fact Hits: {counters.get('fact_hits', 0)}")

        # Browser Summary
        lines.append("")
        lines.append("=" * 60)
        lines.append("BROWSER SUMMARY")
        lines.append("=" * 60)
        lines.append(f"Navigation: {counters.get('navigation', 0)}")
        lines.append(f"Locator Lookups: {counters.get('locator_lookups', 0)}")
        lines.append(f"Locator Failures: {counters.get('locator_failures', 0)}")
        lines.append(f"Locator Timeouts: {counters.get('locator_timeouts', 0)}")
        lines.append(f"Fills: {counters.get('fills', 0)}")
        lines.append(f"Scrolls: {counters.get('scrolls', 0)}")
        lines.append(f"Verifications: {counters.get('verifications', 0)}")

        # Transition Summary
        lines.append("")
        lines.append("=" * 60)
        lines.append("TRANSITION SUMMARY")
        lines.append("=" * 60)
        lines.append(f"Transition Polls: {counters.get('transition_polls', 0)}")
        lines.append(f"Transition Timeouts: {counters.get('transition_timeouts', 0)}")

        # Learning Summary
        lines.append("")
        lines.append("=" * 60)
        lines.append("LEARNING SUMMARY")
        lines.append("=" * 60)
        # Would need learning pipeline metrics

        # Top Errors
        if run_summary.error_summary:
            lines.append("")
            lines.append("=" * 60)
            lines.append("TOP ERRORS")
            lines.append("=" * 60)
            for code, count in sorted(run_summary.error_summary.items(), key=lambda x: -x[1]):
                lines.append(f"  {code}: {count}")

        # Top Bottlenecks
        if run_summary.top_bottlenecks:
            lines.append("")
            lines.append("=" * 60)
            lines.append("TOP BOTTLENECKS")
            lines.append("=" * 60)
            for b in run_summary.top_bottlenecks:
                lines.append(f"  {b['rank']}. {b['operation']}: {b['exclusive_time_ms']}ms ({b['percentage']:.1f}%)")

        return "\n".join(lines)

    def write_text(self, report: str, filepath: str) -> None:
        """Write text report to file."""
        with open(filepath, 'w') as f:
            f.write(report)