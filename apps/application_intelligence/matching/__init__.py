"""Candidate-JD Matching Engine — Evidence-First Matching System.

This module implements the core matching logic that compares the complete
candidate profile against the complete job description, producing:
- Requirement-to-evidence mappings
- Transparent relevance scoring
- Project/experience selection with evidence strength
- Configurable weighting system
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from apps.application_intelligence.context.schemas import JobAnalysis, JobRequirement, RequirementClassification
from apps.candidate_intelligence.evidence.schemas import EvidenceRecord, EvidenceRepository, EntityType
from apps.candidate_intelligence.profile.schemas import CandidateProfile, EmploymentRecord, ProjectRecord, SkillRecord

logger = logging.getLogger(__name__)


@dataclass
class RequirementEvidenceMatch:
    """Mapping between a JD requirement and candidate evidence."""
    requirement_id: str
    requirement_description: str
    requirement_category: str
    classification: str
    priority: str

    # Matching evidence
    matching_skills: list[SkillRecord] = None
    matching_experiences: list[EmploymentRecord] = None
    matching_projects: list[ProjectRecord] = None
    matching_achievements: list[Any] = None

    # Evidence strength
    direct_evidence: bool = False  # Professional experience
    transferable_evidence: bool = False  # Internship/freelance/project
    theoretical_only: bool = False  # Only academic/familiarity

    # Strength scores (0-1)
    skill_match_score: float = 0.0
    experience_match_score: float = 0.0
    project_match_score: float = 0.0
    overall_match_score: float = 0.0

    # Evidence IDs for traceability
    evidence_ids: list[str] = None

    # Gap analysis
    missing_info: list[str] = None
    confidence: float = 0.0

    def __post_init__(self):
        if self.matching_skills is None:
            self.matching_skills = []
        if self.matching_experiences is None:
            self.matching_experiences = []
        if self.matching_projects is None:
            self.matching_projects = []
        if self.matching_achievements is None:
            self.matching_achievements = []
        if self.evidence_ids is None:
            self.evidence_ids = []
        if self.missing_info is None:
            self.missing_info = []


@dataclass
class MatchingResult:
    """Complete result of candidate-JD matching."""
    job_analysis: JobAnalysis
    candidate_profile: CandidateProfile

    # Per-requirement matches
    requirement_matches: list[RequirementEvidenceMatch] = None

    # Selected items for resume
    selected_experiences: list[EmploymentRecord] = None
    selected_projects: list[ProjectRecord] = None
    selected_skills: list[SkillRecord] = None

    # Dimension scores
    technical_skill_alignment: float = 0.0
    experience_relevance: float = 0.0
    project_relevance: float = 0.0
    responsibility_alignment: float = 0.0
    domain_alignment: float = 0.0
    architecture_relevance: float = 0.0
    ownership_relevance: float = 0.0
    quantifiable_impact: float = 0.0
    preferred_skill_alignment: float = 0.0
    evidence_strength: float = 0.0

    # Overall scores
    requirement_coverage: float = 0.0  # % of mandatory requirements with evidence
    final_relevance_score: float = 0.0  # Weighted composite

    # Weight configuration used
    weights: dict[str, float] = None

    # Missing requirements
    uncovered_mandatory: list[str] = None
    uncovered_preferred: list[str] = None

    def __post_init__(self):
        if self.requirement_matches is None:
            self.requirement_matches = []
        if self.selected_experiences is None:
            self.selected_experiences = []
        if self.selected_projects is None:
            self.selected_projects = []
        if self.selected_skills is None:
            self.selected_skills = []
        if self.weights is None:
            self.weights = {}
        if self.uncovered_mandatory is None:
            self.uncovered_mandatory = []
        if self.uncovered_preferred is None:
            self.uncovered_preferred = []


class MatchingConfig:
    """Configuration for matching weights."""

    DEFAULT_WEIGHTS = {
        "technical_skill_alignment": 0.25,
        "experience_relevance": 0.20,
        "project_relevance": 0.15,
        "responsibility_alignment": 0.15,
        "domain_alignment": 0.10,
        "architecture_relevance": 0.05,
        "ownership_relevance": 0.05,
        "quantifiable_impact": 0.03,
        "preferred_skill_alignment": 0.02,
    }

    def __init__(self, weights: dict[str, float] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()
        # Normalize
        total = sum(self.weights.values())
        if total > 0:
            self.weights = {k: v/total for k, v in self.weights.items()}


class CandidateJDMatcher:
    """Matches candidate evidence to job requirements."""

    def __init__(
        self,
        candidate_profile: CandidateProfile,
        evidence_repo: EvidenceRepository,
        config: MatchingConfig = None,
    ):
        self.profile = candidate_profile
        self.evidence_repo = evidence_repo
        self.config = config or MatchingConfig()

    def match(self, job_analysis: JobAnalysis) -> MatchingResult:
        """Perform complete candidate-JD matching."""

        result = MatchingResult(
            job_analysis=job_analysis,
            candidate_profile=self.profile,
            weights=self.config.weights.copy(),
        )

        # Step 1: Match each requirement to evidence
        for req in job_analysis.requirements:
            match = self._match_requirement(req)
            result.requirement_matches.append(match)

        # Step 2: Select best experiences and projects
        result.selected_experiences = self._select_experiences(job_analysis, result.requirement_matches)
        result.selected_projects = self._select_projects(job_analysis, result.requirement_matches)
        result.selected_skills = self._select_skills(job_analysis, result.requirement_matches)

        # Step 3: Calculate dimension scores
        self._calculate_dimension_scores(result, job_analysis)

        # Step 4: Calculate final relevance score
        self._calculate_final_score(result)

        # Step 5: Identify uncovered requirements
        self._identify_gaps(result)

        return result

    def _match_requirement(self, requirement: JobRequirement) -> RequirementEvidenceMatch:
        """Match a single JD requirement to candidate evidence."""

        match = RequirementEvidenceMatch(
            requirement_id=requirement.requirement_id,
            requirement_description=requirement.description,
            requirement_category=requirement.category,
            classification=requirement.classification.value,
            priority=requirement.priority.value,
        )

        req_keywords = set(k.lower() for k in requirement.keywords)

        # Match skills
        for skill in self.profile.skills:
            skill_lower = skill.name.lower()
            if skill_lower in req_keywords or any(kw in skill_lower for kw in req_keywords):
                match.matching_skills.append(skill)
                match.evidence_ids.append(f"skill_{skill.name}")
                match.direct_evidence = True

        # Match experiences
        for emp in self.profile.employment:
            emp_techs = {t.lower() for t in emp.technologies}
            overlap = emp_techs & req_keywords

            if overlap:
                match.matching_experiences.append(emp)
                match.evidence_ids.append(f"emp_{emp.experience_id}")

                # Determine evidence type
                if emp.experience_type.value in ("full_time", "part_time", "contract"):
                    match.direct_evidence = True
                elif emp.experience_type.value in ("internship", "freelance"):
                    match.transferable_evidence = True
                else:
                    match.theoretical_only = True

        # Match projects
        for proj in self.profile.projects:
            proj_techs = {t.lower() for t in proj.technologies}
            overlap = proj_techs & req_keywords

            if overlap:
                match.matching_projects.append(proj)
                match.evidence_ids.append(f"proj_{proj.project_id}")
                match.transferable_evidence = True  # Projects are transferable

        # Calculate match scores
        match.skill_match_score = self._calc_skill_match(req_keywords, match.matching_skills)
        match.experience_match_score = self._calc_experience_match(req_keywords, match.matching_experiences)
        match.project_match_score = self._calc_project_match(req_keywords, match.matching_projects)

        # Overall match score
        match.overall_match_score = max(
            match.skill_match_score,
            match.experience_match_score,
            match.project_match_score,
        )

        # Confidence based on evidence quality
        match.confidence = self._calc_confidence(match)

        # Identify missing info
        if match.overall_match_score < 0.3:
            match.missing_info.append(f"No strong evidence for: {requirement.description}")

        return match

    def _calc_skill_match(self, req_keywords: set[str], skills: list[SkillRecord]) -> float:
        """Calculate skill match score."""
        if not req_keywords:
            return 0.0
        if not skills:
            return 0.0

        matched_keywords = set()
        for skill in skills:
            skill_lower = skill.name.lower()
            if skill_lower in req_keywords:
                matched_keywords.add(skill_lower)

        return len(matched_keywords) / len(req_keywords) if req_keywords else 0.0

    def _calc_experience_match(self, req_keywords: set[str], experiences: list[EmploymentRecord]) -> float:
        """Calculate experience match score."""
        if not req_keywords:
            return 0.0
        if not experiences:
            return 0.0

        # Score based on tech overlap and duration
        total_score = 0.0
        for emp in experiences:
            emp_techs = {t.lower() for t in emp.technologies}
            overlap = len(emp_techs & req_keywords)

            # Duration factor (capped at 5 years)
            duration_years = (emp.duration_months or 0) / 12
            duration_factor = min(1.0, duration_years / 5.0)

            # Experience type weight
            type_weight = {
                "full_time": 1.0,
                "part_time": 0.7,
                "contract": 0.8,
                "internship": 0.5,
                "freelance": 0.6,
            }.get(emp.experience_type.value, 0.5)

            emp_score = (overlap / max(1, len(req_keywords))) * duration_factor * type_weight
            total_score += emp_score

        return min(1.0, total_score)

    def _calc_project_match(self, req_keywords: set[str], projects: list[ProjectRecord]) -> float:
        """Calculate project match score."""
        if not req_keywords:
            return 0.0
        if not projects:
            return 0.0

        total_score = 0.0
        for proj in projects:
            proj_techs = {t.lower() for t in proj.technologies}
            overlap = len(proj_techs & req_keywords)

            # Contribution type weight
            contrib_weight = {
                "sole_owner": 1.0,
                "primary_contributor": 0.8,
                "significant_contributor": 0.6,
                "contributor": 0.4,
                "minor_contributor": 0.2,
            }.get(proj.my_role.lower().replace(" ", "_"), 0.5)

            # Metrics bonus
            metrics_bonus = 0.1 if proj.verified_metrics else 0.0

            proj_score = (overlap / max(1, len(req_keywords))) * contrib_weight + metrics_bonus
            total_score += proj_score

        return min(1.0, total_score)

    def _calc_confidence(self, match: RequirementEvidenceMatch) -> float:
        """Calculate confidence in the match."""
        confidence = 0.0

        if match.direct_evidence:
            confidence += 0.5
        if match.transferable_evidence:
            confidence += 0.3
        if match.theoretical_only:
            confidence += 0.1

        # Boost for multiple evidence types
        evidence_types = sum([
            bool(match.matching_skills),
            bool(match.matching_experiences),
            bool(match.matching_projects),
        ])
        confidence += evidence_types * 0.1

        # Boost for high match score
        confidence += match.overall_match_score * 0.3

        return min(1.0, confidence)

    def _select_experiences(
        self,
        job_analysis: JobAnalysis,
        requirement_matches: list[RequirementEvidenceMatch],
    ) -> list[EmploymentRecord]:
        """Select and rank experiences for resume."""

        # Score each experience
        exp_scores = {}
        for emp in self.profile.employment:
            score = 0.0

            # Check requirement coverage
            for match in requirement_matches:
                if any(e.experience_id == emp.experience_id for e in match.matching_experiences):
                    score += match.overall_match_score * self._priority_weight(match.priority)

            # Recency bonus
            if emp.is_current:
                score += 0.2

            # Seniority relevance
            if job_analysis.seniority in ("senior", "staff", "principal", "lead"):
                if emp.experience_type.value in ("full_time", "contract") and (emp.duration_months or 0) >= 24:
                    score += 0.15

            exp_scores[emp.experience_id] = score

        # Sort by score
        sorted_exps = sorted(
            self.profile.employment,
            key=lambda e: exp_scores.get(e.experience_id, 0),
            reverse=True,
        )

        return sorted_exps[:5]  # Top 5

    def _select_projects(
        self,
        job_analysis: JobAnalysis,
        requirement_matches: list[RequirementEvidenceMatch],
    ) -> list[ProjectRecord]:
        """Select and rank projects for resume."""

        proj_scores = {}
        for proj in self.profile.projects:
            score = 0.0

            # Requirement coverage
            for match in requirement_matches:
                if any(p.project_id == proj.project_id for p in match.matching_projects):
                    score += match.overall_match_score * self._priority_weight(match.priority)

            # Contribution type
            contrib_weight = {
                "sole_owner": 0.3,
                "primary_contributor": 0.2,
                "significant_contributor": 0.15,
                "contributor": 0.1,
                "minor_contributor": 0.05,
            }.get(proj.my_role.lower().replace(" ", "_"), 0.05)
            score += contrib_weight

            # Metrics
            if proj.verified_metrics:
                score += 0.15

            # Recency
            if proj.is_ongoing:
                score += 0.1

            proj_scores[proj.project_id] = score

        sorted_projs = sorted(
            self.profile.projects,
            key=lambda p: proj_scores.get(p.project_id, 0),
            reverse=True,
        )

        return sorted_projs[:5]

    def _select_skills(
        self,
        job_analysis: JobAnalysis,
        requirement_matches: list[RequirementEvidenceMatch],
    ) -> list[SkillRecord]:
        """Select and prioritize skills for resume."""

        # Required skills first (primary_technologies is list of strings)
        required_skill_names = {s.lower() for s in job_analysis.primary_technologies}
        preferred_skill_names = {s.lower() for s in job_analysis.preferred_skills}

        selected = []

        # Add required skills that candidate has
        for skill in self.profile.skills:
            if skill.name.lower() in required_skill_names:
                selected.append(skill)

        # Add preferred skills
        for skill in self.profile.skills:
            if skill.name.lower() in preferred_skill_names and skill not in selected:
                selected.append(skill)

        # Add other relevant skills (from requirement matches)
        matched_skill_names = set()
        for match in requirement_matches:
            for skill in match.matching_skills:
                matched_skill_names.add(skill.name.lower())

        for skill in self.profile.skills:
            if skill.name.lower() in matched_skill_names and skill not in selected:
                selected.append(skill)

        # Add remaining skills up to limit
        for skill in self.profile.skills:
            if skill not in selected:
                selected.append(skill)

        return selected[:20]  # Limit to 20

    def _priority_weight(self, priority: str) -> float:
        """Convert priority string to weight."""
        weights = {
            "critical": 1.0,
            "high": 0.8,
            "medium": 0.6,
            "low": 0.4,
            "nice_to_have": 0.2,
        }
        return weights.get(priority.lower(), 0.5)

    def _calculate_dimension_scores(
        self,
        result: MatchingResult,
        job_analysis: JobAnalysis,
    ) -> None:
        """Calculate all dimension scores."""

        # Technical skill alignment
        result.technical_skill_alignment = self._score_technical_skills(job_analysis)

        # Experience relevance
        result.experience_relevance = self._score_experience_relevance(job_analysis)

        # Project relevance
        result.project_relevance = self._score_project_relevance(job_analysis)

        # Responsibility alignment
        result.responsibility_alignment = self._score_responsibility_alignment(job_analysis)

        # Domain alignment
        result.domain_alignment = self._score_domain_alignment(job_analysis)

        # Architecture relevance (for senior roles)
        result.architecture_relevance = self._score_architecture_relevance(job_analysis)

        # Ownership relevance
        result.ownership_relevance = self._score_ownership_relevance(job_analysis)

        # Quantifiable impact
        result.quantifiable_impact = self._score_quantifiable_impact(job_analysis)

        # Preferred skill alignment
        result.preferred_skill_alignment = self._score_preferred_skills(job_analysis)

        # Evidence strength
        result.evidence_strength = self._score_evidence_strength(result.requirement_matches)

        # Requirement coverage
        mandatory_reqs = [m for m in result.requirement_matches if m.classification == "mandatory"]
        covered_mandatory = [m for m in mandatory_reqs if m.overall_match_score > 0.3]
        result.requirement_coverage = len(covered_mandatory) / max(1, len(mandatory_reqs))

    def _score_technical_skills(self, job_analysis: JobAnalysis) -> float:
        """Score technical skill alignment."""
        primary_tech = set(t.lower() for t in job_analysis.primary_technologies)
        candidate_skills = {s.name.lower() for s in self.profile.skills}

        if not primary_tech:
            return 0.5

        overlap = primary_tech & candidate_skills
        return len(overlap) / len(primary_tech)

    def _score_experience_relevance(self, job_analysis: JobAnalysis) -> float:
        """Score experience relevance."""
        if not self.profile.employment:
            return 0.0

        total_score = 0.0
        for emp in self.profile.employment:
            emp_techs = {t.lower() for t in emp.technologies}
            primary_tech = {t.lower() for t in job_analysis.primary_technologies}
            overlap = len(emp_techs & primary_tech)

            if overlap > 0:
                duration_factor = min(1.0, (emp.duration_months or 0) / 60)
                total_score += (overlap / len(primary_tech)) * duration_factor

        return min(1.0, total_score)

    def _score_project_relevance(self, job_analysis: JobAnalysis) -> float:
        """Score project relevance."""
        if not self.profile.projects:
            return 0.0

        primary_tech = {t.lower() for t in job_analysis.primary_technologies}
        total_score = 0.0

        for proj in self.profile.projects:
            proj_techs = {t.lower() for t in proj.technologies}
            overlap = len(proj_techs & primary_tech)

            if overlap > 0:
                contrib_weight = {
                    "sole_owner": 1.0,
                    "primary_contributor": 0.8,
                    "significant_contributor": 0.6,
                }.get(proj.my_role.lower().replace(" ", "_"), 0.4)

                total_score += (overlap / len(primary_tech)) * contrib_weight

        return min(1.0, total_score)

    def _score_responsibility_alignment(self, job_analysis: JobAnalysis) -> float:
        """Score responsibility alignment."""
        if not job_analysis.responsibilities:
            return 0.5

        # Check if candidate's experience responsibilities align
        alignment_count = 0
        for emp in self.profile.employment:
            for resp in emp.responsibilities:
                resp_lower = resp.lower()
                for jd_resp in job_analysis.responsibilities:
                    jd_lower = jd_resp.lower()
                    # Simple keyword overlap
                    jd_keywords = set(jd_lower.split())
                    resp_keywords = set(resp_lower.split())
                    overlap = jd_keywords & resp_keywords
                    if len(overlap) >= 2:
                        alignment_count += 1
                        break

        return min(1.0, alignment_count / max(1, len(job_analysis.responsibilities)))

    def _score_domain_alignment(self, job_analysis: JobAnalysis) -> float:
        """Score domain alignment."""
        if not job_analysis.domain_requirements:
            return 0.5

        # Check candidate's projects and experience for domain
        candidate_domains = set()
        for proj in self.profile.projects:
            if proj.domain:
                candidate_domains.add(proj.domain)

        overlap = candidate_domains & set(job_analysis.domain_requirements)
        return len(overlap) / len(job_analysis.domain_requirements)

    def _score_architecture_relevance(self, job_analysis: JobAnalysis) -> float:
        """Score architecture relevance for senior roles."""
        if job_analysis.seniority not in ("senior", "staff", "principal", "lead"):
            return 0.5

        # Look for architecture keywords in experience
        arch_keywords = {"microservices", "distributed systems", "system design", "scalability", "architecture", "api design", "database design"}

        found = 0
        for emp in self.profile.employment:
            for resp in emp.responsibilities:
                if any(kw in resp.lower() for kw in arch_keywords):
                    found += 1

        return min(1.0, found / 3)

    def _score_ownership_relevance(self, job_analysis: JobAnalysis) -> float:
        """Score ownership/leadership relevance."""
        ownership_indicators = 0

        for emp in self.profile.employment:
            if "lead" in emp.role.lower() or "owner" in emp.role.lower():
                ownership_indicators += 1
            for resp in emp.responsibilities:
                if any(kw in resp.lower() for kw in ["led", "owned", "drove", "architected", "spearheaded"]):
                    ownership_indicators += 1

        for proj in self.profile.projects:
            if proj.team_size == 1 or "sole" in proj.my_role.lower():
                ownership_indicators += 1

        return min(1.0, ownership_indicators / 5)

    def _score_quantifiable_impact(self, job_analysis: JobAnalysis) -> float:
        """Score presence of quantifiable metrics."""
        metric_count = 0

        for emp in self.profile.employment:
            metric_count += len(emp.verified_metrics)

        for proj in self.profile.projects:
            metric_count += len(proj.verified_metrics)

        return min(1.0, metric_count / 5)

    def _score_preferred_skills(self, job_analysis: JobAnalysis) -> float:
        """Score preferred skill alignment."""
        preferred = set(s.lower() for s in job_analysis.preferred_skills)
        candidate = {s.name.lower() for s in self.profile.skills}

        if not preferred:
            return 0.5

        overlap = preferred & candidate
        return len(overlap) / len(preferred)

    def _score_evidence_strength(self, matches: list[RequirementEvidenceMatch]) -> float:
        """Score overall evidence strength."""
        if not matches:
            return 0.0

        total_confidence = sum(m.confidence for m in matches)
        return total_confidence / len(matches)

    def _calculate_final_score(self, result: MatchingResult) -> None:
        """Calculate weighted final relevance score."""

        score = 0.0
        for dimension, weight in self.config.weights.items():
            value = getattr(result, dimension, 0.0)
            score += value * weight

        result.final_relevance_score = score

    def _identify_gaps(self, result: MatchingResult) -> None:
        """Identify uncovered requirements."""

        for match in result.requirement_matches:
            if match.overall_match_score < 0.3:
                if match.classification == "mandatory":
                    result.uncovered_mandatory.append(match.requirement_description)
                else:
                    result.uncovered_preferred.append(match.requirement_description)


# Convenience function
def match_candidate_to_job(
    candidate_profile: CandidateProfile,
    evidence_repo: EvidenceRepository,
    job_analysis: JobAnalysis,
    weights: dict[str, float] = None,
) -> MatchingResult:
    """Convenience function to match candidate to job."""
    config = MatchingConfig(weights)
    matcher = CandidateJDMatcher(candidate_profile, evidence_repo, config)
    return matcher.match(job_analysis)
