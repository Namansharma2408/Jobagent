from __future__ import annotations

import json
import os
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from apps.applications.intelligence.form_fingerprint import (
    FormFingerprint,
    ControlDistribution,
    QuestionCategoryDistribution,
    compute_form_fingerprint,
)
from apps.applications.patterns.form_pattern import (
    FormPattern,
    FieldConcept,
    PatternObservation,
    PatternScope,
    PatternStatus,
    WorkflowStepPattern,
)
from apps.applications.patterns.matcher import PatternMatcher
from apps.forms.models import FieldKind
from apps.forms.scanner import FormSnapshot


@dataclass
class LearningConfig:
    min_promotion_usage: int = 3
    min_promotion_success_rate: float = 0.8
    max_failure_rate_for_demotion: float = 0.5
    max_drift_ratio_for_demotion: float = 0.4
    max_patterns: int = 1000
    max_observations: int = 5000
    observation_retention_days: int = 90
    auto_promote: bool = True
    auto_demote: bool = True
    deduplication_threshold: float = 0.95


class PatternLearningAdapter:
    def __init__(
        self,
        matcher: PatternMatcher,
        config: LearningConfig | None = None,
        storage_path: str | Path = "data/form_patterns.json",
    ):
        self.matcher = matcher
        self.config = config or LearningConfig()
        self.storage_path = Path(storage_path)
        self._observations: list[PatternObservation] = []
        self._company_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "forms_seen": 0,
                "known_patterns": 0,
                "unknown_patterns": 0,
                "resolution_rate": 0.0,
                "failure_rate": 0.0,
            }
        )
        self._role_stats: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "forms_seen": 0,
                "known_patterns": 0,
                "resolution_rate": 0.0,
            }
        )
        self._load()

    def _load(self) -> None:
        if not self.storage_path.exists():
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            for pdata in data.get("patterns", []):
                pattern = FormPattern.from_dict(pdata)
                self.matcher.add_pattern(pattern)

            for odata in data.get("observations", [])[-self.config.max_observations :]:
                # Convert matched_fingerprint dict back to FormFingerprint
                if "matched_fingerprint" in odata and isinstance(odata["matched_fingerprint"], dict):
                    fp_data = odata["matched_fingerprint"]
                    # Filter to only FormFingerprint constructor arguments
                    fingerprint_args = {
                        "control_count": fp_data.get("control_count"),
                        "control_distribution": ControlDistribution(**fp_data.get("control_distribution", {})),
                        "category_distribution": QuestionCategoryDistribution(**fp_data.get("category_distribution", {})),
                        "required_count": fp_data.get("required_count"),
                        "optional_count": fp_data.get("optional_count"),
                        "radio_group_count": fp_data.get("radio_group_count"),
                        "select_count": fp_data.get("select_count"),
                        "combobox_count": fp_data.get("combobox_count"),
                        "checkbox_count": fp_data.get("checkbox_count"),
                        "step_count": fp_data.get("step_count"),
                        "has_review": fp_data.get("has_review"),
                        "has_submit": fp_data.get("has_submit"),
                        "fingerprint_hash": fp_data.get("fingerprint_hash"),
                        "timestamp": fp_data.get("timestamp", time.monotonic()),
                    }
                    odata["matched_fingerprint"] = FormFingerprint(**fingerprint_args)
                # Convert field_concepts_observed dicts back to FieldConcept
                if "field_concepts_observed" in odata:
                    odata["field_concepts_observed"] = [
                        FieldConcept(**fc) if isinstance(fc, dict) else fc
                        for fc in odata["field_concepts_observed"]
                    ]
                self._observations.append(PatternObservation(**odata))

            self._company_stats = defaultdict(
                lambda: {
                    "forms_seen": 0,
                    "known_patterns": 0,
                    "unknown_patterns": 0,
                    "resolution_rate": 0.0,
                    "failure_rate": 0.0,
                },
                data.get("company_stats", {}),
            )
            self._role_stats = defaultdict(
                lambda: {"forms_seen": 0, "known_patterns": 0, "resolution_rate": 0.0},
                data.get("role_stats", {}),
            )
        except Exception as exc:
            print(f"[pattern_learning] Load failed: {type(exc).__name__}: {exc}")

    def save(self) -> None:
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)

            patterns_data = [p.to_dict() for p in self.matcher.get_all_patterns()]
            observations_data = [o.to_dict() for o in self._observations]

            data = {
                "version": 1,
                "saved_at": time.monotonic(),
                "patterns": patterns_data,
                "observations": observations_data,
                "company_stats": dict(self._company_stats),
                "role_stats": dict(self._role_stats),
            }

            tmp_path = self.storage_path.with_suffix(".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.storage_path)
        except Exception as exc:
            print(f"[pattern_learning] Save failed: {type(exc).__name__}: {exc}")

    def record_form_observation(
        self,
        application_id: str,
        job_id: str,
        company: str,
        outcome: str,
        duration_ms: int,
        snapshot: FormSnapshot,
        step_count: int = 1,
        has_review: bool = False,
        has_submit: bool = False,
        transition_results: list[dict[str, Any]] | None = None,
        role_category: str | None = None,
    ) -> PatternObservation | None:
        fingerprint = compute_form_fingerprint(
            snapshot, step_count, has_review, has_submit
        )

        matches = self.matcher.match(fingerprint, company, role_category)
        matched_pattern = matches[0].pattern if matches else None

        if matched_pattern:
            matched_pattern.record_success()
            if self.config.auto_promote and matched_pattern.should_promote(
                self.config.min_promotion_usage, self.config.min_promotion_success_rate
            ):
                matched_pattern.promote()
                self._emit_event("PATTERN_PROMOTED", matched_pattern)

            self._update_company_stats(company, True)
            if role_category:
                self._update_role_stats(role_category, True)
        else:
            self._update_company_stats(company, False)
            if role_category:
                self._update_role_stats(role_category, False)

        field_concepts = self._extract_field_concepts(snapshot)
        workflow_shape = self._extract_workflow_shape(
            snapshot, step_count, has_review, has_submit
        )

        observation = PatternObservation(
            observation_id=f"obs_{uuid.uuid4().hex[:12]}",
            pattern_id=matched_pattern.pattern_id if matched_pattern else "unknown",
            application_id=application_id,
            job_id=job_id,
            company=company,
            outcome=outcome,
            duration_ms=duration_ms,
            matched_fingerprint=fingerprint,
            field_concepts_observed=field_concepts,
            workflow_shape=workflow_shape,
            transition_results=transition_results or [],
            timestamp=time.monotonic(),
        )

        self._observations.append(observation)
        self._prune_observations()

        if matched_pattern:
            self._check_and_learn_new_pattern(
                fingerprint, field_concepts, workflow_shape, company, role_category
            )

        self.save()
        return observation

    def record_form_outcome(
        self,
        application_id: str,
        job_id: str,
        company: str,
        outcome: str,
        duration_ms: int,
        snapshot: FormSnapshot,
        pattern_id: str | None,
        step_count: int = 1,
        has_review: bool = False,
        has_submit: bool = False,
        transition_results: list[dict[str, Any]] | None = None,
        drift_detected: bool = False,
        drift_details: dict[str, Any] | None = None,
    ) -> PatternObservation | None:
        # Skip pattern learning if no valid form snapshot is available
        if snapshot is None:
            return None

        fingerprint = compute_form_fingerprint(
            snapshot, step_count, has_review, has_submit
        )

        pattern = None
        if pattern_id and pattern_id != "unknown":
            for p in self.matcher.get_all_patterns():
                if p.pattern_id == pattern_id:
                    pattern = p
                    break

        if pattern:
            if outcome in ("applied", "confirmed"):
                pattern.record_success()
            else:
                pattern.record_failure()
                if self.config.auto_demote and pattern.should_demote(
                    self.config.max_failure_rate_for_demotion,
                    self.config.max_drift_ratio_for_demotion,
                ):
                    pattern.demote()
                    self._emit_event("PATTERN_DEMOTED", pattern)

            if drift_detected:
                pattern.record_drift()
                self._emit_event("FORM_PATTERN_DRIFT", pattern, drift_details)

        field_concepts = self._extract_field_concepts(snapshot)
        workflow_shape = self._extract_workflow_shape(
            snapshot, step_count, has_review, has_submit
        )

        observation = PatternObservation(
            observation_id=f"obs_{uuid.uuid4().hex[:12]}",
            pattern_id=pattern_id or "unknown",
            application_id=application_id,
            job_id=job_id,
            company=company,
            outcome=outcome,
            duration_ms=duration_ms,
            matched_fingerprint=fingerprint,
            field_concepts_observed=field_concepts,
            workflow_shape=workflow_shape,
            transition_results=transition_results or [],
            drift_detected=drift_detected,
            drift_details=drift_details or {},
            timestamp=time.monotonic(),
        )

        self._observations.append(observation)
        self._prune_observations()
        self.save()
        return observation

    def record_pattern_mismatch(
        self,
        fingerprint: FormFingerprint,
        expected_pattern: FormPattern,
        company: str,
        drift_details: dict[str, Any],
    ) -> None:
        expected_pattern.record_drift()
        self._emit_event("FORM_PATTERN_DRIFT", expected_pattern, drift_details)
        self.save()

    def _extract_field_concepts(self, snapshot: FormSnapshot) -> list[FieldConcept]:
        concepts = []
        from apps.forms.classifier import get_classifier, QuestionCategory

        classifier = get_classifier()
        concept_counts = defaultdict(lambda: {"count": 0, "kinds": set(), "required": 0})

        for field in snapshot.fields:
            result = classifier.classify(field)
            cat = result.category.value
            concept_counts[cat]["count"] += 1
            concept_counts[cat]["kinds"].add(field.kind.value)
            if field.required:
                concept_counts[cat]["required"] += 1

        for concept, data in concept_counts.items():
            kinds = list(data["kinds"])
            entity = self._extract_entity_from_concept(concept, snapshot.fields)
            concepts.append(
                FieldConcept(
                    concept=concept,
                    expected_control_kinds=kinds,
                    entity_slot=entity,
                    required=data["required"] > 0,
                    frequency=data["count"],
                )
            )

        return concepts

    def _extract_entity_from_concept(
        self, concept: str, fields: list[Any]
    ) -> str | None:
        if concept == "YEARS_SKILL":
            for f in fields:
                if "skill" in f.question.lower() or "python" in f.question.lower():
                    return "skill"
        elif concept in ("COUNTRY", "COUNTRY_CODE"):
            return "country"
        elif concept in ("WORK_AUTHORIZATION", "SPONSORSHIP"):
            return "authorization"
        return None

    def _extract_workflow_shape(
        self,
        snapshot: FormSnapshot,
        step_count: int,
        has_review: bool,
        has_submit: bool,
    ) -> dict[str, Any]:
        steps = []
        for i in range(step_count):
            step_fields = [
                fc.concept
                for fc in self._extract_field_concepts(snapshot)
            ]
            steps.append(
                {
                    "index": i,
                    "semantic_fields": step_fields,
                    "required_count": len(
                        [
                            f
                            for f in snapshot.fields
                            if f.required
                        ]
                    ),
                }
            )

        return {
            "step_count": step_count,
            "has_review": has_review,
            "has_submit": has_submit,
            "steps": steps,
            "total_fields": len(snapshot.fields),
            "required_fields": sum(1 for f in snapshot.fields if f.required),
        }

    def _check_and_learn_new_pattern(
        self,
        fingerprint: FormFingerprint,
        field_concepts: list[FieldConcept],
        workflow_shape: dict[str, Any],
        company: str,
        role_category: str | None,
    ) -> FormPattern | None:
        if len(self.matcher.get_all_patterns()) >= self.config.max_patterns:
            self._evict_stale_patterns()

        pattern_id = f"pat_{uuid.uuid4().hex[:12]}"
        workflow_steps = [
            WorkflowStepPattern(
                index=s["index"],
                semantic_fields=s["semantic_fields"],
                required_field_count=s["required_count"],
                control_distribution={},
                step_signature=f"step_{s['index']}",
            )
            for s in workflow_shape.get("steps", [])
        ]

        transition_profile = {
            "has_review": workflow_shape.get("has_review", False),
            "has_submit": workflow_shape.get("has_submit", False),
            "step_count": workflow_shape.get("step_count", 1),
        }

        control_types = {}
        for fc in field_concepts:
            for kind in fc.expected_control_kinds:
                control_types[kind] = control_types.get(kind, 0) + 1

        pattern = FormPattern(
            pattern_id=pattern_id,
            fingerprint=fingerprint,
            field_concepts=field_concepts,
            control_types=control_types,
            step_count=workflow_shape.get("step_count", 1),
            workflow_steps=workflow_steps,
            transition_profile=transition_profile,
            scope=PatternScope.COMPANY if company else PatternScope.GLOBAL,
            company=company,
            role_category=role_category,
            usage_count=1,
            success_count=1,
            status=PatternStatus.CANDIDATE,
        )

        self.matcher.add_pattern(pattern)
        self._emit_event("FORM_PATTERN_MATCH" if False else "FORM_PATTERN_MISS", pattern)
        return pattern

    def _update_company_stats(self, company: str, known: bool) -> None:
        stats = self._company_stats[company]
        stats["forms_seen"] += 1
        if known:
            stats["known_patterns"] += 1
        else:
            stats["unknown_patterns"] += 1
        total = stats["known_patterns"] + stats["unknown_patterns"]
        stats["resolution_rate"] = stats["known_patterns"] / total if total > 0 else 0.0

    def _update_role_stats(self, role: str, known: bool) -> None:
        stats = self._role_stats[role]
        stats["forms_seen"] += 1
        if known:
            stats["known_patterns"] += 1
        total = stats["known_patterns"]
        stats["resolution_rate"] = stats["known_patterns"] / stats["forms_seen"] if stats["forms_seen"] > 0 else 0.0

    def _prune_observations(self) -> None:
        if len(self._observations) > self.config.max_observations:
            cutoff = time.monotonic() - (self.config.observation_retention_days * 86400)
            self._observations = [
                o for o in self._observations if o.timestamp > cutoff
            ][-self.config.max_observations :]

    def _evict_stale_patterns(self) -> None:
        patterns = self.matcher.get_all_patterns()
        candidates = [
            p
            for p in patterns
            if p.status == PatternStatus.CANDIDATE and p.usage_count == 1
        ]
        candidates.sort(key=lambda p: p.created_at)
        for p in candidates[: len(candidates) // 4]:
            self.matcher.remove_pattern(p.pattern_id)

    def _emit_event(
        self,
        event_type: str,
        pattern: FormPattern,
        details: dict[str, Any] | None = None,
    ) -> None:
        try:
            from apps.observability.integration import get_current_context
            ctx = get_current_context()
            if ctx:
                ctx.count(f"patterns.{event_type.lower()}", 1)
                ctx.record(
                    f"pattern.{event_type.lower()}",
                    0,
                    pattern_id=pattern.pattern_id,
                    confidence=pattern.confidence,
                    status=pattern.status.value,
                    **(details or {}),
                )
        except Exception:
            pass

    def get_learning_stats(self) -> dict[str, Any]:
        patterns = self.matcher.get_all_patterns()
        return {
            "total_patterns": len(patterns),
            "by_status": {
                s.value: sum(1 for p in patterns if p.status == s)
                for s in PatternStatus
            },
            "by_scope": {
                s.value: sum(1 for p in patterns if p.scope == s)
                for s in PatternScope
            },
            "total_observations": len(self._observations),
            "company_stats": dict(self._company_stats),
            "role_stats": dict(self._role_stats),
            "matcher_stats": self.matcher.stats(),
        }

    def get_hot_patterns(self, limit: int = 20) -> list[FormPattern]:
        patterns = self.matcher.get_all_patterns()
        patterns.sort(key=lambda p: p.usage_count, reverse=True)
        return patterns[:limit]

    def get_problematic_patterns(self, limit: int = 20) -> list[FormPattern]:
        patterns = [
            p for p in self.matcher.get_all_patterns() if p.failure_count > 0
        ]
        patterns.sort(key=lambda p: p.failure_count / max(1, p.usage_count), reverse=True)
        return patterns[:limit]

    def explain_match(
        self, fingerprint: FormFingerprint, pattern: FormPattern
    ) -> dict[str, Any]:
        sim = self.matcher._compute_similarity(fingerprint, pattern.fingerprint)
        breakdown = self.matcher._similarity_breakdown(fingerprint, pattern.fingerprint)
        return {
            "pattern_id": pattern.pattern_id,
            "overall_similarity": sim,
            "breakdown": breakdown,
            "pattern_confidence": pattern.confidence,
            "pattern_status": pattern.status.value,
            "pattern_usage": pattern.usage_count,
        }