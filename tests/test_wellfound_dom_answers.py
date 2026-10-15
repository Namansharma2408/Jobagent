"""Answer-generator tests: grounded, validated, never fabricated."""

from __future__ import annotations

import pytest

from apps.wellfound_dom.answer_generator import (
    AnswerResult,
    build_company_interest_answer,
    classify_question,
    generate_answer,
    validate_answer,
)

JD = (
    "Acme builds a payments platform for small merchants. "
    "We are looking for a backend engineer to own billing services in Django "
    "and PostgreSQL, scale APIs for thousands of merchants, and improve "
    "reliability across the platform."
)


def _job(**overrides) -> dict:
    job = {
        "title": "Backend Engineer",
        "company": "Acme",
        "description": JD,
        "location": "Remote",
        "external_job_id": "1111-backend",
        "canonical_url": "https://wellfound.com/jobs/1111-backend",
        "source_metadata": {"detail_questions": []},
    }
    job.update(overrides)
    return job


class TestClassification:
    @pytest.mark.parametrize(
        "question,category",
        [
            ("What interests you about working for this company?", "company_interest"),
            ("Why do you want to join our company?", "company_interest"),
            ("Are you legally authorized to work in India?", "work_auth"),
            ("How many years of experience do you have with Python?", "experience"),
            ("Which programming languages are you proficient in?", "skills"),
            ("What is your highest qualification?", "education"),
            ("What is your notice period?", "availability"),
            ("What are your salary expectations?", "salary"),
        ],
    )
    def test_semantic_categories(self, question, category):
        assert classify_question(question) == category

    def test_glued_attribute_tokens(self):
        assert classify_question("react-select-form-input--yearsOfExperience-input") == "experience"
        assert classify_question("AreYouAuthorizedToWork") == "work_auth"

    def test_fit_and_experience_categories(self):
        assert classify_question("Why are you a good fit for this role?") == "company_interest"
        assert classify_question("Describe your relevant experience.") == "experience"

    def test_note_and_cover_letter_categories(self):
        assert classify_question("Write a note to Aeyesafe.") == "company_interest"
        assert classify_question("Cover letter") == "company_interest"


class TestCompanyInterestAnswer:
    def test_three_part_structure_without_placeholders(self):
        answer = build_company_interest_answer(
            company="Acme",
            role="Backend Engineer",
            jd_evidence="Acme builds a payments platform for small merchants; own billing services in Django",
            candidate_evidence="Software Developer; Python, Django, PostgreSQL, REST APIs (2 yrs)",
        )
        assert answer
        assert "Acme" in answer
        assert "Backend Engineer" in answer
        assert "payments platform" in answer
        assert "[" not in answer and "{" not in answer
        assert 40 <= len(answer.split()) <= 120

    def test_char_limit_respected(self):
        answer = build_company_interest_answer(
            company="Acme",
            role="Backend Engineer",
            jd_evidence="Acme builds a payments platform for small merchants",
            candidate_evidence="Python, Django, PostgreSQL",
            char_limit=120,
        )
        assert len(answer) <= 120

    def test_missing_evidence_returns_empty_never_fabricated(self):
        answer = build_company_interest_answer(
            company="Acme",
            role="Backend Engineer",
            jd_evidence="",
            candidate_evidence="Python, Django",
        )
        assert answer == ""


class FakeLLM:
    """Deterministic offline LLM stub."""

    def __init__(self, payload: str | None = None, raises: bool = False):
        self.payload = payload
        self.raises = raises
        self.calls = 0

    def generate_text(self, prompt: str, **kwargs) -> str:
        self.calls += 1
        if self.raises:
            raise RuntimeError("provider down")
        return self.payload or ""


class TestGenerateAnswer:
    def test_missing_evidence_is_unresolved(self):
        result = generate_answer(
            "What interests you about working for this company?",
            _job(description=""),
        )
        assert result.source == "unresolved"
        assert result.answer == ""

    def test_company_interest_generated_with_llm_available(self, monkeypatch):
        llm = FakeLLM(
            payload=(
                "I'm interested in Acme because its payments platform for small "
                "merchants aligns with my experience in Python and Django. I am "
                "drawn to owning billing services, where I could apply my REST "
                "API and PostgreSQL work to help Acme scale reliably."
            )
        )
        result = generate_answer(
            "What interests you about working for this company?",
            _job(),
            llm_provider=llm,
        )
        assert result.answer
        assert result.source in {"generated", "exact_match"}
        assert "Acme" in result.answer

    def test_llm_failure_falls_back_to_template(self):
        llm = FakeLLM(raises=True)
        result = generate_answer(
            "What interests you about working for this company?",
            _job(),
            llm_provider=llm,
        )
        # Template fallback still produces a grounded answer.
        assert result.answer
        assert "Acme" in result.answer

    def test_factual_question_grounded_in_profile(self):
        result = generate_answer(
            "Are you legally authorized to work in India?",
            _job(),
        )
        assert result.answer
        assert result.source in {"generated", "exact_match"}

    def test_result_shape(self):
        result = generate_answer("Why do you want to join?", _job())
        assert isinstance(result, AnswerResult)
        assert isinstance(result.evidence_refs, list)
        assert isinstance(result.validation, dict)


class TestValidation:
    def test_placeholder_answer_rejected(self):
        ok, reasons = validate_answer(
            "I love [Company] because of [product].",
            "What interests you about working here?",
            "Acme",
            "Backend Engineer",
            1000,
        )
        assert ok is False
        assert any("placeholder" in r for r in reasons)

    def test_wrong_company_rejected(self):
        ok, reasons = validate_answer(
            "I want to join Globex because its rockets are amazing and I love them.",
            "What interests you about working for this company?",
            "Acme",
            "Backend Engineer",
            1000,
        )
        assert ok is False
        assert any("company" in r for r in reasons)

    def test_char_limit_enforced(self):
        ok, reasons = validate_answer(
            "Acme builds a payments platform and I want to join as a Backend Engineer.",
            "What interests you?",
            "Acme",
            "Backend Engineer",
            20,
        )
        assert ok is False
        assert any("exceeds char_limit" in r for r in reasons)

    def test_clean_answer_passes(self):
        answer = build_company_interest_answer(
            "Acme",
            "Backend Engineer",
            "payments platform for small merchants",
            "Python, Django, PostgreSQL",
        )
        ok, reasons = validate_answer(
            answer, "What interests you about working here?", "Acme", "Backend Engineer", 1000
        )
        assert ok is True, reasons


class TestSignoffSanitization:
    def test_trailing_signoff_stripped(self):
        from apps.wellfound_dom.answer_generator import sanitize_llm_draft

        draft = (
            "I am excited to apply for the Backend Engineer role at Acme because "
            "it matches my Python and Django work building billing services, and "
            "Acme's payments platform for merchants is exactly the kind of product "
            "engineering I do best.\n\nBest regards,\n[Your Name]"
        )
        clean = sanitize_llm_draft(draft)
        assert "[Your Name]" not in clean
        assert "Best regards" not in clean
        assert "Backend Engineer" in clean and "Acme" in clean

    def test_sanitized_draft_passes_validation(self):
        from apps.wellfound_dom.answer_generator import sanitize_llm_draft

        draft = (
            "I am excited to apply for the Backend Engineer role at Acme because "
            "it matches my Python and Django work building billing services, and "
            "Acme's payments platform for merchants is exactly the kind of product "
            "engineering I do best.\n\nBest regards,\n[Your Name]"
        )
        clean = sanitize_llm_draft(draft)
        ok, reasons = validate_answer(
            clean, "Why Acme?", "Acme", "Backend Engineer", 1000
        )
        assert ok is True, reasons

    def test_signoff_draft_accepted_not_discarded(self):
        """Regression: a grounded draft with a polite sign-off must be used,
        not thrown away for the template fallback."""
        llm = FakeLLM(
            payload=(
                "I am excited to apply for the Backend Engineer role at Acme "
                "because it matches my Python and Django work building billing "
                "services, and Acme's payments platform for merchants is exactly "
                "the kind of product engineering I do best.\n\nBest regards,\n"
                "[Your Name]"
            )
        )
        result = generate_answer(
            "What interests you about working for this company?",
            _job(),
            llm_provider=llm,
        )
        assert result.source == "generated", result.validation
        assert "[Your Name]" not in result.answer

    def test_candidate_strengths_read_as_prose(self):
        from apps.wellfound_dom.answer_generator import build_candidate_strengths

        text = build_candidate_strengths(
            {"current_role": "Software Developer",
             "current_company": "Ecera Systems",
             "programming_languages": ["Python", "TypeScript"],
             "skills": ["Python", "React", "Django"]},
            {"skill_experience_years": {"Python": "2", "C++": "3"}},
        )
        assert "Software Developer at Ecera Systems" in text
        assert "(2)" not in text and "(3)" not in text
