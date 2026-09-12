from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from apps.applications.patterns.form_pattern import FormPattern, FieldConcept, WorkflowStepPattern
    from apps.forms.models import FieldKind


@dataclass
class ScannerHints:
    expected_categories: list[str] = field(default_factory=list)
    expected_control_kinds: dict[str, list[str]] = field(default_factory=dict)
    expected_step_count: int | None = None
    expected_required_count: int | None = None
    likely_radio_groups: list[str] = field(default_factory=list)
    likely_select_fields: list[str] = field(default_factory=list)
    likely_combobox_fields: list[str] = field(default_factory=list)
    confidence: float = 0.0
    source_pattern_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "expected_categories": self.expected_categories,
            "expected_control_kinds": self.expected_control_kinds,
            "expected_step_count": self.expected_step_count,
            "expected_required_count": self.expected_required_count,
            "likely_radio_groups": self.likely_radio_groups,
            "likely_select_fields": self.likely_select_fields,
            "likely_combobox_fields": self.likely_combobox_fields,
            "confidence": self.confidence,
            "source_pattern_id": self.source_pattern_id,
        }


@dataclass
class ResolverHints:
    field_hints: dict[str, dict[str, Any]] = field(default_factory=dict)
    concept_priorities: dict[str, float] = field(default_factory=dict)
    related_field_hints: dict[str, list[str]] = field(default_factory=dict)
    confidence: float = 0.0
    source_pattern_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_hints": self.field_hints,
            "concept_priorities": self.concept_priorities,
            "related_field_hints": self.related_field_hints,
            "confidence": self.confidence,
            "source_pattern_id": self.source_pattern_id,
        }

    def get_hint_for_field(self, question: str, canonical: str) -> dict[str, Any] | None:
        for key, hint in self.field_hints.items():
            if key in (question, canonical):
                return hint
        return None


@dataclass
class WorkflowHints:
    expected_steps: list[WorkflowStepPattern] = field(default_factory=list)
    likely_transition_sequence: list[str] = field(default_factory=list)
    review_step_index: int | None = None
    expected_difficulty: str = "unknown"
    confidence: float = 0.0
    source_pattern_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "expected_steps": [ws.to_dict() for ws in self.expected_steps],
            "likely_transition_sequence": self.likely_transition_sequence,
            "review_step_index": self.review_step_index,
            "expected_difficulty": self.expected_difficulty,
            "confidence": self.confidence,
            "source_pattern_id": self.source_pattern_id,
        }


@dataclass
class AdaptiveHints:
    scanner_hints: ScannerHints | None = None
    resolver_hints: ResolverHints | None = None
    workflow_hints: WorkflowHints | None = None
    pattern_match: FormPattern | None = None
    match_confidence: float = 0.0
    is_fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "scanner_hints": self.scanner_hints.to_dict() if self.scanner_hints else None,
            "resolver_hints": self.resolver_hints.to_dict() if self.resolver_hints else None,
            "workflow_hints": self.workflow_hints.to_dict() if self.workflow_hints else None,
            "pattern_match": self.pattern_match.pattern_id if self.pattern_match else None,
            "match_confidence": self.match_confidence,
            "is_fallback": self.is_fallback,
        }

    def has_hints(self) -> bool:
        return any(
            [self.scanner_hints, self.resolver_hints, self.workflow_hints]
        )


def build_scanner_hints(pattern: FormPattern, confidence: float) -> ScannerHints:
    categories = [fc.concept for fc in pattern.field_concepts]
    control_kinds = {}
    for fc in pattern.field_concepts:
        control_kinds[fc.concept] = fc.expected_control_kinds

    radio_groups = [
        fc.concept
        for fc in pattern.field_concepts
        if "radio" in [k.lower() for k in fc.expected_control_kinds]
    ]
    select_fields = [
        fc.concept
        for fc in pattern.field_concepts
        if "select" in [k.lower() for k in fc.expected_control_kinds]
    ]
    combobox_fields = [
        fc.concept
        for fc in pattern.field_concepts
        if "combobox" in [k.lower() for k in fc.expected_control_kinds]
    ]

    return ScannerHints(
        expected_categories=categories,
        expected_control_kinds=control_kinds,
        expected_step_count=pattern.step_count,
        expected_required_count=sum(1 for fc in pattern.field_concepts if fc.required),
        likely_radio_groups=radio_groups,
        likely_select_fields=select_fields,
        likely_combobox_fields=combobox_fields,
        confidence=confidence,
        source_pattern_id=pattern.pattern_id,
    )


def build_resolver_hints(pattern: FormPattern, confidence: float) -> ResolverHints:
    field_hints = {}
    concept_priorities = {}
    related_field_hints = {}

    for fc in pattern.field_concepts:
        field_hints[fc.concept] = {
            "expected_control_kinds": fc.expected_control_kinds,
            "entity_slot": fc.entity_slot,
            "required": fc.required,
            "frequency": fc.frequency,
        }
        concept_priorities[fc.concept] = fc.frequency / max(1, pattern.usage_count)

    related_pairs = {
        "SKILL": "EXPERIENCE_YEARS",
        "COUNTRY": "COUNTRY_CODE",
        "WORK_AUTHORIZATION": "SPONSORSHIP",
        "EDUCATION": "DEGREE",
        "EMPLOYMENT": "NOTICE_PERIOD",
    }

    for concept, related in related_pairs.items():
        if any(fc.concept == concept for fc in pattern.field_concepts):
            if any(fc.concept == related for fc in pattern.field_concepts):
                related_field_hints[concept] = [related]

    return ResolverHints(
        field_hints=field_hints,
        concept_priorities=concept_priorities,
        related_field_hints=related_field_hints,
        confidence=confidence,
        source_pattern_id=pattern.pattern_id,
    )


def build_workflow_hints(pattern: FormPattern, confidence: float) -> WorkflowHints:
    transitions = ["form"] * (pattern.step_count - 1)
    if pattern.transition_profile.get("has_review"):
        transitions.append("review")
    transitions.append("submit")

    difficulty = "easy"
    if pattern.fingerprint.complexity_score > 15:
        difficulty = "complex"
    elif pattern.fingerprint.complexity_score > 8:
        difficulty = "medium"

    return WorkflowHints(
        expected_steps=pattern.workflow_steps,
        likely_transition_sequence=transitions,
        review_step_index=pattern.step_count - 1 if pattern.transition_profile.get("has_review") else None,
        expected_difficulty=difficulty,
        confidence=confidence,
        source_pattern_id=pattern.pattern_id,
    )


def create_adaptive_hints(
    pattern: FormPattern, match_confidence: float, is_fallback: bool = False
) -> AdaptiveHints:
    return AdaptiveHints(
        scanner_hints=build_scanner_hints(pattern, match_confidence),
        resolver_hints=build_resolver_hints(pattern, match_confidence),
        workflow_hints=build_workflow_hints(pattern, match_confidence),
        pattern_match=pattern,
        match_confidence=match_confidence,
        is_fallback=is_fallback,
    )