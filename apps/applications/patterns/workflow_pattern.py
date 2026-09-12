from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from apps.applications.intelligence.workflow_state import ApplicationWorkflowState


class TransitionType(str, Enum):
    NEXT = "next"
    REVIEW = "review"
    SUBMIT = "submit"
    BACK = "back"
    SKIP = "skip"
    UNKNOWN = "unknown"


class ReviewPatternType(str, Enum):
    DIRECT_REVIEW = "direct_review"
    MULTI_STEP_REVIEW = "multi_step_review"
    CONDITIONAL_REVIEW = "conditional_review"
    NO_REVIEW = "no_review"


@dataclass
class WorkflowTransition:
    from_step: int
    to_step: int
    transition_type: TransitionType
    trigger: str
    duration_ms: int = 0
    success: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_step": self.from_step,
            "to_step": self.to_step,
            "transition_type": self.transition_type.value,
            "trigger": self.trigger,
            "duration_ms": self.duration_ms,
            "success": self.success,
            "metadata": self.metadata,
        }


@dataclass
class WorkflowStepDetail:
    index: int
    state: ApplicationWorkflowState
    fields_encountered: list[str]
    required_filled: int
    optional_filled: int
    transition: WorkflowTransition | None = None
    duration_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "state": self.state.value,
            "fields_encountered": self.fields_encountered,
            "required_filled": self.required_filled,
            "optional_filled": self.optional_filled,
            "transition": self.transition.to_dict() if self.transition else None,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }


@dataclass
class WorkflowPattern:
    pattern_id: str
    company: str | None
    role_category: str | None
    step_count: int
    review_pattern: ReviewPatternType
    transitions: list[WorkflowTransition]
    step_details: list[WorkflowStepDetail]
    average_duration_ms: int
    success_rate: float
    usage_count: int
    last_seen: float = field(default_factory=time.monotonic)
    created_at: float = field(default_factory=time.monotonic)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "company": self.company,
            "role_category": self.role_category,
            "step_count": self.step_count,
            "review_pattern": self.review_pattern.value,
            "transitions": [t.to_dict() for t in self.transitions],
            "step_details": [s.to_dict() for s in self.step_details],
            "average_duration_ms": self.average_duration_ms,
            "success_rate": self.success_rate,
            "usage_count": self.usage_count,
            "last_seen": self.last_seen,
            "created_at": self.created_at,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowPattern:
        return cls(
            pattern_id=data["pattern_id"],
            company=data.get("company"),
            role_category=data.get("role_category"),
            step_count=data["step_count"],
            review_pattern=ReviewPatternType(data["review_pattern"]),
            transitions=[WorkflowTransition(**t) for t in data.get("transitions", [])],
            step_details=[WorkflowStepDetail(**s) for s in data.get("step_details", [])],
            average_duration_ms=data.get("average_duration_ms", 0),
            success_rate=data.get("success_rate", 0.0),
            usage_count=data.get("usage_count", 0),
            last_seen=data.get("last_seen", time.monotonic()),
            created_at=data.get("created_at", time.monotonic()),
            metadata=data.get("metadata", {}),
        )

    def get_expected_transitions(self) -> list[TransitionType]:
        return [t.transition_type for t in self.transitions if t.success]

    def get_common_review_step(self) -> int | None:
        for step in self.step_details:
            if step.transition and step.transition.transition_type == TransitionType.REVIEW:
                return step.index
        return None


@dataclass
class WorkflowPatternMatch:
    pattern: WorkflowPattern
    confidence: float
    matched_steps: int
    mismatch_details: dict[str, Any] = field(default_factory=dict)


class WorkflowPatternTracker:
    def __init__(self):
        self._patterns: dict[str, WorkflowPattern] = {}
        self._current_workflow: list[WorkflowStepDetail] = []
        self._current_transitions: list[WorkflowTransition] = []
        self._workflow_start_time = time.monotonic()
        self._step_start_time = time.monotonic()

    def start_workflow(
        self,
        company: str | None = None,
        role_category: str | None = None,
    ) -> None:
        self._current_workflow = []
        self._current_transitions = []
        self._workflow_start_time = time.monotonic()
        self._step_start_time = time.monotonic()
        self._company = company
        self._role_category = role_category

    def record_step(
        self,
        step_index: int,
        state: ApplicationWorkflowState,
        fields_encountered: list[str],
        required_filled: int,
        optional_filled: int,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        now = time.monotonic()
        duration_ms = int((now - self._step_start_time) * 1000)

        step = WorkflowStepDetail(
            index=step_index,
            state=state,
            fields_encountered=fields_encountered,
            required_filled=required_filled,
            optional_filled=optional_filled,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
        self._current_workflow.append(step)
        self._step_start_time = now

    def record_transition(
        self,
        from_step: int,
        to_step: int,
        transition_type: TransitionType,
        trigger: str,
        success: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        now = time.monotonic()
        duration_ms = int((now - self._step_start_time) * 1000)

        transition = WorkflowTransition(
            from_step=from_step,
            to_step=to_step,
            transition_type=transition_type,
            trigger=trigger,
            duration_ms=duration_ms,
            success=success,
            metadata=metadata or {},
        )
        self._current_transitions.append(transition)

        if from_step < len(self._current_workflow):
            self._current_workflow[from_step].transition = transition
        self._step_start_time = now

    def complete_workflow(
        self,
        success: bool,
        terminal_reason: str = "",
    ) -> WorkflowPattern | None:
        if not self._current_workflow:
            return None

        total_duration = int((time.monotonic() - self._workflow_start_time) * 1000)

        review_pattern = self._determine_review_pattern()

        pattern_id = f"wf_{self._company or 'global'}_{self._role_category or 'general'}_{int(time.monotonic())}"

        existing = self._find_matching_pattern()
        if existing:
            existing.usage_count += 1
            existing.last_seen = time.monotonic()
            existing.average_duration_ms = int(
                (existing.average_duration_ms * (existing.usage_count - 1) + total_duration)
                / existing.usage_count
            )
            if success:
                existing.success_rate = (
                    existing.success_rate * (existing.usage_count - 1) + 1
                ) / existing.usage_count
            else:
                existing.success_rate = (
                    existing.success_rate * (existing.usage_count - 1)
                ) / existing.usage_count
            return existing

        pattern = WorkflowPattern(
            pattern_id=pattern_id,
            company=self._company,
            role_category=self._role_category,
            step_count=len(self._current_workflow),
            review_pattern=review_pattern,
            transitions=self._current_transitions,
            step_details=self._current_workflow,
            average_duration_ms=total_duration,
            success_rate=1.0 if success else 0.0,
            usage_count=1,
        )

        self._patterns[pattern_id] = pattern
        return pattern

    def _determine_review_pattern(self) -> ReviewPatternType:
        review_transitions = [
            t for t in self._current_transitions
            if t.transition_type == TransitionType.REVIEW
        ]

        if not review_transitions:
            return ReviewPatternType.NO_REVIEW

        if len(review_transitions) == 1 and review_transitions[0].from_step == len(self._current_workflow) - 1:
            return ReviewPatternType.DIRECT_REVIEW

        if len(review_transitions) > 1:
            return ReviewPatternType.MULTI_STEP_REVIEW

        return ReviewPatternType.CONDITIONAL_REVIEW

    def _find_matching_pattern(self) -> WorkflowPattern | None:
        for pattern in self._patterns.values():
            if pattern.company != self._company:
                continue
            if pattern.role_category != self._role_category:
                continue
            if pattern.step_count != len(self._current_workflow):
                continue
            if pattern.review_pattern != self._determine_review_pattern():
                continue

            matches = 0
            for i, step in enumerate(self._current_workflow):
                if i < len(pattern.step_details):
                    if step.state == pattern.step_details[i].state:
                        matches += 1

            if matches >= len(self._current_workflow) * 0.8:
                return pattern
        return None

    def match_workflow(
        self,
        company: str | None,
        role_category: str | None,
        current_step: int,
        current_state: ApplicationWorkflowState,
    ) -> WorkflowPatternMatch | None:
        candidates = []
        for pattern in self._patterns.values():
            if company and pattern.company != company:
                continue
            if role_category and pattern.role_category != role_category:
                continue

            if current_step >= len(pattern.step_details):
                continue

            expected_step = pattern.step_details[current_step]
            if expected_step.state == current_state:
                candidates.append(
                    WorkflowPatternMatch(
                        pattern=pattern,
                        confidence=pattern.success_rate,
                        matched_steps=current_step + 1,
                    )
                )

        if not candidates:
            return None

        candidates.sort(key=lambda x: x.confidence, reverse=True)
        return candidates[0]

    def get_patterns(self) -> list[WorkflowPattern]:
        return list(self._patterns.values())

    def get_stats(self) -> dict[str, Any]:
        return {
            "total_patterns": len(self._patterns),
            "by_company": {
                company: sum(1 for p in self._patterns.values() if p.company == company)
                for company in set(p.company for p in self._patterns.values() if p.company)
            },
            "by_role": {
                role: sum(1 for p in self._patterns.values() if p.role_category == role)
                for role in set(p.role_category for p in self._patterns.values() if p.role_category)
            },
        }