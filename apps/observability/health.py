from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

from apps.observability.events import ComponentHealth, ErrorCode, ErrorSeverity, HealthSnapshot, HealthState


# Component names (matching requirements)
COMPONENT_NAMES = {
    "browser": "browser",
    "session": "session",
    "navigation": "navigation",
    "scanner": "scanner",
    "resolver": "resolver",
    "knowledge": "knowledge",
    "learning": "learning",
    "llm": "llm",
    "executor": "executor",
    "transition": "transition",
    "confirmation": "confirmation",
    "persistence": "persistence",
}


class HealthRule:
    """Health evaluation rule."""

    def __init__(
        self,
        name: str,
        condition: Callable[[dict[str, ComponentHealth]], HealthState],
        description: str = "",
    ):
        self.name = name
        self.condition = condition
        self.description = description


class HealthEvaluator:
    """Evaluates overall system health from component states."""

    def __init__(self):
        self._rules: list[HealthRule] = []
        self._lock = threading.RLock()
        self._initialize_default_rules()

    def _initialize_default_rules(self) -> None:
        # Browser unavailable -> UNHEALTHY
        self.add_rule(
            "browser_unhealthy",
            lambda components: (
                HealthState.UNHEALTHY
                if components.get("browser", ComponentHealth("browser")).state == HealthState.UNHEALTHY
                else HealthState.HEALTHY
            ),
            "Browser component unhealthy",
        )

        # Session blocked -> BLOCKED
        self.add_rule(
            "session_blocked",
            lambda components: (
                HealthState.BLOCKED
                if components.get("session", ComponentHealth("session")).state == HealthState.BLOCKED
                else HealthState.HEALTHY
            ),
            "Session blocked (auth checkpoint)",
        )

        # LLM unavailable -> DEGRADED (but system can remain healthy)
        self.add_rule(
            "llm_degraded",
            lambda components: (
                HealthState.DEGRADED
                if components.get("llm", ComponentHealth("llm")).state == HealthState.DEGRADED
                else HealthState.HEALTHY
            ),
            "LLM unavailable",
        )

        # Multiple degraded components -> DEGRADED
        self.add_rule(
            "multiple_degraded",
            lambda components: (
                HealthState.DEGRADED
                if sum(1 for c in components.values() if c.state == HealthState.DEGRADED) >= 2
                else HealthState.HEALTHY
            ),
            "Multiple components degraded",
        )

        # Any UNHEALTHY component -> UNHEALTHY (unless it's LLM)
        self.add_rule(
            "any_unhealthy",
            lambda components: (
                HealthState.UNHEALTHY
                if any(
                    c.state == HealthState.UNHEALTHY and name != "llm"
                    for name, c in components.items()
                )
                else HealthState.HEALTHY
            ),
            "Any non-LLM component unhealthy",
        )

    def add_rule(self, name: str, condition: Callable[[dict[str, ComponentHealth]], HealthState], description: str = "") -> None:
        with self._lock:
            self._rules.append(HealthRule(name, condition, description))

    def evaluate(self, components: dict[str, ComponentHealth]) -> HealthState:
        """Evaluate overall health from component states."""
        with self._lock:
            # Start with healthiest
            overall = HealthState.HEALTHY

            # Apply rules in order of severity
            for rule in self._rules:
                result = rule.condition(components)
                if self._severity(result) > self._severity(overall):
                    overall = result

            return overall

    def _severity(self, state: HealthState) -> int:
        order = {
            HealthState.HEALTHY: 0,
            HealthState.DEGRADED: 1,
            HealthState.BLOCKED: 2,
            HealthState.UNHEALTHY: 3,
            HealthState.STOPPED: 4,
        }
        return order.get(state, 0)


class HealthMonitor:
    """Monitors component health and evaluates overall system health."""

    def __init__(self):
        self._components: dict[str, ComponentHealth] = {}
        self._evaluator = HealthEvaluator()
        self._lock = threading.RLock()
        self._history: list[HealthSnapshot] = []
        self._max_history = 100

        # Initialize default components
        for name in COMPONENT_NAMES.values():
            self._components[name] = ComponentHealth(name=name)

    def get_component(self, name: str) -> ComponentHealth:
        with self._lock:
            if name not in self._components:
                self._components[name] = ComponentHealth(name=name)
            return self._components[name]

    def set_component_state(
        self,
        name: str,
        state: HealthState,
        error: str | None = None,
        error_severity: ErrorSeverity = ErrorSeverity.ERROR,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            comp = self.get_component(name)
            comp.state = state
            comp.last_check_time = time.monotonic()

            if error:
                comp.last_error = error
                comp.last_error_time = time.monotonic()
                if error_severity in (ErrorSeverity.ERROR, ErrorSeverity.CRITICAL):
                    comp.error_count += 1
                elif error_severity == ErrorSeverity.WARNING:
                    comp.warning_count += 1

            if metadata:
                comp.metadata.update(metadata)

    def record_error(
        self,
        component: str,
        error_code: ErrorCode,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
    ) -> None:
        with self._lock:
            comp = self.get_component(component)
            comp.last_error = f"{error_code.value}: {message}"
            comp.last_error_time = time.monotonic()
            if severity in (ErrorSeverity.ERROR, ErrorSeverity.CRITICAL):
                comp.error_count += 1
            elif severity == ErrorSeverity.WARNING:
                comp.warning_count += 1

            # Update state based on severity
            if severity == ErrorSeverity.CRITICAL:
                comp.state = HealthState.UNHEALTHY
            elif severity == ErrorSeverity.ERROR:
                if comp.state == HealthState.HEALTHY:
                    comp.state = HealthState.DEGRADED

    def record_warning(self, component: str, message: str) -> None:
        self.record_error(component, ErrorCode.UNKNOWN_ERROR, message, ErrorSeverity.WARNING)

    def get_overall_health(self) -> HealthState:
        with self._lock:
            return self._evaluator.evaluate(self._components)

    def snapshot(self) -> HealthSnapshot:
        with self._lock:
            overall = self.get_overall_health()
            snap = HealthSnapshot(overall=overall, components=dict(self._components))
            self._history.append(snap)
            if len(self._history) > self._max_history:
                self._history.pop(0)
            return snap

    def get_history(self) -> list[HealthSnapshot]:
        with self._lock:
            return list(self._history)

    def reset_component(self, name: str) -> None:
        with self._lock:
            if name in self._components:
                self._components[name] = ComponentHealth(name=name)

    def reset_all(self) -> None:
        with self._lock:
            self._components = {name: ComponentHealth(name=name) for name in COMPONENT_NAMES.values()}
            self._history.clear()


# Global health monitor
_health_monitor: HealthMonitor | None = None
_health_lock = threading.Lock()


def get_health_monitor() -> HealthMonitor:
    global _health_monitor
    if _health_monitor is None:
        with _health_lock:
            if _health_monitor is None:
                _health_monitor = HealthMonitor()
    return _health_monitor


def reset_health_monitor() -> None:
    global _health_monitor
    with _health_lock:
        _health_monitor = HealthMonitor()