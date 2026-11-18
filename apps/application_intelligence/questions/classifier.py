"""Question Classifier - classifies questions using deterministic + LLM hybrid approach.

Uses deterministic alias matching first, then LLM for ambiguous cases.
"""

from __future__ import annotations

import json
import logging
import urllib.request
from dataclasses import dataclass
from typing import Optional

from apps.forms.normalizer import normalize
from apps.application_intelligence.questions.schemas import (
    ExtractedQuestion,
    QuestionSet,
    QuestionCategory,
    QuestionSubcategory,
    DEFAULT_PROFILE_MAPPINGS,
    QuestionClassificationResult,
)

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Result of question classification."""
    question_set: QuestionSet
    classified_count: int
    llm_calls: int
    warnings: list[str]


class QuestionClassifier:
    """Classifies questions using deterministic + LLM hybrid approach."""

    def __init__(
        self,
        ollama_model: str = "qwen3.5:9b",
        ollama_base_url: str = "http://127.0.0.1:11434",
        ollama_timeout: float = 60.0,
        enable_llm: bool = True,
        confidence_threshold: float = 0.6,
    ):
        self.ollama_model = ollama_model
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.ollama_timeout = ollama_timeout
        self.enable_llm = enable_llm
        self.confidence_threshold = confidence_threshold
        self._profile_mappings = DEFAULT_PROFILE_MAPPINGS.copy()

    def classify(self, question_set: QuestionSet) -> ClassificationResult:
        """Classify all questions in a set."""
        warnings = []
        classified_count = 0
        llm_calls = 0

        for question in question_set.questions:
            try:
                # If already confident, skip
                if question.classification_confidence >= self.confidence_threshold:
                    classified_count += 1
                    continue

                # Try deterministic re-classification first
                new_cat, new_sub, new_conf, reasoning = self._deterministic_classify(question)

                if new_conf >= self.confidence_threshold:
                    question.category = new_cat
                    question.subcategory = new_sub
                    question.classification_confidence = new_conf
                    question.classification_reasoning = reasoning
                    question.classification_method = "deterministic"
                    classified_count += 1
                    continue

                # Try LLM classification if enabled
                if self.enable_llm and new_conf < self.confidence_threshold:
                    llm_cat, llm_sub, llm_conf, llm_reasoning = self._llm_classify(question)
                    llm_calls += 1

                    if llm_conf >= self.confidence_threshold:
                        question.category = llm_cat
                        question.subcategory = llm_sub
                        question.classification_confidence = llm_conf
                        question.classification_reasoning = llm_reasoning
                        question.classification_method = "llm"
                        classified_count += 1
                        continue

                    # Use best of deterministic and LLM
                    if llm_conf > new_conf:
                        question.category = llm_cat
                        question.subcategory = llm_sub
                        question.classification_confidence = llm_conf
                        question.classification_reasoning = f"LLM: {llm_reasoning}"
                        question.classification_method = "llm"
                    else:
                        question.category = new_cat
                        question.subcategory = new_sub
                        question.classification_confidence = new_conf
                        question.classification_reasoning = f"Deterministic: {reasoning}"
                        question.classification_method = "deterministic"

                    classified_count += 1

            except Exception as e:
                warnings.append(f"Classification failed for {question.question_id}: {e}")

        # Update question set counts
        question_set.classified_count = classified_count
        question_set.ambiguous_count = sum(
            1 for q in question_set.questions if q.classification_confidence < self.confidence_threshold
        )

        return ClassificationResult(
            question_set=question_set,
            classified_count=classified_count,
            llm_calls=llm_calls,
            warnings=warnings,
        )

    def _deterministic_classify(
        self,
        question: ExtractedQuestion,
    ) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """Deterministic classification using alias matching."""
        from apps.forms.resolver import ALIASES, _matches

        text = normalize(f"{question.question_text} {question.context}")

        best_match = None
        best_score = 0

        for profile_key, aliases in ALIASES.items():
            for alias in aliases:
                if _matches(text, alias):
                    score = len(alias.split()) * 10
                    if score > best_score:
                        best_score = score
                        best_match = profile_key

        if best_match:
            subcategory = self._profile_key_to_subcategory(best_match)
            if subcategory:
                category = self._subcategory_to_category(subcategory)
                confidence = min(0.9, 0.5 + (best_score / 100))
                return category, subcategory, confidence, f"Alias match: {best_match} (score: {best_score})"

        # Fallback keyword classification
        return self._keyword_classify(text)

    def _profile_key_to_subcategory(self, profile_key: str) -> Optional[QuestionSubcategory]:
        """Map profile key to subcategory."""
        mapping = {
            "first_name": QuestionSubcategory.FIRST_NAME,
            "last_name": QuestionSubcategory.LAST_NAME,
            "name": QuestionSubcategory.FULL_NAME,
            "email": QuestionSubcategory.EMAIL,
            "phone": QuestionSubcategory.PHONE,
            "phone_country_code": QuestionSubcategory.PHONE_COUNTRY_CODE,
            "address": QuestionSubcategory.CURRENT_ADDRESS,
            "city": QuestionSubcategory.CITY,
            "state": QuestionSubcategory.STATE,
            "country": QuestionSubcategory.COUNTRY,
            "postal_code": QuestionSubcategory.POSTAL_CODE,
            "linkedin": QuestionSubcategory.LINKEDIN,
            "github": QuestionSubcategory.GITHUB,
            "portfolio": QuestionSubcategory.PORTFOLIO,
            "language": QuestionSubcategory.LANGUAGES,
            "experience_years": QuestionSubcategory.TOTAL_EXPERIENCE_YEARS,
            "current_company": QuestionSubcategory.CURRENT_COMPANY,
            "current_job_title": QuestionSubcategory.CURRENT_TITLE,
            "current_ctc": QuestionSubcategory.CURRENT_SALARY,
            "expected_ctc": QuestionSubcategory.EXPECTED_SALARY,
            "notice_period_days": QuestionSubcategory.NOTICE_PERIOD_DAYS,
            "serving_notice_period": QuestionSubcategory.SERVING_NOTICE,
            "availability_date": QuestionSubcategory.AVAILABILITY_DATE,
            "degree": QuestionSubcategory.HIGHEST_DEGREE,
            "university": QuestionSubcategory.UNIVERSITY,
            "major": QuestionSubcategory.DEGREE_FIELD,
            "graduation_year": QuestionSubcategory.GRADUATION_YEAR,
            "cgpa": QuestionSubcategory.GPA,
            "degree_completed": QuestionSubcategory.DEGREE_COMPLETED,
            "primary_skill": QuestionSubcategory.PRIMARY_SKILLS,
            "skills": QuestionSubcategory.TECHNICAL_SKILLS,
            "work_authorization": QuestionSubcategory.WORK_AUTHORIZED,
            "sponsorship_required": QuestionSubcategory.SPONSORSHIP_REQUIRED,
            "citizenship": QuestionSubcategory.CITIZENSHIP,
            "willing_to_relocate": QuestionSubcategory.WILLING_TO_RELOCATE,
            "remote_work": QuestionSubcategory.REMOTE_WORK,
            "shift_preference": QuestionSubcategory.SHIFT_PREFERENCE,
            "willing_to_travel": QuestionSubcategory.WILLING_TO_TRAVEL,
            "role_type": QuestionSubcategory.ROLE_TYPE,
            "internship_type": QuestionSubcategory.ROLE_TYPE,
            "reason_for_applying": QuestionSubcategory.REASON_FOR_APPLYING,
            "referral_source": QuestionSubcategory.REFERRAL_SOURCE,
            "gender": QuestionSubcategory.GENDER,
            "date_of_birth": QuestionSubcategory.DATE_OF_BIRTH,
            "pronouns": QuestionSubcategory.PRONOUNS,
            "resume_path": QuestionSubcategory.RESUME,
            "cover_letter": QuestionSubcategory.COVER_LETTER,
            "reference_name": QuestionSubcategory.REFERENCE_NAME,
            "reference_email": QuestionSubcategory.REFERENCE_EMAIL,
            "reference_phone": QuestionSubcategory.REFERENCE_PHONE,
            "salary_currency": QuestionSubcategory.SALARY_CURRENCY,
        }
        return mapping.get(profile_key)

    def _subcategory_to_category(self, subcategory: QuestionSubcategory) -> QuestionCategory:
        """Map subcategory to category."""
        category_map = {
            QuestionSubcategory.FIRST_NAME: QuestionCategory.PERSONAL_INFO,
            QuestionSubcategory.LAST_NAME: QuestionCategory.PERSONAL_INFO,
            QuestionSubcategory.FULL_NAME: QuestionCategory.PERSONAL_INFO,
            QuestionSubcategory.MIDDLE_NAME: QuestionCategory.PERSONAL_INFO,
            QuestionSubcategory.PREFERRED_NAME: QuestionCategory.PERSONAL_INFO,
            QuestionSubcategory.EMAIL: QuestionCategory.CONTACT,
            QuestionSubcategory.PHONE: QuestionCategory.CONTACT,
            QuestionSubcategory.PHONE_COUNTRY_CODE: QuestionCategory.CONTACT,
            QuestionSubcategory.CURRENT_ADDRESS: QuestionCategory.LOCATION,
            QuestionSubcategory.CITY: QuestionCategory.LOCATION,
            QuestionSubcategory.STATE: QuestionCategory.LOCATION,
            QuestionSubcategory.COUNTRY: QuestionCategory.LOCATION,
            QuestionSubcategory.POSTAL_CODE: QuestionCategory.LOCATION,
            QuestionSubcategory.WILLING_TO_RELOCATE: QuestionCategory.LOCATION,
            QuestionSubcategory.RELOCATION_PREFERENCE: QuestionCategory.LOCATION,
            QuestionSubcategory.WORK_AUTHORIZED: QuestionCategory.WORK_AUTHORIZATION,
            QuestionSubcategory.SPONSORSHIP_REQUIRED: QuestionCategory.WORK_AUTHORIZATION,
            QuestionSubcategory.CITIZENSHIP: QuestionCategory.WORK_AUTHORIZATION,
            QuestionSubcategory.VISA_STATUS: QuestionCategory.WORK_AUTHORIZATION,
            QuestionSubcategory.VISA_TYPE: QuestionCategory.WORK_AUTHORIZATION,
            QuestionSubcategory.TOTAL_EXPERIENCE_YEARS: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.RELEVANT_EXPERIENCE_YEARS: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.SKILL_EXPERIENCE_YEARS: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.MANAGEMENT_EXPERIENCE: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.CURRENT_COMPANY: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.CURRENT_TITLE: QuestionCategory.EXPERIENCE,
            QuestionSubcategory.NOTICE_PERIOD: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.SERVING_NOTICE: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.HIGHEST_DEGREE: QuestionCategory.EDUCATION,
            QuestionSubcategory.DEGREE_FIELD: QuestionCategory.EDUCATION,
            QuestionSubcategory.UNIVERSITY: QuestionCategory.EDUCATION,
            QuestionSubcategory.GRADUATION_YEAR: QuestionCategory.EDUCATION,
            QuestionSubcategory.GPA: QuestionCategory.EDUCATION,
            QuestionSubcategory.DEGREE_COMPLETED: QuestionCategory.EDUCATION,
            QuestionSubcategory.CERTIFICATIONS: QuestionCategory.EDUCATION,
            QuestionSubcategory.PRIMARY_SKILLS: QuestionCategory.SKILLS,
            QuestionSubcategory.TECHNICAL_SKILLS: QuestionCategory.SKILLS,
            QuestionSubcategory.LANGUAGES: QuestionCategory.SKILLS,
            QuestionSubcategory.TOOLS: QuestionCategory.SKILLS,
            QuestionSubcategory.CURRENT_SALARY: QuestionCategory.COMPENSATION,
            QuestionSubcategory.EXPECTED_SALARY: QuestionCategory.COMPENSATION,
            QuestionSubcategory.SALARY_CURRENCY: QuestionCategory.COMPENSATION,
            QuestionSubcategory.AVAILABILITY_DATE: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.NOTICE_PERIOD_DAYS: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.SHIFT_PREFERENCE: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.WILLING_TO_TRAVEL: QuestionCategory.AVAILABILITY,
            QuestionSubcategory.REMOTE_WORK: QuestionCategory.PREFERENCES,
            QuestionSubcategory.WORK_ARRANGEMENT: QuestionCategory.PREFERENCES,
            QuestionSubcategory.ROLE_TYPE: QuestionCategory.PREFERENCES,
            QuestionSubcategory.REFERRAL_SOURCE: QuestionCategory.PREFERENCES,
            QuestionSubcategory.REASON_FOR_APPLYING: QuestionCategory.MOTIVATION,
            QuestionSubcategory.GENDER: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.DATE_OF_BIRTH: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.PRONOUNS: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.VETERAN_STATUS: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.DISABILITY_STATUS: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.ETHNICITY: QuestionCategory.DEMOGRAPHICS,
            QuestionSubcategory.RESUME: QuestionCategory.DOCUMENTS,
            QuestionSubcategory.COVER_LETTER: QuestionCategory.DOCUMENTS,
            QuestionSubcategory.PORTFOLIO: QuestionCategory.DOCUMENTS,
            QuestionSubcategory.LINKEDIN: QuestionCategory.DOCUMENTS,
            QuestionSubcategory.GITHUB: QuestionCategory.DOCUMENTS,
            QuestionSubcategory.REFERENCE_NAME: QuestionCategory.REFERENCES,
            QuestionSubcategory.REFERENCE_EMAIL: QuestionCategory.REFERENCES,
            QuestionSubcategory.REFERENCE_PHONE: QuestionCategory.REFERENCES,
            QuestionSubcategory.WHY_THIS_ROLE: QuestionCategory.MOTIVATION,
            QuestionSubcategory.WHY_THIS_COMPANY: QuestionCategory.MOTIVATION,
            QuestionSubcategory.CAREER_GOALS: QuestionCategory.MOTIVATION,
            QuestionSubcategory.KNOCKOUT_QUESTION: QuestionCategory.SCREENING,
            QuestionSubcategory.ELIGIBILITY_CONFIRMATION: QuestionCategory.SCREENING,
            QuestionSubcategory.EEO_GENDER: QuestionCategory.EEO,
            QuestionSubcategory.EEO_RACE: QuestionCategory.EEO,
            QuestionSubcategory.EEO_VETERAN: QuestionCategory.EEO,
            QuestionSubcategory.EEO_DISABILITY: QuestionCategory.EEO,
        }
        return category_map.get(subcategory, QuestionCategory.OTHER)

    def _keyword_classify(self, text: str) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """Keyword-based fallback classification."""
        text_lower = text.lower()

        # Use the same logic as extractor
        keyword_rules = [
            (["first name", "given name", "forename"], QuestionCategory.PERSONAL_INFO, QuestionSubcategory.FIRST_NAME),
            (["last name", "surname", "family name"], QuestionCategory.PERSONAL_INFO, QuestionSubcategory.LAST_NAME),
            (["full name", "complete name", "legal name"], QuestionCategory.PERSONAL_INFO, QuestionSubcategory.FULL_NAME),
            (["middle name"], QuestionCategory.PERSONAL_INFO, QuestionSubcategory.MIDDLE_NAME),
            (["email", "e-mail", "mail address"], QuestionCategory.CONTACT, QuestionSubcategory.EMAIL),
            (["phone", "telephone", "mobile", "cell"], QuestionCategory.CONTACT, QuestionSubcategory.PHONE),
            (["address", "street", "residence"], QuestionCategory.LOCATION, QuestionSubcategory.CURRENT_ADDRESS),
            (["city"], QuestionCategory.LOCATION, QuestionSubcategory.CITY),
            (["state", "province"], QuestionCategory.LOCATION, QuestionSubcategory.STATE),
            (["country"], QuestionCategory.LOCATION, QuestionSubcategory.COUNTRY),
            (["zip", "postal", "pincode"], QuestionCategory.LOCATION, QuestionSubcategory.POSTAL_CODE),
            (["relocate"], QuestionCategory.LOCATION, QuestionSubcategory.WILLING_TO_RELOCATE),
            (["authorized to work", "work authorization", "right to work", "eligible to work"], QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.WORK_AUTHORIZED),
            (["sponsor", "visa sponsorship", "h1b", "work visa"], QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.SPONSORSHIP_REQUIRED),
            (["citizen", "nationality"], QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.CITIZENSHIP),
            (["years of experience", "experience in years", "total experience"], QuestionCategory.EXPERIENCE, QuestionSubcategory.TOTAL_EXPERIENCE_YEARS),
            (["experience with", "years using"], QuestionCategory.EXPERIENCE, QuestionSubcategory.SKILL_EXPERIENCE_YEARS),
            (["management experience", "people management"], QuestionCategory.EXPERIENCE, QuestionSubcategory.MANAGEMENT_EXPERIENCE),
            (["current company", "present employer"], QuestionCategory.EXPERIENCE, QuestionSubcategory.CURRENT_COMPANY),
            (["current title", "current role"], QuestionCategory.EXPERIENCE, QuestionSubcategory.CURRENT_TITLE),
            (["degree", "qualification", "education level"], QuestionCategory.EDUCATION, QuestionSubcategory.HIGHEST_DEGREE),
            (["university", "college", "institution", "school name"], QuestionCategory.EDUCATION, QuestionSubcategory.UNIVERSITY),
            (["major", "field of study", "specialization"], QuestionCategory.EDUCATION, QuestionSubcategory.DEGREE_FIELD),
            (["graduation"], QuestionCategory.EDUCATION, QuestionSubcategory.GRADUATION_YEAR),
            (["gpa", "grade point"], QuestionCategory.EDUCATION, QuestionSubcategory.GPA),
            (["skill", "technology", "tech stack", "programming", "tools"], QuestionCategory.SKILLS, QuestionSubcategory.TECHNICAL_SKILLS),
            (["primary skill", "main skill"], QuestionCategory.SKILLS, QuestionSubcategory.PRIMARY_SKILLS),
            (["current salary", "current compensation", "current ctc", "present salary"], QuestionCategory.COMPENSATION, QuestionSubcategory.CURRENT_SALARY),
            (["expected salary", "desired salary", "salary expectation", "expected ctc"], QuestionCategory.COMPENSATION, QuestionSubcategory.EXPECTED_SALARY),
            (["notice period", "notice duration", "days notice"], QuestionCategory.AVAILABILITY, QuestionSubcategory.NOTICE_PERIOD_DAYS),
            (["serving notice"], QuestionCategory.AVAILABILITY, QuestionSubcategory.SERVING_NOTICE),
            (["available to start", "start date", "joining date", "availability date"], QuestionCategory.AVAILABILITY, QuestionSubcategory.AVAILABILITY_DATE),
            (["shift"], QuestionCategory.AVAILABILITY, QuestionSubcategory.SHIFT_PREFERENCE),
            (["travel"], QuestionCategory.AVAILABILITY, QuestionSubcategory.WILLING_TO_TRAVEL),
            (["remote", "work from home", "work remotely"], QuestionCategory.PREFERENCES, QuestionSubcategory.REMOTE_WORK),
            (["employment type", "job type", "position type", "role type"], QuestionCategory.PREFERENCES, QuestionSubcategory.ROLE_TYPE),
            (["referral", "hear about"], QuestionCategory.PREFERENCES, QuestionSubcategory.REFERRAL_SOURCE),
            (["why this role", "why this company", "why join", "interest in", "motivation"], QuestionCategory.MOTIVATION, QuestionSubcategory.REASON_FOR_APPLYING),
            (["resume", "cv", "curriculum vitae"], QuestionCategory.DOCUMENTS, QuestionSubcategory.RESUME),
            (["cover letter"], QuestionCategory.DOCUMENTS, QuestionSubcategory.COVER_LETTER),
            (["reference"], QuestionCategory.REFERENCES, QuestionSubcategory.REFERENCE_NAME),
            (["gender", "sex"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.GENDER),
            (["date of birth", "dob", "birth date"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.DATE_OF_BIRTH),
            (["pronoun"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.PRONOUNS),
            (["veteran"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.VETERAN_STATUS),
            (["disability", "disabled"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.DISABILITY_STATUS),
            (["race", "ethnicity", "ethnic"], QuestionCategory.DEMOGRAPHICS, QuestionSubcategory.ETHNICITY),
        ]

        for keywords, category, subcategory in keyword_rules:
            if any(kw in text_lower for kw in keywords):
                return category, subcategory, 0.5, f"Keyword match: {keywords[0]}"

        return QuestionCategory.OTHER, QuestionSubcategory.OTHER, 0.1, "No keyword match"

    def _llm_classify(self, question: ExtractedQuestion) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """LLM-based classification for ambiguous questions."""

        prompt = self._build_classification_prompt(question)
        system = self._get_system_prompt()

        try:
            response = self._call_ollama(system, prompt)
            return self._parse_llm_response(response, question)
        except Exception as e:
            logger.warning(f"LLM classification failed: {e}")
            return QuestionCategory.OTHER, QuestionSubcategory.OTHER, 0.0, f"LLM error: {e}"

    def _build_classification_prompt(self, question: ExtractedQuestion) -> str:
        """Build LLM prompt for question classification."""

        options_text = ""
        if question.options:
            options_text = "\nOptions:\n" + "\n".join(
                f"  - {opt.label} (value: {opt.value})" for opt in question.options
            )

        context_text = f"\nContext: {question.context}" if question.context else ""

        return f"""Classify this job application question into a category and subcategory.

QUESTION: {question.question_text}{context_text}
FIELD TYPE: {question.field_kind}
REQUIRED: {question.required}{options_text}

CATEGORIES:
- personal_info: first_name, last_name, full_name, middle_name, preferred_name
- contact: email, phone, phone_country_code
- location: current_address, city, state, country, postal_code, willing_to_relocate, relocation_preference
- work_authorization: work_authorized, sponsorship_required, citizenship, visa_status, visa_type
- experience: total_experience_years, relevant_experience_years, skill_experience_years, management_experience, current_company, current_title, notice_period, serving_notice
- education: highest_degree, degree_field, university, graduation_year, gpa, degree_completed, certifications
- skills: primary_skills, technical_skills, languages, tools
- compensation: current_salary, expected_salary, salary_currency
- availability: availability_date, notice_period_days, shift_preference, willing_to_travel
- preferences: remote_work, work_arrangement, role_type, referral_source, reason_for_applying
- demographics: gender, date_of_birth, pronouns, veteran_status, disability_status, ethnicity
- documents: resume, cover_letter, portfolio, linkedin, github
- references: reference_name, reference_email, reference_phone
- motivation: why_this_role, why_this_company, career_goals
- screening: knockout_question, eligibility_confirmation
- eeo: eeo_gender, eeo_race, eeo_veteran, eeo_disability
- other: other

Return JSON only:
{{
  "category": "category_name",
  "subcategory": "subcategory_name",
  "confidence": 0.0-1.0,
  "reasoning": "brief explanation"
}}"""

    def _get_system_prompt(self) -> str:
        return """You are a precise job application question classifier. Classify questions into the exact categories and subcategories provided. Return valid JSON only. Be concise in reasoning."""

    def _call_ollama(self, system: str, prompt: str) -> str:
        """Call Ollama API."""
        payload = {
            "model": self.ollama_model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            f"{self.ollama_base_url}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(request, timeout=self.ollama_timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")

        payload = json.loads(raw)
        content = payload.get("message", {}).get("content", "")

        if not content.strip():
            raise RuntimeError("Ollama returned empty response")

        return content

    def _parse_llm_response(
        self,
        content: str,
        question: ExtractedQuestion,
    ) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """Parse LLM classification response."""

        try:
            # Extract JSON
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = content[start:end]
                data = json.loads(json_str)

                category_str = data.get("category", "other")
                subcategory_str = data.get("subcategory", "other")
                confidence = float(data.get("confidence", 0.0))
                reasoning = data.get("reasoning", "")

                # Validate category
                try:
                    category = QuestionCategory(category_str)
                except ValueError:
                    category = QuestionCategory.OTHER

                # Validate subcategory
                try:
                    subcategory = QuestionSubcategory(subcategory_str)
                except ValueError:
                    subcategory = QuestionSubcategory.OTHER

                # Validate category-subcategory consistency
                expected_category = self._subcategory_to_category(subcategory)
                if category != expected_category and category != QuestionCategory.OTHER:
                    category = expected_category

                return category, subcategory, confidence, reasoning

        except Exception as e:
            logger.warning(f"Failed to parse LLM response: {e}")

        return QuestionCategory.OTHER, QuestionSubcategory.OTHER, 0.0, "Parse failed"

    def classify_single(self, question: ExtractedQuestion) -> QuestionClassificationResult:
        """Classify a single question and return detailed result."""
        cat, sub, conf, reasoning = self._deterministic_classify(question)

        evidence = {
            "method": "deterministic",
            "reasoning": reasoning,
            "question_text": question.question_text,
            "canonical": question.canonical_question,
            "context": question.context,
            "field_kind": question.field_kind,
            "options": [{"label": o.label, "value": o.value} for o in question.options],
        }

        if conf < self.confidence_threshold and self.enable_llm:
            llm_cat, llm_sub, llm_conf, llm_reasoning = self._llm_classify(question)
            evidence["llm_attempted"] = True
            evidence["llm_reasoning"] = llm_reasoning
            evidence["llm_confidence"] = llm_conf

            if llm_conf > conf:
                cat, sub, conf = llm_cat, llm_sub, llm_conf
                evidence["method"] = "llm"
                evidence["final_reasoning"] = llm_reasoning

        # Update question
        question.category = cat
        question.subcategory = sub
        question.classification_confidence = conf
        question.classification_method = evidence["method"]
        question.classification_reasoning = evidence.get("final_reasoning", reasoning)

        return QuestionClassificationResult(
            question=question,
            classification={
                "category": cat.value,
                "subcategory": sub.value,
                "confidence": conf,
                "method": evidence["method"],
            },
            evidence=evidence,
            warnings=[],
        )


def classify_question_set(
    question_set: QuestionSet,
    ollama_model: str = "qwen3.5:9b",
    ollama_base_url: str = "http://127.0.0.1:11434",
    enable_llm: bool = True,
) -> ClassificationResult:
    """Convenience function to classify a question set."""
    classifier = QuestionClassifier(
        ollama_model=ollama_model,
        ollama_base_url=ollama_base_url,
        enable_llm=enable_llm,
    )
    return classifier.classify(question_set)
