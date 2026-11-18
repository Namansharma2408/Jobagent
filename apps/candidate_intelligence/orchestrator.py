"""Candidate Intelligence — Main Orchestrator.

Coordinates the complete candidate intelligence pipeline:
profile loading → evidence building → retrieval → answer generation → validation
"""

from __future__ import annotations


from apps.candidate_intelligence.profile.loader import load_candidate_profile
from apps.candidate_intelligence.profile.schemas import CandidateProfile
from apps.candidate_intelligence.retrieval.retriever import EvidenceRetriever, RetrievalConfig, create_evidence_repository
from apps.candidate_intelligence.answering.orchestrator import AnswerOrchestrator
from apps.candidate_intelligence.answering.schemas import (
    GeneratedAnswer,
    AnswerType,
    ValidationStatus,
)
from apps.candidate_intelligence.validation.validator import AnswerValidator
from apps.candidate_intelligence.memory.approved_answers import ApprovedAnswerMemory
from apps.application_intelligence.context.schemas import JobContext
# Lazy import to avoid circular dependency
# from apps.application_intelligence.resume.tailor import ResumeTailor
from apps.application_intelligence.resume.schemas import TailoredResume


class CandidateIntelligenceOrchestrator:
    """Main orchestrator for candidate intelligence operations."""

    def __init__(
        self,
        profile: CandidateProfile = None,
        ollama_model: str = "qwen3.5:9b",
        approved_answers_path: str = "/home/naman/CodeFiles/Jobagent/data/approved_answers.jsonl",
        enable_llm: bool = False,
    ):
        # Load profile
        self.profile = profile or load_candidate_profile()

        # Build evidence repository
        self.evidence_repo = create_evidence_repository(self.profile)

        # Initialize components
        self.retriever = EvidenceRetriever(
            self.evidence_repo,
            RetrievalConfig(),
        )

        self.approved_memory = ApprovedAnswerMemory(approved_answers_path)

        self.answer_orchestrator = AnswerOrchestrator(
            profile=self.profile,
            evidence_repo=self.evidence_repo,
            approved_answers=self.approved_memory.answers,
            ollama_model=ollama_model,
            enable_llm=enable_llm,
        )

        self.validator = AnswerValidator(
            profile=self.profile,
            evidence_repo=self.evidence_repo,
        )

        # Lazy import to avoid circular dependency
        from apps.application_intelligence.resume.tailor import ResumeTailor
        self.resume_tailor = ResumeTailor(
            profile=self.profile,
            evidence_repo=self.evidence_repo,
        )

    # ============================================================
    # Answer Generation Pipeline
    # ============================================================

    def generate_answer(
        self,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        question_category: str,
        question_subcategory: str,
        answer_type: AnswerType,
        required: bool,
        options: list[str],
        max_length: int | None,
        job_context: JobContext = None,
    ) -> GeneratedAnswer:
        """Complete answer generation pipeline."""

        # 1. Retrieve evidence
        evidence_packet = self.retriever.retrieve(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            question_category=question_category,
            question_subcategory=question_subcategory,
            question_text=question_text,
            job_context=job_context,
        )

        # 2. Generate answer
        answer = self.answer_orchestrator.generate_answer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            question_text=question_text,
            question_category=question_category,
            question_subcategory=question_subcategory,
            answer_type=answer_type,
            required=required,
            options=options,
            max_length=max_length,
            evidence_packet=evidence_packet,
            job_context=job_context,
        )

        # 3. Validate answer
        validation = self.validator.validate(answer, evidence_packet)
        answer.validation_status = validation.overall_status
        answer.validation_errors = validation.issues
        answer.validated_at = validation.validated_at

        # 4. Update answer with validation result
        if validation.overall_status == ValidationStatus.READY:
            answer.confidence = min(answer.confidence, 0.95)
        elif validation.overall_status == ValidationStatus.READY_WITH_REVIEW:
            answer.confidence = min(answer.confidence, 0.8)

        return answer

    def generate_answers_batch(
        self,
        questions: list[dict],
        job_context: JobContext = None,
    ) -> list[GeneratedAnswer]:
        """Generate answers for multiple questions."""

        answers = []

        for q in questions:
            answer = self.generate_answer(
                question_id=q.get("question_id", f"q_{len(answers)}"),
                canonical_question_id=q.get("canonical_question_id", q.get("question_id", "")),
                question_text=q.get("question_text", ""),
                question_category=q.get("category", "UNKNOWN"),
                question_subcategory=q.get("subcategory", "UNKNOWN"),
                answer_type=AnswerType(q.get("answer_type", "text")),
                required=q.get("required", True),
                options=q.get("options", []),
                max_length=q.get("max_length"),
                job_context=job_context,
            )
            answers.append(answer)

        return answers

    # ============================================================
    # Resume Tailoring
    # ============================================================

    def create_tailored_resume(self, job_context: JobContext) -> TailoredResume:
        """Create job-specific tailored resume."""
        return self.resume_tailor.tailor_for_job(job_context)

    # ============================================================
    # Approved Answer Management
    # ============================================================

    def approve_answer(
        self,
        canonical_question_id: str,
        category: str,
        subcategory: str,
        answer_text: str,
        evidence_ids: list[str],
        job_families: list[str],
        seniorities: list[str],
        answer_type: AnswerType,
        word_limit: int | None = None,
        char_limit: int | None = None,
        approved_by: str = "human_review",
    ) -> None:
        """Add answer to approved memory."""
        self.approved_memory.add_answer(
            canonical_id=canonical_question_id,
            category=category,
            subcategory=subcategory,
            approved_answer=answer_text,
            evidence_ids=evidence_ids,
            applicable_job_families=job_families,
            applicable_seniorities=seniorities,
            answer_type=answer_type,
            word_limit=word_limit,
            char_limit=char_limit,
            approved_by=approved_by,
        )

        # Update orchestrator's approved answers
        self.answer_orchestrator.approved_answers = self.approved_memory.answers

    def get_approved_answer(self, canonical_question_id: str, job_context: JobContext = None) -> dict | None:
        """Get approved answer for reuse."""
        job_family = job_context.classification.job_family.value if job_context and job_context.classification else ""
        seniority = job_context.classification.seniority.value if job_context and job_context.classification else ""

        approved = self.approved_memory.find_applicable(
            canonical_question_id,
            job_family=job_family,
            seniority=seniority,
        )

        if approved:
            return {
                "answer": approved.approved_answer,
                "evidence_ids": approved.evidence_ids,
                "version": approved.version,
                "approved_at": approved.approved_at.isoformat() if approved.approved_at else "",
            }
        return None

    # ============================================================
    # Profile & Evidence Access
    # ============================================================

    def get_profile_summary(self) -> dict:
        """Get summary of candidate profile."""
        return {
            "name": self.profile.identity.full_name,
            "email": self.profile.contact.email,
            "phone": self.profile.contact.phone,
            "location": f"{self.profile.location.current_city}, {self.profile.location.current_state}, {self.profile.location.current_country}",
            "current_role": self.profile.get_current_employment().role if self.profile.get_current_employment() else "",
            "current_company": self.profile.get_current_employment().company if self.profile.get_current_employment() else "",
            "total_experience_years": self.profile.get_total_professional_experience_months() / 12,
            "education": f"{self.profile.education[0].degree} at {self.profile.education[0].institution}" if self.profile.education else "",
            "top_skills": [s.name for s in self.profile.skills[:10]],
            "work_authorized_countries": [wa.country for wa in self.profile.work_authorization if wa.authorization_status.value == "authorized"],
            "notice_period_days": self.profile.preferences.notice_period_days,
            "remote_preference": self.profile.preferences.remote_preference.value,
            "willing_to_relocate": self.profile.preferences.willing_to_relocate,
        }

    def get_evidence_summary(self) -> dict:
        """Get summary of evidence repository."""
        return {
            "total_evidence": len(self.evidence_repo.evidence),
            "by_type": {
                et: len(eids) for et, eids in self.evidence_repo.by_entity_type.items()
            },
            "verified_count": len(self.evidence_repo.get_verified()),
            "approved_answers": len(self.approved_memory.answers),
        }

    def search_evidence(self, query: str) -> list[dict]:
        """Search evidence repository."""
        results = []
        query_lower = query.lower()

        for eid, ev in self.evidence_repo.evidence.items():
            if (query_lower in ev.entity_name.lower() or
                query_lower in ev.domain.lower() or
                any(query_lower in t.lower() for t in ev.technologies) or
                any(query_lower in c.claim_text.lower() for c in ev.claims)):
                results.append({
                    "evidence_id": eid,
                    "entity_type": ev.entity_type.value,
                    "entity_name": ev.entity_name,
                    "domain": ev.domain,
                    "technologies": ev.technologies,
                    "verification": ev.verification_level.value,
                    "approval": ev.approval_status,
                })

        return results[:20]


# ============================================================
# Convenience Functions
# ============================================================

def create_orchestrator(
    ollama_model: str = "qwen3.5:9b",
    approved_answers_path: str = "/home/naman/CodeFiles/Jobagent/data/approved_answers.jsonl",
) -> CandidateIntelligenceOrchestrator:
    """Create a fully initialized orchestrator."""
    return CandidateIntelligenceOrchestrator(
        ollama_model=ollama_model,
        approved_answers_path=approved_answers_path,
    )


def quick_answer(
    question: str,
    category: str = "TECHNICAL_EXPERIENCE",
    subcategory: str = "PROGRAMMING_LANGUAGE",
    job_context: JobContext = None,
) -> GeneratedAnswer:
    """Quick answer generation for testing."""
    orchestrator = create_orchestrator()
    return orchestrator.generate_answer(
        question_id="quick_test",
        canonical_question_id="quick_test",
        question_text=question,
        question_category=category,
        question_subcategory=subcategory,
        answer_type=AnswerType.TEXT,
        required=True,
        options=[],
        max_length=500,
        job_context=job_context,
    )
