"""Question Intelligence Engine - Form question extraction, normalization, and classification."""

from apps.application_intelligence.questions.schemas import (
    ExtractedQuestion,
    QuestionSet,
    QuestionCategory,
    QuestionSubcategory,
    QuestionCriticality,
    AnswerType,
    QuestionSource,
    QuestionOption,
    ProfileMapping,
    DEFAULT_PROFILE_MAPPINGS,
)

from apps.application_intelligence.questions.extractor import (
    QuestionExtractor,
    ExtractionResult,
    extract_questions_from_page,
)

from apps.application_intelligence.questions.normalizer import (
    QuestionNormalizer,
    NormalizationResult,
    normalize_question_set,
)

from apps.application_intelligence.questions.classifier import (
    QuestionClassifier,
    ClassificationResult,
    classify_question_set,
)

__all__ = [
    # Schemas
    "ExtractedQuestion",
    "QuestionSet",
    "QuestionCategory",
    "QuestionSubcategory",
    "QuestionCriticality",
    "AnswerType",
    "QuestionSource",
    "QuestionOption",
    "ProfileMapping",
    "DEFAULT_PROFILE_MAPPINGS",
    # Extractor
    "QuestionExtractor",
    "ExtractionResult",
    "extract_questions_from_page",
    # Normalizer
    "QuestionNormalizer",
    "NormalizationResult",
    "normalize_question_set",
    # Classifier
    "QuestionClassifier",
    "ClassificationResult",
    "classify_question_set",
]