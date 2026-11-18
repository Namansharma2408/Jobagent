"""Candidate Intelligence — Answer Orchestrator.

Routes questions to appropriate answer strategies based on category, evidence, and risk.
"""

from __future__ import annotations


from apps.candidate_intelligence.answering.schemas import (
    GeneratedAnswer,
    AnswerStrategy,
    AnswerType,
    ValidationStatus,
    ApprovedAnswer,
)
from apps.candidate_intelligence.evidence.schemas import EvidencePacket, EvidenceRepository
from apps.candidate_intelligence.profile.schemas import CandidateProfile
from apps.application_intelligence.context.schemas import JobContext


class AnswerOrchestrator:
    """Main orchestrator for answer generation."""

    def __init__(
        self,
        profile: CandidateProfile,
        evidence_repo: EvidenceRepository,
        approved_answers: dict[str, ApprovedAnswer] = None,
        ollama_model: str = "qwen3.5:9b",
    ):
        self.profile = profile
        self.evidence_repo = evidence_repo
        self.approved_answers = approved_answers or {}
        self.ollama_model = ollama_model

        # Strategy handlers (lazy loaded)
        self._strategies = {}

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
        evidence_packet: EvidencePacket,
        job_context: JobContext = None,
    ) -> GeneratedAnswer:
        """Generate answer using appropriate strategy."""

        # Determine strategy
        strategy = self._select_strategy(
            question_category=question_category,
            question_subcategory=question_subcategory,
            answer_type=answer_type,
            required=required,
            evidence_packet=evidence_packet,
            options=options,
            job_context=job_context,
            canonical_question_id=canonical_question_id,
        )

        # Execute strategy
        answer = self._execute_strategy(
            strategy=strategy,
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

        # Apply length constraints
        answer = self._enforce_length_limits(answer, max_length)

        # Validate options for select/radio/checkbox
        if answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX):
            answer = self._validate_options(answer, options)

        return answer

    def _select_strategy(
        self,
        question_category: str,
        question_subcategory: str,
        answer_type: AnswerType,
        required: bool,
        evidence_packet: EvidencePacket,
        options: list[str],
        job_context: JobContext = None,
        canonical_question_id: str = "",
    ) -> AnswerStrategy:
        """Select the best answer strategy."""

        # HIGH RISK / LEGAL → Human review if evidence insufficient
        if question_category in ("WORK_AUTHORIZATION", "LEGAL_DECLARATION"):
            if not evidence_packet.get_high_relevance():
                return AnswerStrategy.HUMAN_REVIEW

        # PERSONAL_INFO, LOCATION (basic) → Direct retrieval
        if question_category in ("PERSONAL_INFO", "LOCATION") and question_subcategory in (
            "FIRST_NAME", "LAST_NAME", "FULL_NAME", "EMAIL", "PHONE", "LINKEDIN", "GITHUB",
            "CURRENT_CITY", "CURRENT_STATE", "CURRENT_COUNTRY", "NATIONALITY", "CITIZENSHIP"
        ):
            return AnswerStrategy.DIRECT_RETRIEVAL

        # EDUCATION (basic facts) → Direct retrieval
        if question_category == "EDUCATION" and question_subcategory in (
            "DEGREE", "UNIVERSITY", "GRADUATION_YEAR", "CGPA", "FIELD_OF_STUDY"
        ):
            return AnswerStrategy.DIRECT_RETRIEVAL

        # EXPERIENCE_YEARS → Calculated
        if question_category == "PROFESSIONAL_EXPERIENCE" and question_subcategory == "TOTAL_YEARS":
            return AnswerStrategy.CALCULATED

        # NOTICE_PERIOD → Calculated
        if question_category == "COMPENSATION" and question_subcategory == "NOTICE_PERIOD":
            return AnswerStrategy.CALCULATED

        # SKILL-SPECIFIC EXPERIENCE → Calculated
        if question_category == "TECHNICAL_EXPERIENCE" and question_subcategory == "PROGRAMMING_LANGUAGE":
            return AnswerStrategy.CALCULATED

        # APPROVED ANSWER REUSE → Check memory
        if canonical_question_id in self.approved_answers:
            approved = self.approved_answers[canonical_question_id]
            if approved.matches_context(
                job_context.classification.job_family.value if job_context and job_context.classification else "",
                job_context.classification.seniority.value if job_context and job_context.classification else "",
            ):
                return AnswerStrategy.APPROVED_REUSE

        # SELECT/RADIO with options → Template or LLM with option mapping
        if answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX) and options:
            # If we have direct preference, use template
            if question_category in ("PREFERENCES", "WORK_AUTHORIZATION", "COMPENSATION"):
                return AnswerStrategy.TEMPLATE_GENERATION

        # TECHNICAL_EXPERIENCE, PROJECT_EXPERIENCE → LLM with evidence
        if question_category in ("TECHNICAL_EXPERIENCE", "PROJECT_EXPERIENCE"):
            if evidence_packet.get_high_relevance():
                return AnswerStrategy.LLM_GENERATION
            else:
                return AnswerStrategy.HUMAN_REVIEW

        # PROFESSIONAL_EXPERIENCE (narrative) → LLM with evidence
        if question_category == "PROFESSIONAL_EXPERIENCE":
            if evidence_packet.get_high_relevance():
                return AnswerStrategy.LLM_GENERATION
            else:
                return AnswerStrategy.HUMAN_REVIEW

        # BEHAVIORAL, MOTIVATION → LLM with evidence
        if question_category in ("BEHAVIORAL", "MOTIVATION"):
            if evidence_packet.get_high_relevance() or question_category == "MOTIVATION":
                return AnswerStrategy.LLM_GENERATION
            else:
                return AnswerStrategy.HUMAN_REVIEW

        # Default: try LLM if evidence exists, else human review
        if evidence_packet.get_high_relevance():
            return AnswerStrategy.LLM_GENERATION
        elif evidence_packet.retrieved_evidence:
            return AnswerStrategy.TEMPLATE_GENERATION
        else:
            return AnswerStrategy.HUMAN_REVIEW

    def _execute_strategy(
        self,
        strategy: AnswerStrategy,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        question_category: str,
        question_subcategory: str,
        answer_type: AnswerType,
        required: bool,
        options: list[str],
        max_length: int | None,
        evidence_packet: EvidencePacket,
        job_context: JobContext = None,
    ) -> GeneratedAnswer:
        """Execute the selected strategy."""

        if strategy == AnswerStrategy.DIRECT_RETRIEVAL:
            return self._direct_retrieval(
                question_id, canonical_question_id, question_category, question_subcategory,
                answer_type, evidence_packet
            )

        elif strategy == AnswerStrategy.CALCULATED:
            return self._calculated(
                question_id, canonical_question_id, question_category, question_subcategory,
                answer_type, evidence_packet
            )

        elif strategy == AnswerStrategy.APPROVED_REUSE:
            return self._approved_reuse(
                question_id, canonical_question_id, question_text, answer_type,
                options, max_length, evidence_packet
            )

        elif strategy == AnswerStrategy.TEMPLATE_GENERATION:
            return self._template_generation(
                question_id, canonical_question_id, question_text, question_category,
                question_subcategory, answer_type, options, max_length, evidence_packet
            )

        elif strategy == AnswerStrategy.LLM_GENERATION:
            return self._llm_generation(
                question_id, canonical_question_id, question_text, question_category,
                question_subcategory, answer_type, options, max_length, evidence_packet, job_context
            )

        elif strategy == AnswerStrategy.HUMAN_REVIEW:
            return self._human_review(
                question_id, canonical_question_id, question_text, question_category,
                question_subcategory, answer_type, options, max_length, evidence_packet
            )

        else:
            return GeneratedAnswer(
                question_id=question_id,
                canonical_question_id=canonical_question_id,
                answer_strategy=strategy,
                validation_status=ValidationStatus.BLOCKED,
                validation_errors=[f"Unknown strategy: {strategy}"],
            )

    # ============================================================
    # Strategy Implementations
    # ============================================================

    def _direct_retrieval(
        self,
        question_id: str,
        canonical_question_id: str,
        category: str,
        subcategory: str,
        answer_type: AnswerType,
        evidence_packet: EvidencePacket,
    ) -> GeneratedAnswer:
        """Direct profile fact retrieval."""

        # Map subcategory to profile fields
        field_map = {
            "FIRST_NAME": ("identity", "first_name"),
            "LAST_NAME": ("identity", "last_name"),
            "FULL_NAME": ("identity", "full_name"),
            "EMAIL": ("contact", "email"),
            "PHONE": ("contact", "phone"),
            "PHONE_COUNTRY_CODE": ("contact", "phone_country_code"),
            "LINKEDIN": ("contact", "linkedin"),
            "GITHUB": ("contact", "github"),
            "PORTFOLIO": ("contact", "portfolio"),
            "CURRENT_CITY": ("location", "current_city"),
            "CURRENT_STATE": ("location", "current_state"),
            "CURRENT_COUNTRY": ("location", "current_country"),
            "NATIONALITY": ("identity", "nationality"),
            "CITIZENSHIP": ("identity", "citizenship"),
            "DEGREE": ("education", "degree"),
            "UNIVERSITY": ("education", "university"),
            "GRADUATION_YEAR": ("education", "graduation_year"),
            "CGPA": ("education", "cgpa"),
            "FIELD_OF_STUDY": ("education", "field_of_study"),
            "TOTAL_YEARS": ("calculated", "total_professional_years"),
        }

        # Find value
        value = ""
        evidence_ids = []

        if subcategory in field_map:
            section, field = field_map[subcategory]

            if section == "calculated" and field == "total_professional_years":
                from apps.candidate_intelligence.experience.calculator import format_experience_for_answer
                value = format_experience_for_answer(self.profile, style="short")
                evidence_ids = ["experience_calculation"]
            else:
                obj = getattr(self.profile, section, None)
                if obj:
                    value = getattr(obj, field, "") or ""
                    evidence_ids = [f"profile_{section}_{field}"]

        # Also check evidence packet
        if not value and evidence_packet.retrieved_evidence:
            for ev in evidence_packet.get_high_relevance():
                if ev.supporting_facts:
                    value = ev.supporting_facts[0]
                    evidence_ids = [ev.evidence_id]
                    break

        if not value:
            return GeneratedAnswer(
                question_id=question_id,
                canonical_question_id=canonical_question_id,
                answer_strategy=AnswerStrategy.DIRECT_RETRIEVAL,
                validation_status=ValidationStatus.INSUFFICIENT_EVIDENCE,
                validation_errors=[f"No value found for {category}/{subcategory}"],
                requires_human_review=True,
                review_reason=f"Missing profile data for {subcategory}",
            )

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text=str(value),
            answer_value=value,
            answer_type=answer_type,
            answer_strategy=AnswerStrategy.DIRECT_RETRIEVAL,
            evidence_ids=evidence_ids,
            supported_claims=[str(value)],
            confidence=0.95,
            validation_status=ValidationStatus.READY,
        )

    def _calculated(
        self,
        question_id: str,
        canonical_question_id: str,
        category: str,
        subcategory: str,
        answer_type: AnswerType,
        evidence_packet: EvidencePacket,
    ) -> GeneratedAnswer:
        """Deterministic calculation (experience years, skill years)."""

        from apps.candidate_intelligence.experience.calculator import (
            calculate_experience,
            calculate_skill_experience_years,
            format_experience_for_answer,
        )

        calc = calculate_experience(self.profile)

        if subcategory == "TOTAL_YEARS":
            if answer_type == AnswerType.NUMBER:
                value = calc.professional_equivalent_years
            else:
                value = format_experience_for_answer(self.profile, style="short")
            evidence_ids = ["experience_calculation"]

        elif subcategory == "PROGRAMMING_LANGUAGE":
            # Extract skill name from canonical_question_id or question
            skill_name = canonical_question_id.replace("_experience", "").replace("experience_", "")
            skill_result = calculate_skill_experience_years(self.profile, skill_name)
            if skill_result["found"]:
                if answer_type == AnswerType.NUMBER:
                    value = skill_result["professional_years"]
                else:
                    value = f"{skill_result['professional_years']} years professional experience with {skill_name}"
                    if skill_result["project_years"] > 0:
                        value += f", plus {skill_result['project_years']} years in projects"
                evidence_ids = skill_result["evidence_ids"]
            else:
                value = ""
                evidence_ids = []

        elif subcategory == "NOTICE_PERIOD":
            if answer_type == AnswerType.NUMBER:
                value = self.profile.preferences.notice_period_days
            else:
                value = f"{self.profile.preferences.notice_period_days} days"
            evidence_ids = ["profile_preferences_notice_period"]

        else:
            value = ""
            evidence_ids = []

        if not value and value != 0:
            return GeneratedAnswer(
                question_id=question_id,
                canonical_question_id=canonical_question_id,
                answer_strategy=AnswerStrategy.CALCULATED,
                validation_status=ValidationStatus.INSUFFICIENT_EVIDENCE,
                validation_errors=[f"Cannot calculate {subcategory}"],
                requires_human_review=True,
            )

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text=str(value),
            answer_value=value,
            answer_type=answer_type,
            answer_strategy=AnswerStrategy.CALCULATED,
            evidence_ids=evidence_ids,
            supported_claims=[str(value)],
            confidence=0.9,
            validation_status=ValidationStatus.READY,
        )

    def _approved_reuse(
        self,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        answer_type: AnswerType,
        options: list[str],
        max_length: int | None,
        evidence_packet: EvidencePacket,
    ) -> GeneratedAnswer:
        """Reuse previously approved answer."""

        approved = self.approved_answers.get(canonical_question_id)

        if not approved:
            return GeneratedAnswer(
                question_id=question_id,
                canonical_question_id=canonical_question_id,
                answer_strategy=AnswerStrategy.APPROVED_REUSE,
                validation_status=ValidationStatus.BLOCKED,
                validation_errors=["Approved answer not found"],
            )

        answer_text = approved.approved_answer

        # Map to options if select/radio
        selected_options = []
        if answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX) and options:
            # Exact match
            if answer_text in options:
                selected_options = [answer_text]
            else:
                # Fuzzy match
                for opt in options:
                    if opt.lower() in answer_text.lower() or answer_text.lower() in opt.lower():
                        selected_options.append(opt)
                        break

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text=answer_text,
            answer_value=answer_text,
            selected_options=selected_options,
            answer_type=answer_type,
            answer_strategy=AnswerStrategy.APPROVED_REUSE,
            evidence_ids=approved.evidence_ids,
            supported_claims=[answer_text],
            confidence=0.95,
            validation_status=ValidationStatus.READY,
        )

    def _template_generation(
        self,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        category: str,
        subcategory: str,
        answer_type: AnswerType,
        options: list[str],
        max_length: int | None,
        evidence_packet: EvidencePacket,
    ) -> GeneratedAnswer:
        """Template-based generation for predictable questions."""

        templates = {
            "REMOTE_WORK": "Yes, I prefer remote work and am fully equipped for distributed collaboration.",
            "ONSITE_WORK": "I am open to onsite work with relocation support.",
            "HYBRID_WORK": "I am flexible and can work in a hybrid arrangement.",
            "WILLING_TO_RELOCATE": "Yes, I am willing to relocate for the right opportunity.",
            "SPONSORSHIP_REQUIRED": "No, I do not require visa sponsorship for India.",
            "WORK_AUTHORIZED": "Yes, I am legally authorized to work in India.",
            "NOTICE_PERIOD": f"I have a notice period of {self.profile.preferences.notice_period_days} days and can join immediately.",
            "SALARY_EXPECTATION": "My salary expectations are negotiable and aligned with market rates for this role.",
            "CURRENT_CTC": f"My current CTC is {self.profile.preferences.current_ctc or 'not disclosed'}.",
        }

        # Try exact template match
        template_key = None
        for key in templates:
            if key in canonical_question_id.upper() or key in subcategory.upper():
                template_key = key
                break

        if template_key:
            answer_text = templates[template_key]
            evidence_ids = ["template_based"]
        else:
            # Build from evidence
            facts = evidence_packet.get_all_supporting_facts()
            if facts:
                answer_text = ". ".join(facts[:3])
                evidence_ids = [e.evidence_id for e in evidence_packet.get_high_relevance()]
            else:
                return GeneratedAnswer(
                    question_id=question_id,
                    canonical_question_id=canonical_question_id,
                    answer_strategy=AnswerStrategy.TEMPLATE_GENERATION,
                    validation_status=ValidationStatus.INSUFFICIENT_EVIDENCE,
                    validation_errors=["No template or evidence available"],
                    requires_human_review=True,
                )

        # Handle options
        selected_options = []
        if answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX) and options:
            for opt in options:
                if opt.lower() in answer_text.lower():
                    selected_options.append(opt)
                    break

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text=answer_text,
            answer_value=answer_text,
            selected_options=selected_options,
            answer_type=answer_type,
            answer_strategy=AnswerStrategy.TEMPLATE_GENERATION,
            evidence_ids=evidence_ids,
            supported_claims=[answer_text],
            confidence=0.8,
            validation_status=ValidationStatus.READY_WITH_REVIEW,
        )

    def _llm_generation(
        self,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        category: str,
        subcategory: str,
        answer_type: AnswerType,
        options: list[str],
        max_length: int | None,
        evidence_packet: EvidencePacket,
        job_context: JobContext = None,
    ) -> GeneratedAnswer:
        """Ollama-based contextual generation with evidence grounding."""

        # This will be implemented with actual Ollama calls
        # For now, return a structured stub that indicates LLM generation needed

        evidence_facts = evidence_packet.get_all_supporting_facts()
        evidence_techs = evidence_packet.get_all_technologies()

        # Build prompt context
        context = {
            "question": question_text,
            "category": category,
            "subcategory": subcategory,
            "answer_type": answer_type.value,
            "options": options,
            "max_length": max_length,
            "evidence_facts": evidence_facts,
            "evidence_technologies": evidence_techs,
            "job_context": job_context.to_summary_dict() if job_context else {},
            "candidate_profile": {
                "name": self.profile.identity.full_name,
                "current_role": self.profile.get_current_employment().role if self.profile.get_current_employment() else "",
                "current_company": self.profile.get_current_employment().company if self.profile.get_current_employment() else "",
                "total_experience": self.profile.get_total_professional_experience_months() / 12,
            },
        }

        # For now, create a template-based answer using evidence
        # Real implementation will call Ollama
        answer_text = self._build_evidence_based_answer(context, category, subcategory)

        # Validate options
        selected_options = []
        if answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX) and options:
            for opt in options:
                if opt.lower() in answer_text.lower():
                    selected_options.append(opt)
                    break

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text=answer_text,
            answer_value=answer_text,
            selected_options=selected_options,
            answer_type=answer_type,
            answer_strategy=AnswerStrategy.LLM_GENERATION,
            evidence_ids=[e.evidence_id for e in evidence_packet.get_high_relevance()],
            supported_claims=evidence_facts,
            confidence=0.75,
            validation_status=ValidationStatus.NEEDS_HUMAN_REVIEW,  # LLM answers need review
            model_used=self.ollama_model,
            prompt_version="1.0",
            requires_human_review=True,
            review_reason="LLM-generated answer requires human verification",
        )

    def _build_evidence_based_answer(self, context: dict, category: str, subcategory: str) -> str:
        """Build answer from evidence (placeholder for LLM)."""
        facts = context["evidence_facts"]
        techs = context["evidence_technologies"]
        job = context["job_context"]
        profile = context["candidate_profile"]

        if not facts:
            return ""

        if category == "TECHNICAL_EXPERIENCE":
            # "I have X years of experience with [tech], building [projects]..."
            tech = subcategory.replace("_EXPERIENCE", "").replace("_", " ").title()
            relevant_facts = [f for f in facts if tech.lower() in f.lower()]
            if relevant_facts:
                return f"I have worked with {tech} in {profile['current_role']} at {profile['current_company']}, {relevant_facts[0].lower()}."
            return f"I have experience with {tech} through my projects including {', '.join(techs[:3])}."

        elif category == "PROFESSIONAL_EXPERIENCE":
            return f"As a {profile['current_role']} at {profile['current_company']}, {facts[0].lower()}. My background includes {profile['total_experience']:.1f} years of professional experience."

        elif category == "PROJECT_EXPERIENCE":
            return f"One significant project is {facts[0]}. This involved {', '.join(techs[:3])}."

        elif category == "BEHAVIORAL":
            return f"In my role at {profile['current_company']}, {facts[0].lower()}. I took ownership of the solution and delivered results."

        elif category == "MOTIVATION":
            # Handle job_context as JobContext object or dict
            if isinstance(job, dict):
                company_obj = job.get("company")
                if isinstance(company_obj, dict):
                    company = company_obj.get("name", "your company")
                else:
                    company = "your company"
            else:
                company_obj = getattr(job, "company", None)
                if company_obj and hasattr(company_obj, "name"):
                    company = company_obj.name
                else:
                    company = "your company"
            role = getattr(job, "title", "this role") if not isinstance(job, dict) else job.get("title", "this role")
            return f"I am interested in {role} at {company} because my experience in {', '.join(techs[:3])} aligns well with the requirements. {facts[0] if facts else ''}"

        return ". ".join(facts[:2])

    def _human_review(
        self,
        question_id: str,
        canonical_question_id: str,
        question_text: str,
        category: str,
        subcategory: str,
        answer_type: AnswerType,
        options: list[str],
        max_length: int | None,
        evidence_packet: EvidencePacket,
    ) -> GeneratedAnswer:
        """Escalate to human review."""

        return GeneratedAnswer(
            question_id=question_id,
            canonical_question_id=canonical_question_id,
            answer_text="",
            answer_strategy=AnswerStrategy.HUMAN_REVIEW,
            evidence_ids=[e.evidence_id for e in evidence_packet.retrieved_evidence],
            confidence=0.0,
            validation_status=ValidationStatus.NEEDS_HUMAN_REVIEW,
            requires_human_review=True,
            review_reason=f"Insufficient evidence for {category}/{subcategory}. Missing: {[m.description for m in evidence_packet.missing_evidence]}",
        )

    # ============================================================
    # Post-processing
    # ============================================================

    def _enforce_length_limits(self, answer: GeneratedAnswer, max_length: int | None) -> GeneratedAnswer:
        """Enforce word/character limits."""
        if not max_length:
            return answer

        answer.word_count = len(answer.answer_text.split())
        answer.char_count = len(answer.answer_text)

        if answer.char_count > max_length:
            answer.within_limits = False
            answer.validation_status = ValidationStatus.NEEDS_HUMAN_REVIEW
            answer.validation_errors.append(f"Answer exceeds {max_length} character limit ({answer.char_count} chars)")
            answer.requires_human_review = True
            answer.review_reason = f"Answer too long: {answer.char_count}/{max_length} chars"

        return answer

    def _validate_options(self, answer: GeneratedAnswer, options: list[str]) -> GeneratedAnswer:
        """Validate selected options against available options."""
        if not options:
            return answer

        invalid = [opt for opt in answer.selected_options if opt not in options]
        if invalid:
            answer.option_valid = False
            answer.validation_status = ValidationStatus.BLOCKED
            answer.validation_errors.append(f"Invalid options selected: {invalid}. Available: {options}")
            answer.requires_human_review = True
            answer.review_reason = "Selected option(s) not in available choices"

        # If no options selected but required, try to map
        if not answer.selected_options and answer.answer_text:
            for opt in options:
                if opt.lower() in answer.answer_text.lower():
                    answer.selected_options = [opt]
                    break

        return answer
