"""Question Normalizer - normalizes and enriches extracted questions.

Takes raw extracted questions and normalizes them for consistent
classification, deduplication, and profile mapping.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from apps.application_intelligence.questions.schemas import (
    ExtractedQuestion,
    QuestionSet,
    QuestionCategory,
    QuestionSubcategory,
    AnswerType,
    QuestionCriticality,
    QuestionOption,
    DEFAULT_PROFILE_MAPPINGS,
)
from apps.forms.normalizer import canonicalize, normalize


@dataclass
class NormalizationResult:
    """Result of question normalization."""
    question_set: QuestionSet
    warnings: list[str]
    normalization_notes: list[str]


class QuestionNormalizer:
    """Normalizes and enriches extracted questions."""

    def __init__(self):
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self._profile_mappings = DEFAULT_PROFILE_MAPPINGS.copy()

    def normalize(self, question_set: QuestionSet) -> NormalizationResult:
        """Normalize a question set."""
        self.warnings = []
        self.notes = []

        normalized_questions = []
        seen_canonical = {}

        for question in question_set.questions:
            try:
                norm_question = self._normalize_question(question)

                # Deduplicate by canonical question
                canonical = norm_question.canonical_question
                if canonical in seen_canonical:
                    # Merge with existing
                    existing = seen_canonical[canonical]
                    self._merge_questions(existing, norm_question)
                    self.notes.append(f"Merged duplicate question: {canonical[:50]}")
                else:
                    seen_canonical[canonical] = norm_question
                    normalized_questions.append(norm_question)

            except Exception as e:
                self.warnings.append(f"Failed to normalize question {question.question_id}: {e}")
                normalized_questions.append(question)  # Keep original

        # Update question set
        normalized_set = QuestionSet(
            form_id=question_set.form_id,
            page_url=question_set.page_url,
            questions=normalized_questions,
            total_questions=len(normalized_questions),
            required_count=sum(1 for q in normalized_questions if q.required),
            knockout_count=sum(1 for q in normalized_questions if q.criticality == QuestionCriticality.KNOCKOUT),
            classified_count=sum(1 for q in normalized_questions if q.subcategory != QuestionSubcategory.OTHER),
            ambiguous_count=sum(1 for q in normalized_questions if q.classification_confidence < 0.6),
        )

        return NormalizationResult(
            question_set=normalized_set,
            warnings=self.warnings,
            normalization_notes=self.notes,
        )

    def _normalize_question(self, question: ExtractedQuestion) -> ExtractedQuestion:
        """Normalize a single question."""

        # Clean question text
        cleaned_text = self._clean_question_text(question.question_text)
        cleaned_context = self._clean_question_text(question.context)
        cleaned_canonical = canonicalize(cleaned_text)

        # Normalize options
        normalized_options = self._normalize_options(question.options)

        # Re-classify with cleaned text (might improve confidence)
        if question.classification_method == "deterministic" and question.classification_confidence < 0.7:
            category, subcategory, confidence, reasoning = self._reclassify(cleaned_text, cleaned_context)
            if confidence > question.classification_confidence:
                question.category = category
                question.subcategory = subcategory
                question.classification_confidence = confidence
                question.classification_reasoning = reasoning

        # Update profile key if classification changed
        if question.subcategory != QuestionSubcategory.OTHER:
            profile_key, profile_conf = self._get_profile_mapping(question.subcategory, question)
            if profile_conf > question.profile_key_confidence:
                question.profile_key = profile_key
                question.profile_key_confidence = profile_conf

        # Normalize answer type based on field kind and options
        answer_type = self._normalize_answer_type(question)

        # Build validation rules
        validation_rules = self._build_validation_rules(question, normalized_options)

        # Create normalized question
        normalized = ExtractedQuestion(
            question_id=question.question_id,
            source_field_id=question.source_field_id,
            question_text=cleaned_text,
            canonical_question=cleaned_canonical,
            context=cleaned_context,
            field_kind=question.field_kind,
            answer_type=answer_type,
            required=question.required,
            options=normalized_options,
            category=question.category,
            subcategory=question.subcategory,
            criticality=question.criticality,
            classification_confidence=question.classification_confidence,
            classification_method=question.classification_method,
            classification_reasoning=question.classification_reasoning,
            alternative_classifications=question.alternative_classifications,
            profile_key=question.profile_key,
            profile_key_confidence=question.profile_key_confidence,
            source=question.source,
            page_url=question.page_url,
            extracted_at=question.extracted_at,
            dom_index=question.dom_index,
            group_id=question.group_id,
            validation_rules=validation_rules,
            knockout_values=question.knockout_values,
        )

        return normalized

    def _clean_question_text(self, text: str) -> str:
        """Clean and normalize question text."""
        if not text:
            return ""

        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)

        # Remove trailing asterisks (required markers)
        text = re.sub(r"\s*\*+\s*$", "", text)

        # Remove leading/trailing punctuation
        text = text.strip(" :?*")

        # Normalize common patterns
        text = re.sub(r"\b(please\s+)?(enter|provide|specify|indicate)\b", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\b(your|the)\b", "", text, flags=re.IGNORECASE)

        # Clean up multiple spaces
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def _normalize_options(self, options: list[QuestionOption]) -> list[QuestionOption]:
        """Normalize and deduplicate options."""
        if not options:
            return []

        seen = set()
        normalized = []

        for opt in options:
            # Clean label and value
            label = self._clean_option_label(opt.label)
            value = self._clean_option_value(opt.value)

            # Create dedup key
            key = (label.lower(), value.lower())
            if key in seen:
                continue
            seen.add(key)

            # Check for decline option
            is_decline = any(
                kw in label.lower()
                for kw in ["decline", "prefer not", "do not wish", "choose not", "i decline"]
            )

            normalized.append(QuestionOption(
                value=value,
                label=label,
                is_decline_option=is_decline,
                is_correct_knockout=opt.is_correct_knockout,
            ))

        return normalized

    def _clean_option_label(self, label: str) -> str:
        """Clean option label."""
        if not label:
            return ""
        label = re.sub(r"\s+", " ", label).strip()
        # Remove parenthetical explanations for cleaner labels
        label = re.sub(r"\s*\([^)]*\)\s*$", "", label)
        return label

    def _clean_option_value(self, value: str) -> str:
        """Clean option value."""
        if not value:
            return ""
        return re.sub(r"\s+", " ", value).strip()

    def _normalize_answer_type(self, question: ExtractedQuestion) -> AnswerType:
        """Normalize answer type based on field kind and options."""

        # If field kind is explicit, use it
        kind_mapping = {
            "text": AnswerType.TEXT,
            "textarea": AnswerType.TEXTAREA,
            "email": AnswerType.EMAIL,
            "phone": AnswerType.PHONE,
            "number": AnswerType.NUMBER,
            "date": AnswerType.DATE,
            "url": AnswerType.URL,
            "select": AnswerType.SELECT,
            "combobox": AnswerType.SELECT,
            "radio": AnswerType.RADIO,
            "checkbox": AnswerType.CHECKBOX,
            "file": AnswerType.FILE,
        }

        if question.field_kind in kind_mapping:
            return kind_mapping[question.field_kind]

        # Infer from options
        if question.options:
            if len(question.options) == 2:
                # Binary choice - could be boolean
                labels = [opt.label.lower() for opt in question.options]
                if set(labels) <= {"yes", "no"} or set(labels) <= {"true", "false"}:
                    return AnswerType.BOOLEAN
            return AnswerType.SELECT if question.field_kind in ("select", "combobox") else AnswerType.RADIO

        # Infer from question text
        canonical = question.canonical_question.lower()
        if any(kw in canonical for kw in ["yes", "no", "true", "false", "agree", "disagree"]):
            return AnswerType.BOOLEAN
        if any(kw in canonical for kw in ["email"]):
            return AnswerType.EMAIL
        if any(kw in canonical for kw in ["phone", "mobile", "telephone"]):
            return AnswerType.PHONE
        if any(kw in canonical for kw in ["year", "number of", "how many", "count"]):
            return AnswerType.NUMBER
        if any(kw in canonical for kw in ["date", "when", "start"]):
            return AnswerType.DATE

        return AnswerType.TEXT

    def _build_validation_rules(
        self,
        question: ExtractedQuestion,
        options: list[QuestionOption],
    ) -> dict[str, Any]:
        """Build comprehensive validation rules."""
        rules = dict(question.validation_rules) if question.validation_rules else {}

        # Add option constraints
        if options:
            rules["allowed_values"] = [opt.value for opt in options if opt.value]
            rules["allowed_labels"] = [opt.label for opt in options if opt.label]

            # Check for decline option
            decline_options = [opt for opt in options if opt.is_decline_option]
            if decline_options:
                rules["has_decline_option"] = True
                rules["decline_values"] = [opt.value for opt in decline_options]

        # Add format rules based on answer type
        if question.answer_type == AnswerType.EMAIL:
            rules["format"] = "email"
            rules["pattern"] = r"^[^@]+@[^@]+\.[^@]+$"
        elif question.answer_type == AnswerType.PHONE:
            rules["format"] = "phone"
        elif question.answer_type == AnswerType.URL:
            rules["format"] = "url"
        elif question.answer_type == AnswerType.NUMBER:
            rules["type"] = "number"
        elif question.answer_type == AnswerType.INTEGER:
            rules["type"] = "integer"
        elif question.answer_type == AnswerType.DATE:
            rules["format"] = "date"
        elif question.answer_type == AnswerType.CURRENCY:
            rules["type"] = "currency"

        # Required field
        if question.required:
            rules["required"] = True

        # Knockout values
        if question.knockout_values:
            rules["knockout_values"] = question.knockout_values

        # Profile mapping
        if question.profile_key:
            rules["profile_key"] = question.profile_key

        return rules

    def _reclassify(
        self,
        cleaned_text: str,
        cleaned_context: str,
    ) -> tuple[QuestionCategory, QuestionSubcategory, float, str]:
        """Re-classify question with cleaned text."""
        from apps.forms.resolver import ALIASES, _matches

        text = f"{cleaned_text} {cleaned_context}"
        normalized_text = normalize(text)

        best_match = None
        best_score = 0

        for profile_key, aliases in ALIASES.items():
            for alias in aliases:
                if _matches(normalized_text, alias):
                    score = len(alias.split()) * 10
                    if score > best_score:
                        best_score = score
                        best_match = profile_key

        if best_match:
            from apps.application_intelligence.questions.extractor import QuestionExtractor
            extractor = QuestionExtractor()
            subcategory = extractor._profile_key_to_subcategory(best_match)
            if subcategory:
                category = extractor._subcategory_to_category(subcategory)
                confidence = min(0.9, 0.5 + (best_score / 100))
                return category, subcategory, confidence, f"Reclassified: {best_match} (score: {best_score})"

        # Return original classification
        return QuestionCategory.OTHER, QuestionSubcategory.OTHER, 0.1, "No reclassification match"

    def _get_profile_mapping(
        self,
        subcategory: QuestionSubcategory,
        question: ExtractedQuestion,
    ) -> tuple[str, float]:
        """Get profile key mapping."""
        mapping = self._profile_mappings.get(subcategory)
        if mapping:
            return mapping.primary_profile_key, 0.9

        # Fallback to canonical question matching
        from apps.forms.resolver import ALIASES, _matches
        canonical = question.canonical_question

        for profile_key, aliases in ALIASES.items():
            for alias in aliases:
                if _matches(canonical, alias):
                    return profile_key, 0.7

        return "", 0.0

    def _merge_questions(self, existing: ExtractedQuestion, new: ExtractedQuestion) -> None:
        """Merge two questions with same canonical form."""
        # Keep the one with higher confidence
        if new.classification_confidence > existing.classification_confidence:
            existing.category = new.category
            existing.subcategory = new.subcategory
            existing.classification_confidence = new.classification_confidence
            existing.classification_reasoning = new.classification_reasoning

        # Merge options (union)
        existing_labels = {opt.label for opt in existing.options}
        for opt in new.options:
            if opt.label not in existing_labels:
                existing.options.append(opt)
                existing_labels.add(opt.label)

        # Merge validation rules
        for key, value in new.validation_rules.items():
            if key not in existing.validation_rules:
                existing.validation_rules[key] = value

        # Required is OR
        existing.required = existing.required or new.required

        # Criticality: take the higher one
        criticality_order = {
            QuestionCriticality.UNKNOWN: 0,
            QuestionCriticality.OPTIONAL: 1,
            QuestionCriticality.DEMOGRAPHIC: 2,
            QuestionCriticality.IMPORTANT: 3,
            QuestionCriticality.REQUIRED: 4,
            QuestionCriticality.KNOCKOUT: 5,
        }

        if criticality_order.get(new.criticality, 0) > criticality_order.get(existing.criticality, 0):
            existing.criticality = new.criticality
            existing.knockout_values = list(set(existing.knockout_values + new.knockout_values))


def normalize_question_set(question_set: QuestionSet) -> NormalizationResult:
    """Convenience function to normalize a question set."""
    normalizer = QuestionNormalizer()
    return normalizer.normalize(question_set)
