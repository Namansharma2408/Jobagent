"""Candidate Intelligence — Answer Validation.

Validates generated answers against evidence, job context, and form constraints.
"""

from __future__ import annotations

from datetime import datetime

from apps.candidate_intelligence.answering.schemas import (
    GeneratedAnswer,
    AnswerValidationResult,
    ValidationStatus,
    AnswerType,
    AnswerStrategy,
)
from apps.candidate_intelligence.evidence.schemas import EvidencePacket, EvidenceRepository
from apps.candidate_intelligence.profile.schemas import CandidateProfile
from apps.application_intelligence.context.schemas import JobContext


class AnswerValidator:
    """Validates generated answers for factual accuracy and compliance."""

    def __init__(
        self,
        profile: CandidateProfile,
        evidence_repo: EvidenceRepository,
        job_context: JobContext = None,
    ):
        self.profile = profile
        self.evidence_repo = evidence_repo
        self.job_context = job_context

    def validate(self, answer: GeneratedAnswer, evidence_packet: EvidencePacket) -> AnswerValidationResult:
        """Run all validation checks."""

        result = AnswerValidationResult(
            answer_id=f"ans_{answer.question_id}",
            question_id=answer.question_id,
        )

        # 1. Evidence support validation
        self._validate_evidence_support(answer, evidence_packet, result)

        # 2. Job relevance
        self._validate_job_relevance(answer, evidence_packet, result)

        # 3. Length constraints
        self._validate_length(answer, result)

        # 4. Option validity
        self._validate_options(answer, result)

        # 5. Format validation
        self._validate_format(answer, result)

        # 6. Factual consistency (dates, companies, etc.)
        self._validate_factual_consistency(answer, result)

        # Determine overall status
        result.overall_status = self._determine_status(result)
        result.validated_at = datetime.utcnow()

        return result

    def _validate_evidence_support(
        self,
        answer: GeneratedAnswer,
        evidence_packet: EvidencePacket,
        result: AnswerValidationResult,
    ) -> None:
        """Check if answer claims are supported by evidence."""

        # For direct retrieval, calculated, template, and approved answers, trust the evidence
        if answer.answer_strategy in (AnswerStrategy.DIRECT_RETRIEVAL, AnswerStrategy.CALCULATED, AnswerStrategy.TEMPLATE_GENERATION, AnswerStrategy.APPROVED_REUSE):
            result.evidence_supported = True
            return

        if not answer.evidence_ids:
            result.evidence_supported = False
            result.issues.append("No evidence IDs referenced in answer")
            return

        # Get all supporting facts from evidence
        all_facts = []
        for eid in answer.evidence_ids:
            ev = self.evidence_repo.get_evidence(eid)
            if ev:
                for claim in ev.claims:
                    if claim.verification_level.value in ("verified", "cv_supported"):
                        all_facts.append(claim.claim_text.lower())

        # Check each supported claim
        answer_lower = answer.answer_text.lower()
        unsupported = []

        for claim in answer.supported_claims:
            claim_lower = claim.lower()
            # Simple check: is claim substantively present in evidence?
            supported = any(self._claims_match(claim_lower, fact) for fact in all_facts)
            if not supported:
                unsupported.append(claim)

        result.unsupported_claims = unsupported
        result.evidence_supported = len(unsupported) == 0

        if unsupported:
            result.issues.append(f"Unsupported claims: {unsupported}")

    def _claims_match(self, claim: str, fact: str) -> bool:
        """Simple semantic matching between claim and evidence fact."""
        # Extract key terms
        claim_terms = set(claim.split())
        fact_terms = set(fact.split())

        # Remove common words
        stopwords = {"i", "have", "with", "in", "the", "and", "or", "of", "for", "to", "a", "an", "my", "years", "experience"}
        claim_terms = claim_terms - stopwords
        fact_terms = fact_terms - stopwords

        if not claim_terms:
            return True

        # Check overlap
        overlap = claim_terms & fact_terms
        return len(overlap) / len(claim_terms) > 0.5

    def _validate_job_relevance(
        self,
        answer: GeneratedAnswer,
        evidence_packet: EvidencePacket,
        result: AnswerValidationResult,
    ) -> None:
        """Check if answer is relevant to job requirements."""

        if not self.job_context:
            result.job_relevant = True  # Can't validate without job context
            return

        # Check if answer mentions job-relevant technologies
        job_skills = [s.name.lower() for s in self.job_context.technical.required_skills()]
        job_skills += [s.name.lower() for s in self.job_context.technical.preferred_skills()]

        answer_lower = answer.answer_text.lower()
        mentioned_skills = [s for s in job_skills if s in answer_lower]

        if mentioned_skills:
            result.job_relevant = True
        elif evidence_packet.job_relevant_evidence_count > 0:
            # Evidence was job-relevant, so answer likely is too
            result.job_relevant = True
        else:
            result.job_relevant = False
            result.warnings.append("Answer may not address job-specific requirements")

    def _validate_length(self, answer: GeneratedAnswer, result: AnswerValidationResult) -> None:
        """Validate length constraints."""
        if not answer.within_limits:
            result.length_valid = False
            result.issues.append(f"Answer exceeds length limit: {answer.char_count} chars")

    def _validate_options(self, answer: GeneratedAnswer, result: AnswerValidationResult) -> None:
        """Validate selected options (already done in orchestrator, double-check)."""
        if not answer.selected_options:
            if answer.answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX):
                result.option_valid = False
                result.issues.append("No valid option selected for choice question")

    def _validate_format(self, answer: GeneratedAnswer, result: AnswerValidationResult) -> None:
        """Validate answer format matches expected type."""

        if answer.answer_type == AnswerType.EMAIL:
            if "@" not in answer.answer_text:
                result.format_valid = False
                result.issues.append("Invalid email format")

        elif answer.answer_type == AnswerType.PHONE:
            # Basic phone validation
            digits = ''.join(c for c in answer.answer_text if c.isdigit())
            if len(digits) < 10:
                result.format_valid = False
                result.issues.append("Invalid phone number format")

        elif answer.answer_type == AnswerType.NUMBER:
            try:
                float(answer.answer_text)
            except ValueError:
                result.format_valid = False
                result.issues.append("Expected numeric answer")

        elif answer.answer_type == AnswerType.DATE:
            # Could add date parsing validation
            pass

        elif answer.answer_type == AnswerType.URL:
            if not (answer.answer_text.startswith("http://") or answer.answer_text.startswith("https://")):
                result.format_valid = False
                result.issues.append("Invalid URL format")

    def _validate_factual_consistency(
        self,
        answer: GeneratedAnswer,
        result: AnswerValidationResult,
    ) -> None:
        """Check for factual inconsistencies with profile."""

        answer_lower = answer.answer_text.lower()

        # Check company names
        for emp in self.profile.employment:
            if emp.company.lower() in answer_lower:
                # Verify dates if mentioned
                pass

        # Check for impossible claims
        if "10 years" in answer_lower and self.profile.get_total_professional_experience_months() < 120:
            result.warnings.append("Claims more experience than profile supports")

        # Check current role consistency
        current = self.profile.get_current_employment()
        if current and current.company.lower() not in answer_lower and "current" in answer_lower:
            result.warnings.append("Current employer not mentioned in answer about current role")

    def _determine_status(self, result: AnswerValidationResult) -> ValidationStatus:
        """Determine overall validation status."""

        if not result.evidence_supported:
            return ValidationStatus.INSUFFICIENT_EVIDENCE

        if not result.format_valid or not result.option_valid:
            return ValidationStatus.BLOCKED

        if not result.length_valid:
            return ValidationStatus.NEEDS_HUMAN_REVIEW

        if not result.job_relevant:
            return ValidationStatus.READY_WITH_REVIEW

        if result.unsupported_claims:
            return ValidationStatus.NEEDS_HUMAN_REVIEW

        if result.warnings:
            return ValidationStatus.READY_WITH_REVIEW

        return ValidationStatus.READY


# ============================================================
# Consistency Validator (Cross-Answer)
# ============================================================

class ConsistencyValidator:
    """Validates consistency across multiple answers in an application."""

    def __init__(self, profile: CandidateProfile):
        self.profile = profile
        self.answers: dict[str, GeneratedAnswer] = {}

    def add_answer(self, answer: GeneratedAnswer) -> None:
        self.answers[answer.question_id] = answer

    def validate_consistency(self) -> list[dict]:
        """Check for contradictions between answers."""
        issues = []

        # Check location consistency
        locations = []
        for ans in self.answers.values():
            if "city" in ans.canonical_question_id.lower() or "location" in ans.canonical_question_id.lower():
                locations.append((ans.question_id, ans.answer_text))

        if len(set(loc for _, loc in locations)) > 1:
            issues.append({
                "type": "location_inconsistency",
                "questions": [q for q, _ in locations],
                "values": [v for _, v in locations],
            })

        # Check experience consistency
        exp_answers = [(q, a) for q, a in self.answers.items() if "experience" in q.lower() or "year" in a.answer_text.lower()]
        # Could compare numerical claims

        # Check sponsorship consistency
        sponsorship_answers = [(q, a) for q, a in self.answers.items() if "sponsor" in q.lower() or "visa" in q.lower()]
        sponsorship_values = [a.answer_text.lower() for _, a in sponsorship_answers]
        if "yes" in sponsorship_values and "no" in sponsorship_values:
            issues.append({
                "type": "sponsorship_inconsistency",
                "questions": [q for q, _ in sponsorship_answers],
                "values": sponsorship_values,
            })

        # Check work authorization consistency
        auth_answers = [(q, a) for q, a in self.answers.items() if "authoriz" in q.lower() or "work permit" in q.lower()]
        auth_values = [a.answer_text.lower() for _, a in auth_answers]
        if "yes" in auth_values and "no" in auth_values:
            issues.append({
                "type": "work_auth_inconsistency",
                "questions": [q for q, _ in auth_answers],
                "values": auth_values,
            })

        return issues


# ============================================================
# Claim Validator (LLM-assisted)
# ============================================================

class ClaimValidator:
    """Uses LLM to validate claims against evidence (secondary check)."""

    def __init__(self, ollama_model: str = "qwen3.5:9b", base_url: str = "http://127.0.0.1:11434"):
        self.ollama_model = ollama_model
        self.base_url = base_url

    def validate_claims(self, answer: GeneratedAnswer, evidence_packet: EvidencePacket) -> dict:
        """
        Use LLM to verify answer claims are grounded in evidence.
        This is a SECONDARY check — deterministic validation is primary.
        """
        # Build prompt
        evidence_text = "\n".join([
            f"- {e.entity_name}: {', '.join(e.supporting_facts)}"
            for e in evidence_packet.get_verified_evidence()
        ])

        prompt = f"""Verify if the following answer is fully supported by the provided evidence.

EVIDENCE:
{evidence_text}

ANSWER:
{answer.answer_text}

CLAIM TO VERIFY:
{answer.supported_claims}

Return JSON: {{"supported": true/false, "unsupported_claims": ["claim1", ...], "reason": "..."}}"""

        # In production, call Ollama here
        # For now, return deterministic result
        return {
            "supported": len(answer.unsupported_claims) == 0,
            "unsupported_claims": answer.unsupported_claims,
            "reason": "Deterministic validation primary; LLM validation not yet implemented",
        }
