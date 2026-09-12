from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from apps.applications.intelligence.form_fingerprint import FormFingerprint


class PatternStatus(str, Enum):
    CANDIDATE = "candidate"
    AUTHORITATIVE = "authoritative"
    DEGRADED = "degraded"
    SUSPENDED = "suspended"


class PatternScope(str, Enum):
    EXACT = "exact"
    COMPANY = "company"
    GLOBAL = "global"


@dataclass
class FieldConcept:
    concept: str
    expected_control_kinds: list[str]
    entity_slot: str | None = None
    required: bool = True
    frequency: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "concept": self.concept,
            "expected_control_kinds": self.expected_control_kinds,
            "entity_slot": self.entity_slot,
            "required": self.required,
            "frequency": self.frequency,
        }


@dataclass
class WorkflowStepPattern:
    index: int
    semantic_fields: list[str]
    required_field_count: int
    control_distribution: dict[str, int]
    step_signature: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "semantic_fields": self.semantic_fields,
            "required_field_count": self.required_field_count,
            "control_distribution": self.control_distribution,
            "step_signature": self.step_signature,
        }


@dataclass
class FormPattern:
    pattern_id: str
    fingerprint: FormFingerprint
    field_concepts: list[FieldConcept]
    control_types: dict[str, int]
    step_count: int
    workflow_steps: list[WorkflowStepPattern]
    transition_profile: dict[str, Any]
    scope: PatternScope = PatternScope.GLOBAL
    company: str | None = None
    role_category: str | None = None
    application_method: str = "EASY_APPLY"
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    drift_count: int = 0
    confidence: float = 0.0
    status: PatternStatus = PatternStatus.CANDIDATE
    last_seen: float = field(default_factory=time.monotonic)
    created_at: float = field(default_factory=time.monotonic)
    version: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "fingerprint": self.fingerprint.to_dict(),
            "field_concepts": [fc.to_dict() for fc in self.field_concepts],
            "control_types": self.control_types,
            "step_count": self.step_count,
            "workflow_steps": [ws.to_dict() for ws in self.workflow_steps],
            "transition_profile": self.transition_profile,
            "scope": self.scope.value,
            "company": self.company,
            "role_category": self.role_category,
            "application_method": self.application_method,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "drift_count": self.drift_count,
            "confidence": self.confidence,
            "status": self.status.value,
            "last_seen": self.last_seen,
            "created_at": self.created_at,
            "version": self.version,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FormPattern:
        from apps.applications.intelligence.form_fingerprint import (
            ControlDistribution,
            QuestionCategoryDistribution,
            FormFingerprint,
        )

        fp_data = data["fingerprint"]
        fingerprint = FormFingerprint(
            control_count=fp_data["control_count"],
            control_distribution=ControlDistribution(**fp_data["control_distribution"]),
            category_distribution=QuestionCategoryDistribution(
                **fp_data["category_distribution"]
            ),
            required_count=fp_data["required_count"],
            optional_count=fp_data["optional_count"],
            radio_group_count=fp_data["radio_group_count"],
            select_count=fp_data["select_count"],
            combobox_count=fp_data["combobox_count"],
            checkbox_count=fp_data["checkbox_count"],
            step_count=fp_data["step_count"],
            has_review=fp_data["has_review"],
            has_submit=fp_data["has_submit"],
            fingerprint_hash=fp_data["fingerprint_hash"],
            timestamp=fp_data.get("timestamp", time.monotonic()),
        )

        return cls(
            pattern_id=data["pattern_id"],
            fingerprint=fingerprint,
            field_concepts=[
                FieldConcept(**fc) for fc in data.get("field_concepts", [])
            ],
            control_types=data.get("control_types", {}),
            step_count=data.get("step_count", 1),
            workflow_steps=[
                WorkflowStepPattern(**ws) for ws in data.get("workflow_steps", [])
            ],
            transition_profile=data.get("transition_profile", {}),
            scope=PatternScope(data.get("scope", "global")),
            company=data.get("company"),
            role_category=data.get("role_category"),
            application_method=data.get("application_method", "EASY_APPLY"),
            usage_count=data.get("usage_count", 0),
            success_count=data.get("success_count", 0),
            failure_count=data.get("failure_count", 0),
            drift_count=data.get("drift_count", 0),
            confidence=data.get("confidence", 0.0),
            status=PatternStatus(data.get("status", "candidate")),
            last_seen=data.get("last_seen", time.monotonic()),
            created_at=data.get("created_at", time.monotonic()),
            version=data.get("version", 1),
            metadata=data.get("metadata", {}),
        )

    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.0

    def is_healthy(self) -> bool:
        return (
            self.status == PatternStatus.AUTHORITATIVE
            and self.usage_count >= 3
            and self.success_rate() >= 0.7
            and self.drift_count < self.usage_count * 0.3
        )

    def should_promote(self, min_usage: int = 3, min_success_rate: float = 0.8) -> bool:
        if self.status != PatternStatus.CANDIDATE:
            return False
        total = self.success_count + self.failure_count
        if total < min_usage:
            return False
        return (self.success_count / total) >= min_success_rate

    def should_demote(
        self,
        max_failure_rate: float = 0.5,
        max_drift_ratio: float = 0.4,
    ) -> bool:
        if self.status != PatternStatus.AUTHORITATIVE:
            return False
        total = self.success_count + self.failure_count
        if total == 0:
            return False
        failure_rate = self.failure_count / total
        drift_ratio = self.drift_count / total if total > 0 else 0
        return failure_rate >= max_failure_rate or drift_ratio >= max_drift_ratio

    def record_success(self) -> None:
        self.usage_count += 1
        self.success_count += 1
        self.last_seen = time.monotonic()
        self._recalculate_confidence()

    def record_failure(self) -> None:
        self.usage_count += 1
        self.failure_count += 1
        self.last_seen = time.monotonic()
        self._recalculate_confidence()

    def record_drift(self) -> None:
        self.drift_count += 1
        self.last_seen = time.monotonic()
        self._recalculate_confidence()

    def _recalculate_confidence(self) -> None:
        total = self.success_count + self.failure_count
        if total == 0:
            self.confidence = 0.0
            return

        base_rate = self.success_count / total
        usage_factor = min(1.0, total / 10.0)
        drift_penalty = min(0.5, self.drift_count / max(1, total) * 0.5)
        recency_factor = min(
            1.0, 1.0 - max(0, (time.monotonic() - self.last_seen) / (30 * 86400)) * 0.3
        )

        self.confidence = max(0.0, (base_rate * usage_factor - drift_penalty) * recency_factor)

    def promote(self) -> None:
        self.status = PatternStatus.AUTHORITATIVE
        self.version += 1

    def demote(self) -> None:
        if self.status == PatternStatus.AUTHORITATIVE:
            self.status = PatternStatus.DEGRADED
        elif self.status == PatternStatus.DEGRADED:
            self.status = PatternStatus.SUSPENDED
        self.version += 1


@dataclass
class PatternObservation:
    observation_id: str
    pattern_id: str
    application_id: str
    job_id: str
    company: str
    outcome: str
    duration_ms: int
    matched_fingerprint: FormFingerprint
    field_concepts_observed: list[FieldConcept]
    workflow_shape: dict[str, Any]
    transition_results: list[dict[str, Any]]
    drift_detected: bool = False
    drift_details: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.monotonic)

    def to_dict(self) -> dict[str, Any]:
        return {
            "observation_id": self.observation_id,
            "pattern_id": self.pattern_id,
            "application_id": self.application_id,
            "job_id": self.job_id,
            "company": self.company,
            "outcome": self.outcome,
            "duration_ms": self.duration_ms,
            "matched_fingerprint": self.matched_fingerprint.to_dict(),
            "field_concepts_observed": [fc.to_dict() for fc in self.field_concepts_observed],
            "workflow_shape": self.workflow_shape,
            "transition_results": self.transition_results,
            "drift_detected": self.drift_detected,
            "drift_details": self.drift_details,
            "timestamp": self.timestamp,
        }