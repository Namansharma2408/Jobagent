"""Question Extractor - extracts and structures questions from application forms.

Reuses the existing form scanner infrastructure to extract questions,
then normalizes and enriches them for the question intelligence engine.
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Any, Optional
from playwright.sync_api import Page

from apps.forms.scanner import (
    scan_page,
    scan_frame,
    find_application_frame,
    FormSnapshot,
    FormField,
    FormOption,
)
from apps.forms.models import FieldKind
from apps.forms.normalizer import canonicalize, normalize
from apps.application_intelligence.questions.schemas import (
    ExtractedQuestion,
    QuestionSet,
    QuestionCategory,
    QuestionSubcategory,
    AnswerType,
    QuestionCriticality,
    QuestionSource,
    QuestionOption,
    DEFAULT_PROFILE_MAPPINGS,
)

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of question extraction."""
    question_set: QuestionSet
    form_snapshot: FormSnapshot
    extraction_time_ms: int
    warnings: list[str]


class QuestionExtractor:
    """Extracts questions from application forms using the existing scanner."""

    def __init__(self):
        self._profile_mappings = DEFAULT_PROFILE_MAPPINGS.copy()

    def extract_from_page(
        self,
        page: Page,
        form_id: str = "",
        page_url: str = "",
    ) -> ExtractionResult:
        """Extract questions from a page (main frame or iframe)."""
        start_time = time.monotonic()
        warnings = []

        # Scan the page for form fields
        try:
            snapshot = scan_page(page)
        except Exception as e:
            logger.warning(f"Page scan failed, trying frame scan: {e}")
            frame = find_application_frame(page)
            if frame:
                snapshot = scan_frame(frame)
                warnings.append("Used iframe scan instead of page scan")
            else:
                raise RuntimeError("No application form found on page")

        if not hasattr(snapshot, "fields"):
            # scan_page() returns list[FormField]; wrap it so the
            # form id / ExtractionResult see a real FormSnapshot.
            fields_list = list(snapshot or [])
            snapshot = FormSnapshot(
                fields=fields_list,
                signature="|".join(f"{f.field_id}:{f.question}" for f in fields_list)[:2000],
                timestamp=time.monotonic(),
            )

        # Convert FormFields to ExtractedQuestions
        # scan_page() returns list[FormField]; scan_frame() a FormSnapshot.
        fields = snapshot.fields if hasattr(snapshot, "fields") else list(snapshot or [])
        questions = self._convert_form_fields(fields, page_url)

        # Build question set
        question_set = QuestionSet(
            form_id=form_id or self._generate_form_id(snapshot),
            page_url=page_url,
            questions=questions,
            total_questions=len(questions),
            required_count=sum(1 for q in questions if q.required),
            knockout_count=sum(1 for q in questions if q.criticality == QuestionCriticality.KNOCKOUT),
            classified_count=sum(1 for q in questions if q.subcategory != QuestionSubcategory.OTHER),
            ambiguous_count=sum(1 for q in questions if q.classification_confidence < 0.6),
        )

        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        return ExtractionResult(
            question_set=question_set,
            form_snapshot=snapshot,
            extraction_time_ms=elapsed_ms,
            warnings=warnings,
        )

    def extract_from_snapshot(self, snapshot: FormSnapshot, page_url: str = "") -> QuestionSet:
        """Extract questions from an existing FormSnapshot."""
        # scan_page() returns list[FormField]; scan_frame() a FormSnapshot.
        fields = snapshot.fields if hasattr(snapshot, "fields") else list(snapshot or [])
        questions = self._convert_form_fields(fields, page_url)

        return QuestionSet(
            form_id=self._generate_form_id(snapshot),
            page_url=page_url,
            questions=questions,
            total_questions=len(questions),
            required_count=sum(1 for q in questions if q.required),
            knockout_count=sum(1 for q in questions if q.criticality == QuestionCriticality.KNOCKOUT),
            classified_count=sum(1 for q in questions if q.subcategory != QuestionSubcategory.OTHER),
            ambiguous_count=sum(1 for q in questions if q.classification_confidence < 0.6),
        )

    def _convert_form_fields(
        self,
        fields: list[FormField],
        page_url: str,
    ) -> list[ExtractedQuestion]:
        """Convert FormFields to ExtractedQuestions with classification."""
        questions = []

        for field in fields:
            try:
                question = self._convert_field(field, page_url)
                if question:
                    questions.append(question)
            except Exception as e:
                logger.warning(f"Failed to convert field {field.field_id}: {e}")
                continue

        return questions

    def _convert_field(self, field: FormField, page_url: str) -> Optional[ExtractedQuestion]:
        """Convert a single FormField to ExtractedQuestion."""

        # Determine answer type from field kind
        answer_type = self._field_kind_to_answer_type(field.kind)

        # Build canonical question for matching
        canonical = canonicalize(field.question)

        # Determine category and subcategory
        category, subcategory, confidence, reasoning = self._classify_question(field, canonical)

        # Determine criticality
        criticality = self._determine_criticality(field, subcategory)

        # Get profile key mapping
        profile_key, profile_confidence = self._get_profile_mapping(subcategory, field)

        # Convert options
        options = self._convert_options(field.options)

        # Check for knockout values
        knockout_values = self._identify_knockout_values(field, subcategory)

        # Build validation rules
        validation_rules = self._build_validation_rules(field)

        # Generate question ID
        question_id = self._generate_question_id(field)

        question = ExtractedQuestion(
            question_id=question_id,
            source_field_id=field.field_id,
            question_text=field.question,
            canonical_question=canonical,
            context=field.context,
            field_kind=field.kind.value,
            answer_type=answer_type,
            required=field.required,
            options=options,
            category=category,
            subcategory=subcategory,
            criticality=criticality,
            classification_confidence=confidence,
            classification_method="deterministic",
            classification_reasoning=reasoning,
            profile_key=profile_key,
            profile_key_confidence=profile_confidence,
            source=QuestionSource.FORM_FIELD,
            page_url=page_url,
            dom_index=field.metadata.get("dom_index", 0) if field.metadata else 0,
            group_id=field.group_id or "",
            validation_rules=validation_rules,
            knockout_values=knockout_values,
        )

        return question

    def _field_kind_to_answer_type(self, kind: FieldKind) -> AnswerType:
        """Map FieldKind to AnswerType."""
        mapping = {
            FieldKind.TEXT: AnswerType.TEXT,
            FieldKind.TEXTAREA: AnswerType.TEXTAREA,
            FieldKind.EMAIL: AnswerType.EMAIL,
            FieldKind.PHONE: AnswerType.PHONE,
            FieldKind.NUMBER: AnswerType.NUMBER,
            FieldKind.DATE: AnswerType.DATE,
            FieldKind.URL: AnswerType.URL,
            FieldKind.SELECT: AnswerType.SELECT,
            FieldKind.COMBOBOX: AnswerType.SELECT,
            FieldKind.RADIO: AnswerType.RADIO,
            FieldKind.CHECKBOX: AnswerType.CHECKBOX,
            FieldKind.FILE: AnswerType.FILE,
            FieldKind.UNKNOWN: AnswerType.UNKNOWN,
        }
        return mapping.get(kind, AnswerType.UNKNOWN)

    def _classify_question(
        self,
        field: FormField,
        canonical: str,
    ) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """Classify a question using deterministic rules."""

        # Use the resolver's alias matching logic
        text = normalize(f"{field.question} {field.context}")

        # Check against known aliases (from resolver)
        from apps.forms.resolver import ALIASES, _matches

        best_match = None
        best_score = 0

        for profile_key, aliases in ALIASES.items():
            for alias in aliases:
                if _matches(text, alias):
                    # Score based on alias specificity
                    score = len(alias.split()) * 10  # Longer aliases = more specific
                    if score > best_score:
                        best_score = score
                        best_match = profile_key

        if best_match:
            subcategory = self._profile_key_to_subcategory(best_match)
            if subcategory:
                category = self._subcategory_to_category(subcategory)
                confidence = min(0.9, 0.5 + (best_score / 100))
                return category, subcategory, confidence, f"Matched alias: {best_match} (score: {best_score})"

        # Fallback: keyword-based classification
        return self._keyword_classify(text)

    def _profile_key_to_subcategory(self, profile_key: str) -> Optional[QuestionSubcategory]:
        """Map resolver profile key to QuestionSubcategory."""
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
        """Fallback keyword-based classification."""
        text_lower = text.lower()

        # Personal info
        if any(kw in text_lower for kw in ["first name", "given name", "forename"]):
            return QuestionCategory.PERSONAL_INFO, QuestionSubcategory.FIRST_NAME, 0.6, "Keyword: first name"
        if any(kw in text_lower for kw in ["last name", "surname", "family name"]):
            return QuestionCategory.PERSONAL_INFO, QuestionSubcategory.LAST_NAME, 0.6, "Keyword: last name"
        if any(kw in text_lower for kw in ["full name", "complete name", "legal name"]):
            return QuestionCategory.PERSONAL_INFO, QuestionSubcategory.FULL_NAME, 0.6, "Keyword: full name"
        if "middle name" in text_lower:
            return QuestionCategory.PERSONAL_INFO, QuestionSubcategory.MIDDLE_NAME, 0.7, "Keyword: middle name"

        # Contact
        if any(kw in text_lower for kw in ["email", "e-mail", "mail address"]):
            return QuestionCategory.CONTACT, QuestionSubcategory.EMAIL, 0.7, "Keyword: email"
        if any(kw in text_lower for kw in ["phone", "telephone", "mobile", "cell"]):
            return QuestionCategory.CONTACT, QuestionSubcategory.PHONE, 0.6, "Keyword: phone"

        # Location
        if any(kw in text_lower for kw in ["address", "street", "residence"]):
            return QuestionCategory.LOCATION, QuestionSubcategory.CURRENT_ADDRESS, 0.5, "Keyword: address"
        if "city" in text_lower and "company" not in text_lower:
            return QuestionCategory.LOCATION, QuestionSubcategory.CITY, 0.5, "Keyword: city"
        if "state" in text_lower or "province" in text_lower:
            return QuestionCategory.LOCATION, QuestionSubcategory.STATE, 0.5, "Keyword: state/province"
        if "country" in text_lower and "citizenship" not in text_lower:
            return QuestionCategory.LOCATION, QuestionSubcategory.COUNTRY, 0.5, "Keyword: country"
        if any(kw in text_lower for kw in ["zip", "postal", "pincode"]):
            return QuestionCategory.LOCATION, QuestionSubcategory.POSTAL_CODE, 0.6, "Keyword: postal code"
        if "relocate" in text_lower:
            return QuestionCategory.LOCATION, QuestionSubcategory.WILLING_TO_RELOCATE, 0.6, "Keyword: relocate"

        # Work authorization
        if any(kw in text_lower for kw in ["authorized to work", "work authorization", "right to work", "eligible to work"]):
            return QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.WORK_AUTHORIZED, 0.7, "Keyword: work authorization"
        if any(kw in text_lower for kw in ["sponsor", "visa sponsorship", "h1b", "work visa"]):
            return QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.SPONSORSHIP_REQUIRED, 0.7, "Keyword: sponsorship"
        if "citizen" in text_lower or "nationality" in text_lower:
            return QuestionCategory.WORK_AUTHORIZATION, QuestionSubcategory.CITIZENSHIP, 0.6, "Keyword: citizenship"

        # Experience
        if any(kw in text_lower for kw in ["years of experience", "experience in years", "total experience"]):
            return QuestionCategory.EXPERIENCE, QuestionSubcategory.TOTAL_EXPERIENCE_YEARS, 0.7, "Keyword: total experience"
        if "experience with" in text_lower or "years using" in text_lower:
            return QuestionCategory.EXPERIENCE, QuestionSubcategory.SKILL_EXPERIENCE_YEARS, 0.6, "Keyword: skill experience"
        if "management experience" in text_lower or "people management" in text_lower:
            return QuestionCategory.EXPERIENCE, QuestionSubcategory.MANAGEMENT_EXPERIENCE, 0.6, "Keyword: management experience"
        if "current company" in text_lower or "present employer" in text_lower:
            return QuestionCategory.EXPERIENCE, QuestionSubcategory.CURRENT_COMPANY, 0.6, "Keyword: current company"
        if "current title" in text_lower or "current role" in text_lower:
            return QuestionCategory.EXPERIENCE, QuestionSubcategory.CURRENT_TITLE, 0.6, "Keyword: current title"

        # Education
        if any(kw in text_lower for kw in ["degree", "qualification", "education level"]):
            return QuestionCategory.EDUCATION, QuestionSubcategory.HIGHEST_DEGREE, 0.6, "Keyword: degree"
        if any(kw in text_lower for kw in ["university", "college", "institution", "school name"]):
            return QuestionCategory.EDUCATION, QuestionSubcategory.UNIVERSITY, 0.6, "Keyword: university"
        if any(kw in text_lower for kw in ["major", "field of study", "specialization"]):
            return QuestionCategory.EDUCATION, QuestionSubcategory.DEGREE_FIELD, 0.6, "Keyword: major"
        if "graduation" in text_lower:
            return QuestionCategory.EDUCATION, QuestionSubcategory.GRADUATION_YEAR, 0.6, "Keyword: graduation"
        if "gpa" in text_lower or "grade point" in text_lower:
            return QuestionCategory.EDUCATION, QuestionSubcategory.GPA, 0.7, "Keyword: GPA"

        # Skills
        if any(kw in text_lower for kw in ["skill", "technology", "tech stack", "programming", "tools"]):
            return QuestionCategory.SKILLS, QuestionSubcategory.TECHNICAL_SKILLS, 0.5, "Keyword: skills"
        if "primary skill" in text_lower or "main skill" in text_lower:
            return QuestionCategory.SKILLS, QuestionSubcategory.PRIMARY_SKILLS, 0.6, "Keyword: primary skill"

        # Compensation
        if any(kw in text_lower for kw in ["current salary", "current compensation", "current ctc", "present salary"]):
            return QuestionCategory.COMPENSATION, QuestionSubcategory.CURRENT_SALARY, 0.7, "Keyword: current salary"
        if any(kw in text_lower for kw in ["expected salary", "desired salary", "salary expectation", "expected ctc"]):
            return QuestionCategory.COMPENSATION, QuestionSubcategory.EXPECTED_SALARY, 0.7, "Keyword: expected salary"

        # Availability
        if any(kw in text_lower for kw in ["notice period", "notice duration", "days notice"]):
            return QuestionCategory.AVAILABILITY, QuestionSubcategory.NOTICE_PERIOD_DAYS, 0.6, "Keyword: notice period"
        if "serving notice" in text_lower:
            return QuestionCategory.AVAILABILITY, QuestionSubcategory.SERVING_NOTICE, 0.7, "Keyword: serving notice"
        if any(kw in text_lower for kw in ["available to start", "start date", "joining date", "availability date"]):
            return QuestionCategory.AVAILABILITY, QuestionSubcategory.AVAILABILITY_DATE, 0.6, "Keyword: availability"
        if "shift" in text_lower:
            return QuestionCategory.AVAILABILITY, QuestionSubcategory.SHIFT_PREFERENCE, 0.5, "Keyword: shift"
        if "travel" in text_lower:
            return QuestionCategory.AVAILABILITY, QuestionSubcategory.WILLING_TO_TRAVEL, 0.5, "Keyword: travel"

        # Preferences
        if any(kw in text_lower for kw in ["remote", "work from home", "work remotely"]):
            return QuestionCategory.PREFERENCES, QuestionSubcategory.REMOTE_WORK, 0.6, "Keyword: remote work"
        if any(kw in text_lower for kw in ["employment type", "job type", "position type", "role type"]):
            return QuestionCategory.PREFERENCES, QuestionSubcategory.ROLE_TYPE, 0.5, "Keyword: role type"
        if "referral" in text_lower or "hear about" in text_lower:
            return QuestionCategory.PREFERENCES, QuestionSubcategory.REFERRAL_SOURCE, 0.6, "Keyword: referral"

        # Motivation
        if any(kw in text_lower for kw in ["why this role", "why this company", "why join", "interest in", "motivation"]):
            return QuestionCategory.MOTIVATION, QuestionSubcategory.REASON_FOR_APPLYING, 0.6, "Keyword: motivation"

        # Documents
        if any(kw in text_lower for kw in ["resume", "cv", "curriculum vitae"]):
            return QuestionCategory.DOCUMENTS, QuestionSubcategory.RESUME, 0.8, "Keyword: resume"
        if "cover letter" in text_lower:
            return QuestionCategory.DOCUMENTS, QuestionSubcategory.COVER_LETTER, 0.8, "Keyword: cover letter"

        # References
        if "reference" in text_lower:
            if "name" in text_lower:
                return QuestionCategory.REFERENCES, QuestionSubcategory.REFERENCE_NAME, 0.6, "Keyword: reference name"
            if "email" in text_lower:
                return QuestionCategory.REFERENCES, QuestionSubcategory.REFERENCE_EMAIL, 0.6, "Keyword: reference email"
            if "phone" in text_lower:
                return QuestionCategory.REFERENCES, QuestionSubcategory.REFERENCE_PHONE, 0.6, "Keyword: reference phone"

        # EEO
        if any(kw in text_lower for kw in ["gender", "sex"]):
            return QuestionCategory.EEO, QuestionSubcategory.EEO_GENDER, 0.5, "Keyword: gender"
        if any(kw in text_lower for kw in ["race", "ethnicity", "ethnic"]):
            return QuestionCategory.EEO, QuestionSubcategory.EEO_RACE, 0.5, "Keyword: race/ethnicity"
        if "veteran" in text_lower:
            return QuestionCategory.EEO, QuestionSubcategory.EEO_VETERAN, 0.6, "Keyword: veteran"
        if any(kw in text_lower for kw in ["disability", "disabled"]):
            return QuestionCategory.EEO, QuestionSubcategory.EEO_DISABILITY, 0.6, "Keyword: disability"

        return QuestionCategory.OTHER, QuestionSubcategory.OTHER, 0.1, "No match found"

    def _determine_criticality(
        self,
        field: FormField,
        subcategory: QuestionSubcategory,
    ) -> QuestionCriticality:
        """Determine question criticality."""

        # Knockout questions - wrong answer = rejection
        knockout_subcategories = {
            QuestionSubcategory.WORK_AUTHORIZED,
            QuestionSubcategory.SPONSORSHIP_REQUIRED,
            QuestionSubcategory.CITIZENSHIP,
            QuestionSubcategory.KNOCKOUT_QUESTION,
            QuestionSubcategory.ELIGIBILITY_CONFIRMATION,
        }

        if subcategory in knockout_subcategories:
            return QuestionCriticality.KNOCKOUT

        # Required fields
        if field.required:
            return QuestionCriticality.REQUIRED

        # Demographic questions
        if subcategory in {
            QuestionSubcategory.GENDER,
            QuestionSubcategory.DATE_OF_BIRTH,
            QuestionSubcategory.PRONOUNS,
            QuestionSubcategory.VETERAN_STATUS,
            QuestionSubcategory.DISABILITY_STATUS,
            QuestionSubcategory.ETHNICITY,
            QuestionSubcategory.EEO_GENDER,
            QuestionSubcategory.EEO_RACE,
            QuestionSubcategory.EEO_VETERAN,
            QuestionSubcategory.EEO_DISABILITY,
        }:
            return QuestionCriticality.DEMOGRAPHIC

        # Important fields (affect decision strongly)
        important_subcategories = {
            QuestionSubcategory.TOTAL_EXPERIENCE_YEARS,
            QuestionSubcategory.EXPECTED_SALARY,
            QuestionSubcategory.NOTICE_PERIOD_DAYS,
            QuestionSubcategory.AVAILABILITY_DATE,
            QuestionSubcategory.HIGHEST_DEGREE,
            QuestionSubcategory.RESUME,
        }

        if subcategory in important_subcategories:
            return QuestionCriticality.IMPORTANT

        # Optional
        return QuestionCriticality.OPTIONAL

    def _get_profile_mapping(
        self,
        subcategory: QuestionSubcategory,
        field: FormField,
    ) -> tuple[str, float]:
        """Get profile key mapping for a question."""
        mapping = self._profile_mappings.get(subcategory)
        if mapping:
            return mapping.primary_profile_key, 0.9

        # Try to infer from canonical question
        canonical = canonicalize(field.question)
        from apps.forms.resolver import ALIASES, _matches

        for profile_key, aliases in ALIASES.items():
            for alias in aliases:
                if _matches(canonical, alias):
                    return profile_key, 0.7

        return "", 0.0

    def _convert_options(self, options: list[FormOption]) -> list[QuestionOption]:
        """Convert FormOptions to QuestionOptions."""
        result = []
        for opt in options:
            # Check if it's a decline-to-answer option
            is_decline = any(
                kw in opt.label.lower()
                for kw in ["decline", "prefer not", "do not wish", "choose not", "i decline"]
            )

            result.append(QuestionOption(
                value=opt.value,
                label=opt.label,
                is_decline_option=is_decline,
            ))
        return result

    def _identify_knockout_values(
        self,
        field: FormField,
        subcategory: QuestionSubcategory,
    ) -> list[str]:
        """Identify values that would cause rejection."""
        knockout_values = []

        # For sponsorship required: "yes" is knockout if candidate doesn't need it
        if subcategory == QuestionSubcategory.SPONSORSHIP_REQUIRED:
            knockout_values.append("yes")
            knockout_values.append("true")

        # For work authorized: "no" is knockout
        if subcategory == QuestionSubcategory.WORK_AUTHORIZED:
            knockout_values.append("no")
            knockout_values.append("false")

        # For citizenship required: "no" is knockout
        if subcategory == QuestionSubcategory.CITIZENSHIP:
            # Would need to check what citizenship is required
            pass

        # Check options for explicit knockout markers
        for opt in field.options:
            label_lower = opt.label.lower()
            if any(kw in label_lower for kw in ["no", "not", "don't", "do not", "never"]):
                # Could be a knockout value depending on question
                pass

        return knockout_values

    def _build_validation_rules(self, field: FormField) -> dict[str, Any]:
        """Build validation rules for the question."""
        rules = {}

        if field.kind.value in ("select", "radio", "combobox"):
            rules["allowed_values"] = [opt.value for opt in field.options if opt.value]
            rules["allowed_labels"] = [opt.label for opt in field.options if opt.label]

        if field.kind == FieldKind.EMAIL:
            rules["format"] = "email"
        elif field.kind == FieldKind.PHONE:
            rules["format"] = "phone"
        elif field.kind == FieldKind.URL:
            rules["format"] = "url"
        elif field.kind == FieldKind.NUMBER:
            rules["type"] = "number"
        elif field.kind == FieldKind.DATE:
            rules["format"] = "date"

        if field.required:
            rules["required"] = True

        return rules

    def _generate_question_id(self, field: FormField) -> str:
        """Generate a stable question ID."""
        raw = f"{field.kind.value}|{canonicalize(field.question)}|{field.name}|{field.element_id}"
        return hashlib.sha1(raw.encode()).hexdigest()[:16]

    def _generate_form_id(self, snapshot: FormSnapshot) -> str:
        """Generate a stable form ID from snapshot."""
        raw = f"{snapshot.signature}|{len(snapshot.fields)}"
        return hashlib.sha1(raw.encode()).hexdigest()[:16]


def extract_questions_from_page(
    page: Page,
    form_id: str = "",
    page_url: str = "",
) -> ExtractionResult:
    """Convenience function to extract questions from a page."""
    extractor = QuestionExtractor()
    return extractor.extract_from_page(page, form_id, page_url)
