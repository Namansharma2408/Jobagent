from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from apps.applications.intelligence.form_fingerprint import FormFingerprint, compute_form_fingerprint
from apps.applications.patterns.form_pattern import FormPattern, PatternScope, PatternStatus


@dataclass
class PatternMatch:
    pattern: FormPattern
    confidence: float
    match_type: str
    similarity_details: dict[str, Any]
    is_exact: bool = False


class PatternMatcher:
    def __init__(
        self,
        exact_match_threshold: float = 0.95,
        company_match_threshold: float = 0.85,
        global_match_threshold: float = 0.75,
        partial_match_threshold: float = 0.60,
        max_candidates: int = 10,
    ):
        self.exact_match_threshold = exact_match_threshold
        self.company_match_threshold = company_match_threshold
        self.global_match_threshold = global_match_threshold
        self.partial_match_threshold = partial_match_threshold
        self.max_candidates = max_candidates

        self._patterns_by_fingerprint: dict[str, FormPattern] = {}
        self._patterns_by_company: dict[str, list[FormPattern]] = {}
        self._global_patterns: list[FormPattern] = []
        self._concept_index: dict[str, list[FormPattern]] = {}
        self._control_dist_index: dict[str, list[FormPattern]] = {}

    def add_pattern(self, pattern: FormPattern) -> None:
        if pattern.status == PatternStatus.SUSPENDED:
            return

        fp_hash = pattern.fingerprint.fingerprint_hash
        if fp_hash not in self._patterns_by_fingerprint:
            self._patterns_by_fingerprint[fp_hash] = pattern

        if pattern.scope == PatternScope.COMPANY and pattern.company:
            if pattern.company not in self._patterns_by_company:
                self._patterns_by_company[pattern.company] = []
            self._patterns_by_company[pattern.company].append(pattern)

        if pattern.scope == PatternScope.GLOBAL:
            self._global_patterns.append(pattern)

        for fc in pattern.field_concepts:
            if fc.concept not in self._concept_index:
                self._concept_index[fc.concept] = []
            self._concept_index[fc.concept].append(pattern)

        ctrl_key = "|".join(sorted(pattern.control_types.keys()))
        if ctrl_key not in self._control_dist_index:
            self._control_dist_index[ctrl_key] = []
        self._control_dist_index[ctrl_key].append(pattern)

    def remove_pattern(self, pattern_id: str) -> bool:
        removed = False
        for fp_hash, pattern in list(self._patterns_by_fingerprint.items()):
            if pattern.pattern_id == pattern_id:
                del self._patterns_by_fingerprint[fp_hash]
                removed = True
                break

        for company, patterns in self._patterns_by_company.items():
            self._patterns_by_company[company] = [
                p for p in patterns if p.pattern_id != pattern_id
            ]

        self._global_patterns = [
            p for p in self._global_patterns if p.pattern_id != pattern_id
        ]

        for concept, patterns in self._concept_index.items():
            self._concept_index[concept] = [
                p for p in patterns if p.pattern_id != pattern_id
            ]

        for ctrl_key, patterns in self._control_dist_index.items():
            self._control_dist_index[ctrl_key] = [
                p for p in patterns if p.pattern_id != pattern_id
            ]

        return removed

    def match(
        self,
        fingerprint: FormFingerprint,
        company: str | None = None,
        role_category: str | None = None,
    ) -> list[PatternMatch]:
        candidates = []

        exact_match = self._match_exact(fingerprint)
        if exact_match:
            candidates.append(exact_match)

        if company:
            company_matches = self._match_company(fingerprint, company)
            candidates.extend(company_matches)

        global_matches = self._match_global(fingerprint, role_category)
        candidates.extend(global_matches)

        partial_matches = self._match_partial(fingerprint, company, role_category)
        candidates.extend(partial_matches)

        seen_ids = set()
        unique_candidates = []
        for c in candidates:
            if c.pattern.pattern_id not in seen_ids:
                seen_ids.add(c.pattern.pattern_id)
                unique_candidates.append(c)

        unique_candidates.sort(key=lambda x: x.confidence, reverse=True)
        return unique_candidates[: self.max_candidates]

    def _match_exact(self, fingerprint: FormFingerprint) -> PatternMatch | None:
        pattern = self._patterns_by_fingerprint.get(fingerprint.fingerprint_hash)
        if pattern and pattern.status in (PatternStatus.AUTHORITATIVE, PatternStatus.CANDIDATE):
            return PatternMatch(
                pattern=pattern,
                confidence=1.0,
                match_type="exact_fingerprint",
                similarity_details={"fingerprint_hash": fingerprint.fingerprint_hash},
                is_exact=True,
            )
        return None

    def _match_company(
        self, fingerprint: FormFingerprint, company: str
    ) -> list[PatternMatch]:
        patterns = self._patterns_by_company.get(company, [])
        matches = []
        for pattern in patterns:
            if pattern.status == PatternStatus.SUSPENDED:
                continue
            sim = self._compute_similarity(fingerprint, pattern.fingerprint)
            if sim >= self.company_match_threshold:
                matches.append(
                    PatternMatch(
                        pattern=pattern,
                        confidence=sim * pattern.confidence,
                        match_type="company_fingerprint",
                        similarity_details=self._similarity_breakdown(
                            fingerprint, pattern.fingerprint
                        ),
                    )
                )
        return matches

    def _match_global(
        self, fingerprint: FormFingerprint, role_category: str | None
    ) -> list[PatternMatch]:
        patterns = self._global_patterns
        if role_category:
            patterns = [
                p for p in patterns if p.role_category == role_category or p.role_category is None
            ]

        matches = []
        for pattern in patterns:
            if pattern.status == PatternStatus.SUSPENDED:
                continue
            sim = self._compute_similarity(fingerprint, pattern.fingerprint)
            if sim >= self.global_match_threshold:
                matches.append(
                    PatternMatch(
                        pattern=pattern,
                        confidence=sim * pattern.confidence,
                        match_type="global_structural",
                        similarity_details=self._similarity_breakdown(
                            fingerprint, pattern.fingerprint
                        ),
                    )
                )
        return matches

    def _match_partial(
        self,
        fingerprint: FormFingerprint,
        company: str | None,
        role_category: str | None,
    ) -> list[PatternMatch]:
        all_patterns = list(self._patterns_by_fingerprint.values())
        all_patterns.extend(self._global_patterns)
        if company:
            all_patterns.extend(self._patterns_by_company.get(company, []))

        matches = []
        for pattern in all_patterns:
            if pattern.status == PatternStatus.SUSPENDED:
                continue
            sim = self._compute_similarity(fingerprint, pattern.fingerprint)
            if self.partial_match_threshold <= sim < self.global_match_threshold:
                matches.append(
                    PatternMatch(
                        pattern=pattern,
                        confidence=sim * pattern.confidence * 0.7,
                        match_type="partial_structural",
                        similarity_details=self._similarity_breakdown(
                            fingerprint, pattern.fingerprint
                        ),
                    )
                )
        return matches

    def _compute_similarity(
        self, fp1: FormFingerprint, fp2: FormFingerprint
    ) -> float:
        scores = []

        ctrl1 = fp1.control_distribution.to_dict()
        ctrl2 = fp2.control_distribution.to_dict()
        all_ctrl = set(ctrl1.keys()) | set(ctrl2.keys())
        ctrl_overlap = sum(min(ctrl1.get(k, 0), ctrl2.get(k, 0)) for k in all_ctrl)
        ctrl_total = max(sum(ctrl1.values()), sum(ctrl2.values()))
        if ctrl_total > 0:
            scores.append(("control_distribution", ctrl_overlap / ctrl_total, 0.25))

        cat1 = fp1.category_distribution.to_dict()
        cat2 = fp2.category_distribution.to_dict()
        all_cat = set(cat1.keys()) | set(cat2.keys())
        cat_overlap = sum(min(cat1.get(k, 0), cat2.get(k, 0)) for k in all_cat)
        cat_total = max(sum(cat1.values()), sum(cat2.values()))
        if cat_total > 0:
            scores.append(("category_distribution", cat_overlap / cat_total, 0.25))

        req_diff = abs(fp1.required_count - fp2.required_count)
        req_max = max(fp1.required_count, fp2.required_count, 1)
        scores.append(("required_fields", 1.0 - req_diff / req_max, 0.15))

        step_diff = abs(fp1.step_count - fp2.step_count)
        step_max = max(fp1.step_count, fp2.step_count, 1)
        scores.append(("step_count", 1.0 - step_diff / step_max, 0.10))

        review_match = 1.0 if fp1.has_review == fp2.has_review else 0.0
        scores.append(("has_review", review_match, 0.10))

        submit_match = 1.0 if fp1.has_submit == fp2.has_submit else 0.0
        scores.append(("has_submit", submit_match, 0.05))

        radio_diff = abs(fp1.radio_group_count - fp2.radio_group_count)
        radio_max = max(fp1.radio_group_count, fp2.radio_group_count, 1)
        scores.append(("radio_groups", 1.0 - radio_diff / radio_max, 0.05))

        select_diff = abs(fp1.select_count - fp2.select_count)
        select_max = max(fp1.select_count, fp2.select_count, 1)
        scores.append(("select_count", 1.0 - select_diff / select_max, 0.05))

        total_weight = sum(w for _, _, w in scores)
        weighted_sum = sum(score * weight for _, score, weight in scores)

        return weighted_sum / total_weight if total_weight > 0 else 0.0

    def _similarity_breakdown(
        self, fp1: FormFingerprint, fp2: FormFingerprint
    ) -> dict[str, Any]:
        breakdown = {}

        ctrl1 = fp1.control_distribution.to_dict()
        ctrl2 = fp2.control_distribution.to_dict()
        all_ctrl = set(ctrl1.keys()) | set(ctrl2.keys())
        ctrl_overlap = sum(min(ctrl1.get(k, 0), ctrl2.get(k, 0)) for k in all_ctrl)
        ctrl_total = max(sum(ctrl1.values()), sum(ctrl2.values()), 1)
        breakdown["control_distribution_overlap"] = ctrl_overlap / ctrl_total

        cat1 = fp1.category_distribution.to_dict()
        cat2 = fp2.category_distribution.to_dict()
        all_cat = set(cat1.keys()) | set(cat2.keys())
        cat_overlap = sum(min(cat1.get(k, 0), cat2.get(k, 0)) for k in all_cat)
        cat_total = max(sum(cat1.values()), sum(cat2.values()), 1)
        breakdown["category_distribution_overlap"] = cat_overlap / cat_total

        req_diff = abs(fp1.required_count - fp2.required_count)
        req_max = max(fp1.required_count, fp2.required_count, 1)
        breakdown["required_fields_similarity"] = 1.0 - req_diff / req_max

        breakdown["step_count_match"] = fp1.step_count == fp2.step_count
        breakdown["review_match"] = fp1.has_review == fp2.has_review
        breakdown["submit_match"] = fp1.has_submit == fp2.has_submit

        return breakdown

    def get_patterns_by_concept(self, concept: str) -> list[FormPattern]:
        return self._concept_index.get(concept, [])

    def get_company_patterns(self, company: str) -> list[FormPattern]:
        return self._patterns_by_company.get(company, [])

    def get_all_patterns(self) -> list[FormPattern]:
        return list(self._patterns_by_fingerprint.values())

    def stats(self) -> dict[str, Any]:
        return {
            "total_patterns": len(self._patterns_by_fingerprint),
            "company_patterns": sum(len(p) for p in self._patterns_by_company.values()),
            "global_patterns": len(self._global_patterns),
            "by_status": {
                status.value: sum(
                    1
                    for p in self._patterns_by_fingerprint.values()
                    if p.status == status
                )
                for status in PatternStatus
            },
            "concept_index_size": len(self._concept_index),
        }