"""Candidate Intelligence — Evidence Retrieval Engine.

Hybrid retrieval combining category filtering, keyword matching, skill matching,
and job-context-aware ranking.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from apps.candidate_intelligence.evidence.schemas import (
    EvidencePacket,
    EvidenceRecord,
    EvidenceRepository,
    RetrievedEvidence,
    MissingEvidence,
    EntityType,
    VerificationLevel,
    EvidenceClaim,
    EvidenceMetrics,
    ContributionType,
)
from apps.candidate_intelligence.profile.schemas import (
    CandidateProfile,
    VerificationStatus,
)
from apps.application_intelligence.context.schemas import JobContext


# ============================================================
# Retrieval Configuration
# ============================================================

@dataclass
class RetrievalConfig:
    max_results: int = 10
    min_relevance_score: float = 0.3
    require_job_context: bool = True
    boost_verified: float = 1.5
    boost_recent: float = 1.2
    boost_direct_contribution: float = 1.3


# ============================================================
# Question Classification Mapping (WS1 Integration)
# ============================================================

# Maps WS1 question categories to evidence entity types
CATEGORY_TO_ENTITY_TYPES = {
    "PERSONAL_INFO": [EntityType.EMPLOYMENT, EntityType.EDUCATION],
    "LOCATION": [EntityType.EMPLOYMENT, EntityType.PROJECT],
    "EDUCATION": [EntityType.EDUCATION],
    "PROFESSIONAL_EXPERIENCE": [EntityType.EMPLOYMENT, EntityType.PROJECT],
    "TECHNICAL_EXPERIENCE": [EntityType.PROJECT, EntityType.EMPLOYMENT, EntityType.SKILL],
    "PROJECT_EXPERIENCE": [EntityType.PROJECT],
    "BEHAVIORAL": [EntityType.EMPLOYMENT, EntityType.PROJECT, EntityType.ACHIEVEMENT],
    "MOTIVATION": [EntityType.EMPLOYMENT, EntityType.PROJECT, EntityType.ACHIEVEMENT],
    "WORK_AUTHORIZATION": [EntityType.WORK_AUTHORIZATION],
    "COMPENSATION": [EntityType.EMPLOYMENT],
    "PREFERENCES": [EntityType.PREFERENCE],
    "LEGAL_DECLARATION": [],
    "DEMOGRAPHICS": [],
}

# Maps WS1 subcategories to specific evidence filters
SUBCATEGORY_FILTERS = {
    "BACKEND_DEVELOPMENT": {"domain": ["backend", "automation_engineering", "full_stack"], "tech": ["python", "django", "fastapi", "postgresql", "redis", "docker"]},
    "FRONTEND_DEVELOPMENT": {"domain": ["frontend", "full_stack", "mobile_development"], "tech": ["react", "typescript", "tailwind", "next.js", "vue"]},
    "FULL_STACK": {"domain": ["full_stack"], "tech": []},
    "AI_ML_ENGINEERING": {"domain": ["ai_ml", "automation_engineering"], "tech": ["python", "langchain", "ollama", "rag", "neo4j", "mongodb"]},
    "DATA_ENGINEERING": {"domain": ["data_engineering"], "tech": ["python", "sql", "postgresql", "mongodb", "redis", "spark", "kafka"]},
    "DEVOPS_SRE": {"domain": ["devops", "infrastructure"], "tech": ["docker", "kubernetes", "terraform", "aws", "linux", "ci/cd"]},
    "MOBILE_DEVELOPMENT": {"domain": ["mobile_development"], "tech": ["react native", "expo", "typescript", "django", "postgresql"]},
    "PROGRAMMING_LANGUAGE": {"entity_type": EntityType.SKILL},
    "FRAMEWORK": {"entity_type": EntityType.SKILL},
    "DATABASE": {"entity_type": EntityType.SKILL},
    "CLOUD_PLATFORM": {"entity_type": EntityType.SKILL},
}


# ============================================================
# Retriever
# ============================================================

class EvidenceRetriever:
    """Hybrid evidence retrieval for question answering."""

    def __init__(self, repository: EvidenceRepository, config: RetrievalConfig = None):
        self.repository = repository
        self.config = config or RetrievalConfig()
        self._build_keyword_index()

    def _build_keyword_index(self) -> None:
        """Build inverted index for keyword retrieval."""
        self._keyword_index: dict[str, set[str]] = {}

        for eid, ev in self.repository.evidence.items():
            # Index claims
            for claim in ev.claims:
                words = self._tokenize(claim.claim_text)
                for word in words:
                    self._keyword_index.setdefault(word.lower(), set()).add(eid)

            # Index technologies
            for tech in ev.technologies:
                self._keyword_index.setdefault(tech.lower(), set()).add(eid)

            # Index entity name
            words = self._tokenize(ev.entity_name)
            for word in words:
                self._keyword_index.setdefault(word.lower(), set()).add(eid)

            # Index domain
            if ev.domain:
                self._keyword_index.setdefault(ev.domain.lower(), set()).add(eid)

    def _tokenize(self, text: str) -> list[str]:
        """Simple tokenization."""
        import re
        return [w for w in re.findall(r'\b\w+\b', text.lower()) if len(w) > 2]

    def retrieve(
        self,
        question_id: str,
        canonical_question_id: str,
        question_category: str,
        question_subcategory: str,
        question_text: str,
        job_context: JobContext = None,
        required_evidence_types: list[str] = None,
    ) -> EvidencePacket:
        """Main retrieval entry point."""

        # 1. Determine target entity types
        entity_types = self._get_target_entity_types(question_category, question_subcategory, required_evidence_types)

        # 2. Get candidate evidence by type
        candidates = self._get_candidates_by_type(entity_types)

        # 3. Apply job-context filtering
        if job_context and self.config.require_job_context:
            candidates = self._filter_by_job_context(candidates, job_context, question_subcategory)

        # 4. Keyword matching on question text
        candidates = self._score_by_keywords(candidates, question_text)

        # 5. Skill/technology matching
        candidates = self._score_by_skills(candidates, question_text, job_context)

        # 6. Rank and select top results
        ranked = self._rank_candidates(candidates, question_subcategory, job_context)

        # 7. Build retrieved evidence objects
        retrieved = self._build_retrieved_evidence(ranked[:self.config.max_results])

        # 8. Identify missing evidence
        missing = self._identify_missing_evidence(entity_types, retrieved, question_category, question_subcategory)

        return EvidencePacket(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            retrieved_evidence=retrieved,
            missing_evidence=missing,
            retrieval_strategy="HYBRID",
            retrieval_status="SUCCESS" if retrieved else "NO_EVIDENCE",
            total_candidates=len(candidates),
            filtered_count=len(retrieved),
            job_context_version=getattr(job_context, 'schema_version', '1.0') if job_context else "1.0",
            job_relevant_evidence_count=sum(1 for r in retrieved if r.relevance == "HIGH"),
        )

    def _get_target_entity_types(
        self,
        category: str,
        subcategory: str,
        required_evidence_types: list[str] = None,
    ) -> list[EntityType]:
        """Map question classification to evidence entity types."""
        types = set()

        # From category
        types.update(CATEGORY_TO_ENTITY_TYPES.get(category, []))

        # From subcategory
        sub_filter = SUBCATEGORY_FILTERS.get(subcategory, {})
        if "entity_type" in sub_filter:
            types.add(sub_filter["entity_type"])

        # From explicit requirements
        if required_evidence_types:
            for req in required_evidence_types:
                try:
                    types.add(EntityType(req.lower()))
                except ValueError:
                    pass

        return list(types) if types else [EntityType.EMPLOYMENT, EntityType.PROJECT]

    def _get_candidates_by_type(self, entity_types: list[EntityType]) -> list[EvidenceRecord]:
        """Get all evidence records matching entity types."""
        candidates = []
        for et in entity_types:
            candidates.extend(self.repository.get_by_type(et))
        return candidates

    def _filter_by_job_context(
        self,
        candidates: list[EvidenceRecord],
        job_context: JobContext,
        subcategory: str,
    ) -> list[EvidenceRecord]:
        """Filter evidence by job context relevance."""
        if not job_context:
            return candidates

        filtered = []

        # Get job requirements
        required_skills = [s.name.lower() for s in job_context.technical.required_skills()]
        preferred_skills = [s.name.lower() for s in job_context.technical.preferred_skills()]
        job_family = job_context.job_family.value if job_context.job_family else ""
        job_domain = job_context.classification.domain if job_context.classification else ""

        for ev in candidates:
            score = 0

            # Domain match
            if ev.domain and (ev.domain.lower() in job_domain.lower() or job_domain.lower() in ev.domain.lower()):
                score += 3

            # Technology match (required skills)
            for tech in ev.technologies:
                if tech.lower() in required_skills:
                    score += 2
                elif tech.lower() in preferred_skills:
                    score += 1

            # Job family match
            if job_family and ev.domain:
                family_domains = {
                    "backend_engineering": ["backend", "automation_engineering"],
                    "frontend_engineering": ["frontend", "full_stack"],
                    "full_stack_engineering": ["full_stack"],
                    "ai_engineering": ["ai_ml", "automation_engineering"],
                    "ml_engineering": ["ai_ml"],
                    "data_engineering": ["data_engineering"],
                    "devops_sre": ["devops", "infrastructure"],
                    "cloud_engineering": ["cloud", "infrastructure"],
                    "mobile_development": ["mobile_development"],
                }
                if job_family in family_domains and ev.domain in family_domains[job_family]:
                    score += 2

            # Subcategory specific boost
            sub_filter = SUBCATEGORY_FILTERS.get(subcategory, {})
            if "domain" in sub_filter and ev.domain in sub_filter["domain"]:
                score += 2
            if "tech" in sub_filter:
                for tech in ev.technologies:
                    if tech.lower() in [t.lower() for t in sub_filter["tech"]]:
                        score += 1

            # Keep if any relevance
            if score > 0:
                ev._job_relevance_score = score
                filtered.append(ev)
            elif not self.config.require_job_context:
                ev._job_relevance_score = 0
                filtered.append(ev)

        return filtered

    def _score_by_keywords(self, candidates: list[EvidenceRecord], question_text: str) -> list[EvidenceRecord]:
        """Score candidates by keyword overlap with question."""
        question_words = set(self._tokenize(question_text))

        for ev in candidates:
            keyword_score = 0

            # Check claims
            for claim in ev.claims:
                claim_words = set(self._tokenize(claim.claim_text))
                overlap = len(question_words & claim_words)
                keyword_score += overlap

            # Check technologies
            for tech in ev.technologies:
                if tech.lower() in question_text.lower():
                    keyword_score += 2

            # Check entity name
            entity_words = set(self._tokenize(ev.entity_name))
            keyword_score += len(question_words & entity_words)

            ev._keyword_score = keyword_score

        return candidates

    def _score_by_skills(
        self,
        candidates: list[EvidenceRecord],
        question_text: str,
        job_context: JobContext = None,
    ) -> list[EvidenceRecord]:
        """Score by skill/technology relevance."""
        # Extract skills from question
        question_lower = question_text.lower()
        skill_keywords = [
            "python", "javascript", "typescript", "react", "django", "fastapi",
            "postgresql", "mongodb", "redis", "docker", "kubernetes", "aws",
            "rag", "langchain", "ollama", "llm", "agent", "vector", "embedding",
            "api", "rest", "graphql", "microservice", "database", "sql", "nosql",
        ]

        question_skills = [s for s in skill_keywords if s in question_lower]

        for ev in candidates:
            skill_score = 0
            for tech in ev.technologies:
                if tech.lower() in question_skills:
                    skill_score += 2

            ev._skill_score = skill_score

        return candidates

    def _rank_candidates(
        self,
        candidates: list[EvidenceRecord],
        subcategory: str,
        job_context: JobContext = None,
    ) -> list[EvidenceRecord]:
        """Final ranking combining all signals."""

        for ev in candidates:
            score = 0.0

            # Base scores
            score += getattr(ev, '_job_relevance_score', 0) * 3.0
            score += getattr(ev, '_keyword_score', 0) * 2.0
            score += getattr(ev, '_skill_score', 0) * 2.5

            # Verification boost
            if ev.verification_level == VerificationLevel.VERIFIED:
                score *= self.config.boost_verified
            elif ev.verification_level == VerificationLevel.CV_SUPPORTED:
                score *= 1.2

            # Direct contribution boost
            for claim in ev.claims:
                if claim.contribution_type in (ContributionType.SOLE_OWNER, ContributionType.PRIMARY_CONTRIBUTOR):
                    score *= self.config.boost_direct_contribution
                    break

            # Recency boost (current or recent)
            if ev.is_current or (ev.end_date and (date.today() - ev.end_date).days < 365):
                score *= self.config.boost_recent

            # Approval status
            if ev.approval_status == "approved":
                score *= 1.1

            ev._final_score = score

        # Sort by score descending
        return sorted(candidates, key=lambda e: getattr(e, '_final_score', 0), reverse=True)

    def _build_retrieved_evidence(self, ranked: list[EvidenceRecord]) -> list[RetrievedEvidence]:
        """Convert ranked evidence to RetrievedEvidence objects."""
        retrieved = []

        for ev in ranked:
            score = getattr(ev, '_final_score', 0)

            if score >= 5.0:
                relevance = "HIGH"
            elif score >= 2.0:
                relevance = "MEDIUM"
            else:
                relevance = "LOW"

            # Extract supporting facts
            facts = []
            for claim in ev.claims:
                if claim.verification_level in (VerificationLevel.VERIFIED, VerificationLevel.CV_SUPPORTED):
                    facts.append(claim.claim_text)

            # Add technology claims
            if ev.technologies:
                facts.append(f"Technologies: {', '.join(ev.technologies)}")

            # Add metrics
            for metric in ev.metrics:
                facts.append(f"{metric.metric_name}: {metric.value} {metric.unit} ({metric.context})")

            date_range = ""
            if ev.start_date and ev.end_date:
                date_range = f"{ev.start_date.strftime('%b %Y')} – {ev.end_date.strftime('%b %Y')}"
            elif ev.start_date:
                date_range = f"{ev.start_date.strftime('%b %Y')} – Present"

            match_reasons = []
            if getattr(ev, '_job_relevance_score', 0) > 0:
                match_reasons.append("job_context_match")
            if getattr(ev, '_keyword_score', 0) > 0:
                match_reasons.append("keyword_match")
            if getattr(ev, '_skill_score', 0) > 0:
                match_reasons.append("skill_match")

            retrieved.append(RetrievedEvidence(
                evidence_id=ev.evidence_id,
                entity_type=ev.entity_type,
                entity_name=ev.entity_name,
                relevance=relevance,
                supporting_facts=facts[:5],  # Top 5 facts
                technologies=ev.technologies,
                date_range=date_range,
                verification_level=ev.verification_level,
                source=ev.source,
                approval_status=ev.approval_status,
                relevance_score=score,
                match_reason=", ".join(match_reasons) if match_reasons else "default",
            ))

        return retrieved

    def _identify_missing_evidence(
        self,
        entity_types: list[EntityType],
        retrieved: list[RetrievedEvidence],
        category: str,
        subcategory: str,
    ) -> list[MissingEvidence]:
        """Identify evidence gaps."""
        missing = []

        # Check if we have high-relevance evidence for each target type
        for et in entity_types:
            has_high = any(r.entity_type == et and r.relevance == "HIGH" for r in retrieved)
            has_any = any(r.entity_type == et for r in retrieved)

            if not has_any:
                missing.append(MissingEvidence(
                    evidence_type=et,
                    description=f"No {et.value} evidence found for {category}/{subcategory}",
                    reason="NOT_IN_PROFILE",
                    suggested_action="ASK_CANDIDATE",
                    impacts_questions=[category, subcategory],
                ))
            elif not has_high:
                missing.append(MissingEvidence(
                    evidence_type=et,
                    description=f"Only low/medium relevance {et.value} evidence for {category}/{subcategory}",
                    reason="WEAK_MATCH",
                    suggested_action="USE_DEFAULT",
                    impacts_questions=[category, subcategory],
                ))

        return missing


# ============================================================
# Convenience Function
# ============================================================

def create_evidence_repository(profile: CandidateProfile) -> EvidenceRepository:
    """Build EvidenceRepository from CandidateProfile."""
    repo = EvidenceRepository(candidate_id=profile.profile_id)

    # Employment records
    for emp in profile.employment:
        evidence = EvidenceRecord(
            evidence_id=f"ev_{emp.experience_id}",
            entity_type=EntityType.EMPLOYMENT,
            entity_name=f"{emp.company} — {emp.role}",
            domain=emp.experience_type.value,
            experience_type=emp.experience_type.value,
            start_date=emp.start_date,
            end_date=emp.end_date,
            is_current=emp.is_current,
            claims=[
                EvidenceClaim(
                    claim_id=f"claim_{emp.experience_id}_resp_{i}",
                    claim_text=resp,
                    claim_type="responsibility",
                    verification_level=VerificationLevel.CV_SUPPORTED if emp.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
                    verification_source=emp.source_reference,
                )
                for i, resp in enumerate(emp.responsibilities)
            ] + [
                EvidenceClaim(
                    claim_id=f"claim_{emp.experience_id}_ach_{i}",
                    claim_text=ach,
                    claim_type="achievement",
                    verification_level=VerificationLevel.CV_SUPPORTED if emp.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
                    verification_source=emp.source_reference,
                )
                for i, ach in enumerate(emp.achievements)
            ],
            technologies=emp.technologies,
            metrics=[
                EvidenceMetrics(
                    metric_name=k,
                    value=v,
                    unit="",
                    context=f"{emp.company} — {emp.role}",
                    verification_level=VerificationLevel.CV_SUPPORTED,
                    source=emp.source_reference,
                )
                for k, v in emp.verified_metrics.items()
            ],
            my_contribution="\n".join(emp.responsibilities),
            verification_level=VerificationLevel.CV_SUPPORTED if emp.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
            source=emp.source.value if hasattr(emp.source, 'value') else str(emp.source),
            approval_status="approved",
            employment_id=emp.experience_id,
        )
        repo.add_evidence(evidence)

    # Project records
    for proj in profile.projects:
        evidence = EvidenceRecord(
            evidence_id=f"ev_{proj.project_id}",
            entity_type=EntityType.PROJECT,
            entity_name=proj.name,
            domain=proj.domain,
            experience_type=proj.project_type.value,
            start_date=proj.start_date,
            end_date=proj.end_date,
            is_current=proj.is_ongoing,
            claims=[
                EvidenceClaim(
                    claim_id=f"claim_{proj.project_id}_contrib",
                    claim_text=proj.my_contribution,
                    claim_type="contribution",
                    contribution_type=ContributionType.SOLE_OWNER if proj.team_size == 1 else ContributionType.PRIMARY_CONTRIBUTOR,
                    is_individual=proj.team_size == 1,
                    verification_level=VerificationLevel.CV_SUPPORTED if proj.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
                    verification_source=proj.source.value if hasattr(proj.source, 'value') else str(proj.source),
                )
            ] + [
                EvidenceClaim(
                    claim_id=f"claim_{proj.project_id}_outcome_{i}",
                    claim_text=outcome,
                    claim_type="outcome",
                    verification_level=VerificationLevel.CV_SUPPORTED if proj.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
                )
                for i, outcome in enumerate(proj.outcomes)
            ],
            technologies=proj.technologies,
            problem_statement=proj.problem_statement,
            my_contribution=proj.my_contribution,
            team_size=proj.team_size,
            my_role=proj.my_role,
            contribution_type=ContributionType.SOLE_OWNER if proj.team_size == 1 else ContributionType.PRIMARY_CONTRIBUTOR,
            outcomes=proj.outcomes,
            metrics=[
                EvidenceMetrics(
                    metric_name=k,
                    value=v,
                    unit="",
                    context=proj.name,
                    verification_level=VerificationLevel.CV_SUPPORTED,
                    source=proj.source.value if hasattr(proj.source, 'value') else str(proj.source),
                )
                for k, v in proj.verified_metrics.items()
            ],
            verification_level=VerificationLevel.CV_SUPPORTED if proj.verification_status == VerificationStatus.CV_SUPPORTED else VerificationLevel.SELF_REPORTED,
            source=proj.source.value if hasattr(proj.source, 'value') else str(proj.source),
            approval_status=proj.approval_status,
            project_id=proj.project_id,
            employment_id=proj.employment_id,
        )
        repo.add_evidence(evidence)

    # Skill records
    for skill in profile.skills:
        evidence = EvidenceRecord(
            evidence_id=f"ev_{skill.skill_id}",
            entity_type=EntityType.SKILL,
            entity_name=skill.name,
            domain=skill.category,
            claims=[
                EvidenceClaim(
                    claim_id=f"claim_{skill.skill_id}_exp",
                    claim_text=f"{skill.years_experience} years experience with {skill.name}",
                    claim_type="skill_experience",
                    verification_level=VerificationLevel.SELF_REPORTED,
                )
            ],
            technologies=[skill.name],
            verification_level=VerificationLevel.SELF_REPORTED,
            source=skill.source.value if hasattr(skill.source, 'value') else str(skill.source),
            approval_status="pending",
        )
        repo.add_evidence(evidence)

    # Achievement records
    for ach in profile.achievements:
        evidence = EvidenceRecord(
            evidence_id=f"ev_{ach.achievement_id}",
            entity_type=EntityType.ACHIEVEMENT,
            entity_name=ach.title,
            domain=ach.category,
            claims=[
                EvidenceClaim(
                    claim_id=f"claim_{ach.achievement_id}_desc",
                    claim_text=ach.description,
                    claim_type="achievement",
                    verification_level=VerificationLevel.SELF_REPORTED,
                )
            ],
            verification_level=VerificationLevel.SELF_REPORTED,
            source=ach.source.value if hasattr(ach.source, 'value') else str(ach.source),
            approval_status="pending",
        )
        repo.add_evidence(evidence)

    # Education as evidence
    for edu in profile.education:
        evidence = EvidenceRecord(
            evidence_id=f"ev_{edu.education_id}",
            entity_type=EntityType.EDUCATION,
            entity_name=f"{edu.degree} at {edu.institution}",
            domain="education",
            start_date=edu.start_date,
            end_date=edu.completion_date or edu.expected_graduation_date,
            is_current=edu.currently_enrolled,
            claims=[
                EvidenceClaim(
                    claim_id=f"claim_{edu.education_id}_degree",
                    claim_text=f"{edu.degree} in {edu.field_of_study}",
                    claim_type="education",
                    verification_level=VerificationLevel.CV_SUPPORTED,
                    verification_source=edu.source_reference,
                )
            ],
            verification_level=VerificationLevel.CV_SUPPORTED,
            source=edu.source.value if hasattr(edu.source, 'value') else str(edu.source),
            approval_status="approved",
        )
        repo.add_evidence(evidence)

    return repo
