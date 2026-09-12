from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MetricPoint:
    """Single metric data point."""

    name: str
    value: float
    timestamp: float = field(default_factory=time.monotonic)
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class AggregatedMetric:
    """Aggregated metric statistics."""

    name: str
    count: int = 0
    sum: float = 0.0
    min: float = float("inf")
    max: float = float("-inf")
    sum_squares: float = 0.0

    def add(self, value: float) -> None:
        self.count += 1
        self.sum += value
        self.min = min(self.min, value)
        self.max = max(self.max, value)
        self.sum_squares += value * value

    def mean(self) -> float:
        return self.sum / self.count if self.count > 0 else 0.0

    def variance(self) -> float:
        if self.count < 2:
            return 0.0
        mean = self.mean()
        return (self.sum_squares / self.count) - (mean * mean)

    def stddev(self) -> float:
        import math
        return math.sqrt(max(0.0, self.variance()))

    def percentile(self, p: float, values: list[float] | None = None) -> float:
        if not values:
            return 0.0
        if not values:
            return 0.0
        idx = int(len(values) * p / 100)
        idx = max(0, min(idx, len(values) - 1))
        return sorted(values)[idx]

    def to_dict(self, values: list[float] | None = None) -> dict[str, Any]:
        result = {
            "name": self.name,
            "count": self.count,
            "sum": self.sum,
            "min": self.min if self.min != float("inf") else 0.0,
            "max": self.max if self.max != float("-inf") else 0.0,
            "mean": self.mean(),
            "stddev": self.stddev(),
        }
        if values:
            result["p50"] = self.percentile(50, values)
            result["p95"] = self.percentile(95, values)
            result["p99"] = self.percentile(99, values)
        return result


class MetricsCollector:
    """Thread-safe metrics collector with aggregation."""

    def __init__(self):
        self._lock = threading.RLock()
        self._metrics: dict[str, AggregatedMetric] = {}
        self._raw_values: dict[str, list[float]] = defaultdict(list)
        self._counters: dict[str, int] = defaultdict(int)

    def record(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = AggregatedMetric(name)
            self._metrics[name].add(value)
            if labels:
                key = name + "|" + "|".join(f"{k}={v}" for k, v in sorted(labels.items()))
            else:
                key = name
            self._raw_values[key].append(value)

    def increment(self, name: str, value: int = 1, labels: dict[str, str] | None = None) -> None:
        with self._lock:
            if labels:
                key = name + "|" + "|".join(f"{k}={v}" for k, v in sorted(labels.items()))
            else:
                key = name
            self._counters[key] += value

    def get_counter(self, name: str, labels: dict[str, str] | None = None) -> int:
        with self._lock:
            if labels:
                key = name + "|" + "|".join(f"{k}={v}" for k, v in sorted(labels.items()))
            else:
                key = name
            return self._counters.get(key, 0)

    def get_metric(self, name: str) -> AggregatedMetric | None:
        with self._lock:
            return self._metrics.get(name)

    def get_all_metrics(self) -> dict[str, AggregatedMetric]:
        with self._lock:
            return dict(self._metrics)

    def get_all_counters(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counters)

    def get_raw_values(self, name: str, labels: dict[str, str] | None = None) -> list[float]:
        with self._lock:
            if labels:
                key = name + "|" + "|".join(f"{k}={v}" for k, v in sorted(labels.items()))
            else:
                key = name
            return list(self._raw_values.get(key, []))

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "metrics": {
                    name: metric.to_dict(self._raw_values.get(name, []))
                    for name, metric in self._metrics.items()
                },
                "counters": dict(self._counters),
            }

    def reset(self) -> None:
        with self._lock:
            self._metrics.clear()
            self._raw_values.clear()
            self._counters.clear()


# Global metrics collector
_metrics_collector: MetricsCollector | None = None
_metrics_lock = threading.Lock()


def get_metrics_collector() -> MetricsCollector:
    global _metrics_collector
    if _metrics_collector is None:
        with _metrics_lock:
            if _metrics_collector is None:
                _metrics_collector = MetricsCollector()
    return _metrics_collector


def reset_metrics_collector() -> None:
    global _metrics_collector
    with _metrics_lock:
        _metrics_collector = MetricsCollector()


# Standard metric names (matching requirements)
METRIC_NAMES = {
    # Application timing
    "application.total": "application.total",
    "navigation": "navigation",
    "application_open": "application_open",
    # Form timing
    "form.total": "form.total",
    "scanner.total": "scanner.total",
    "resolver.total": "resolver.total",
    "executor.total": "executor.total",
    "verifier.total": "verifier.total",
    "transition.total": "transition.total",
    "review": "review",
    "confirmation": "confirmation",
    "cleanup": "cleanup",
    # Scanner details
    "scanner.bulk_dom_extract": "scanner.bulk_dom_extract",
    "scanner.python_processing": "scanner.python_processing",
    "scanner.field_object_creation": "scanner.field_object_creation",
    "scanner.signature": "scanner.signature",
    # Resolver details
    "resolver.fast_path": "resolver.fast_path",
    "resolver.deterministic": "resolver.deterministic",
    "resolver.knowledge": "resolver.knowledge",
    "resolver.mapping": "resolver.mapping",
    "resolver.llm": "resolver.llm",
    # Executor details
    "executor.locator": "executor.locator",
    "executor.scroll": "executor.scroll",
    "executor.interaction": "executor.interaction",
    "executor.verify": "executor.verify",
    # Transition details
    "transition.poll": "transition.poll",
    "transition.state_detection": "transition.state_detection",
    "transition.review_detection": "transition.review_detection",
    "transition.submit_detection": "transition.submit_detection",
    "transition.confirmation": "transition.confirmation",
    # Knowledge details
    "knowledge.load": "knowledge.load",
    "knowledge.retrieve": "knowledge.retrieve",
    "knowledge.save": "knowledge.save",
    # LLM details
    "llm.context_build": "llm.context_build",
    "llm.prompt_build": "llm.prompt_build",
    "llm.http": "llm.http",
    "llm.parse": "llm.parse",
    "llm.validation": "llm.validation",
    # Wait times
    "fixed_sleep_ms": "fixed_sleep_ms",
    "stabilization_wait_ms": "stabilization_wait_ms",
    "transition_wait_ms": "transition_wait_ms",
    "llm_wait_ms": "llm_wait_ms",
    "confirmation_wait_ms": "confirmation_wait_ms",
}

# Standard counter names
COUNTER_NAMES = {
    "applications_attempted": "applications_attempted",
    "applications_completed": "applications_completed",
    "applications_skipped": "applications_skipped",
    "applications_failed": "applications_failed",
    "applications_needs_review": "applications_needs_review",
    "fields_seen": "fields_seen",
    "fields_attempted": "fields_attempted",
    "fields_resolved": "fields_resolved",
    "fields_unresolved": "fields_unresolved",
    "required_resolved": "required_resolved",
    "required_unresolved": "required_unresolved",
    "llm_calls": "llm_calls",
    "llm_timeouts": "llm_timeouts",
    "llm_errors": "llm_errors",
    "knowledge_hits": "knowledge_hits",
    "knowledge_misses": "knowledge_misses",
    "mapping_hits": "mapping_hits",
    "mapping_misses": "mapping_misses",
    "rule_hits": "rule_hits",
    "fact_hits": "fact_hits",
    "scanner_full_scans": "scanner_full_scans",
    "scanner_bulk_evaluations": "scanner_bulk_evaluations",
    "scanner_signature_polls": "scanner_signature_polls",
    "locator_lookups": "locator_lookups",
    "locator_failures": "locator_failures",
    "locator_timeouts": "locator_timeouts",
    "fills": "fills",
    "scrolls": "scrolls",
    "verifications": "verifications",
    "transition_polls": "transition_polls",
    "transition_timeouts": "transition_timeouts",
}