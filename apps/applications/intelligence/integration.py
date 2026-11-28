"""Application Intelligence Integration - ties JD and Question intelligence into the application workflow.

This module provides the main integration point for the Application Intelligence Engine,
connecting it with the existing DeterministicApplicationAgent workflow.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional, TYPE_CHECKING
from playwright.sync_api import Page

if TYPE_CHECKING:
    pass

# Lazy imports to avoid circular dependencies
def _get_job_intelligence():
    from apps.application_intelligence.context import (
        JDExporter,
        JobNormalizer,
        JobClassifier,
        JobContext,
        ExtractionResult as ContextExtractionResult,
        NormalizationResult as ContextNormalizationResult,
        ClassificationResult as ContextClassificationResult,
        extract_job_context,
        normalize_job_context,
        classify_job,
    )
    return {
        'JDExporter': JDExporter,
        'JobNormalizer': JobNormalizer,
        'JobClassifier': JobClassifier,
        'JobContext': JobContext,
        'ContextExtractionResult': ContextExtractionResult,
        'ContextNormalizationResult': ContextNormalizationResult,
        'ContextClassificationResult': ContextClassificationResult,
        'extract_job_context': extract_job_context,
        'normalize_job_context': normalize_job_context,
        'classify_job': classify_job,
    }

def _get_question_intelligence():
    from apps.application_intelligence.questions import (
        QuestionExtractor,
        QuestionNormalizer,
        QuestionClassifier,
        QuestionSet,
        ExtractionResult as QuestionExtractionResult,
        NormalizationResult as QuestionNormalizationResult,
        ClassificationResult as QuestionClassificationResult,
        extract_questions_from_page,
        normalize_question_set,
        classify_question_set,
    )
    from apps.application_intelligence.questions.schemas import ExtractedQuestion, QuestionCategory, QuestionSubcategory
    return {
        'QuestionExtractor': QuestionExtractor,
        'QuestionNormalizer': QuestionNormalizer,
        'QuestionClassifier': QuestionClassifier,
        'QuestionSet': QuestionSet,
        'QuestionExtractionResult': QuestionExtractionResult,
        'QuestionNormalizationResult': QuestionNormalizationResult,
        'QuestionClassificationResult': QuestionClassificationResult,
        'extract_questions_from_page': extract_questions_from_page,
        'normalize_question_set': normalize_question_set,
        'classify_question_set': classify_question_set,
        'ExtractedQuestion': ExtractedQuestion,
        'QuestionCategory': QuestionCategory,
        'QuestionSubcategory': QuestionSubcategory,
    }

def _get_job_classification():
    from apps.application_intelligence.context.schemas import JobClassification
    return JobClassification

def _get_candidate_intelligence():
    from apps.candidate_intelligence.orchestrator import CandidateIntelligenceOrchestrator
    from apps.candidate_intelligence.answering.schemas import GeneratedAnswer, AnswerStrategy
    return {
        'CandidateIntelligenceOrchestrator': CandidateIntelligenceOrchestrator,
        'GeneratedAnswer': GeneratedAnswer,
        'AnswerStrategy': AnswerStrategy,
    }

logger = logging.getLogger(__name__)


# ============================================================
# Typed Integration Contracts
# ============================================================

@dataclass
class FormDetectionInput:
    """Typed input for form detection - replaces ad-hoc arguments."""
    application_id: str
    job_context: Any  # JobContext
    page: Page
    form_snapshot: Any  # FormSnapshot
    form_step: int
    step_count: int
    review_state: bool
    submit_state: bool
    frame: Any = None  # Optional iframe


@dataclass
class FormDetectionOutput:
    """Typed output for form detection - replaces dict return."""
    scanner_hints: Any = None  # ScannerHints
    resolver_hints: Any = None  # ResolverHints
    workflow_hints: Any = None  # WorkflowHints
    question_set: Any = None  # QuestionSet
    extraction_warnings: list[str] = field(default_factory=list)
    schema_version: str = "1.0"


@dataclass
class CandidateAnswerInput:
    """Input for candidate answer generation."""
    question: Any  # ExtractedQuestion
    job_context: Any  # JobContext
    candidate_orchestrator: Any  # CandidateIntelligenceOrchestrator


@dataclass
class ValidatedAnswer:
    """Validated answer ready for form filling."""
    question_id: str
    answer_text: str
    answer_value: Any
    selected_options: list[str]
    answer_strategy: str
    evidence_ids: list[str]
    confidence: float
    validation_status: str
    requires_human_review: bool
    review_reason: str = ""
    schema_version: str = "1.0"


def extract_job_description_from_page(page: Page) -> dict[str, Any]:
    """
    Extract job description and metadata from a job page.

    Returns dict with: title, company, location, description, raw_text, url, extracted_at
    Supports multiple ATS layouts (LinkedIn, Greenhouse, Lever, etc.)
    """
    result = {
        "title": "",
        "company": "",
        "location": "",
        "description": "",
        "raw_text": "",
        "url": page.url,
        "extracted_at": datetime.utcnow().isoformat(),
        "source_selectors": [],
        "warnings": [],
    }

    try:
        # Try LinkedIn-specific selectors first
        jd_data = _extract_linkedin_jd(page)
        if jd_data.get("description"):
            result.update(jd_data)
            result["source_selectors"].append("linkedin")
            return result
    except Exception as e:
        logger.debug(f"LinkedIn JD extraction failed: {e}")

    try:
        # Try Greenhouse iframe
        jd_data = _extract_greenhouse_jd(page)
        if jd_data.get("description"):
            result.update(jd_data)
            result["source_selectors"].append("greenhouse")
            return result
    except Exception as e:
        logger.debug(f"Greenhouse JD extraction failed: {e}")

    try:
        # Try Lever
        jd_data = _extract_lever_jd(page)
        if jd_data.get("description"):
            result.update(jd_data)
            result["source_selectors"].append("lever")
            return result
    except Exception as e:
        logger.debug(f"Lever JD extraction failed: {e}")

    # Fallback: generic extraction from main content areas
    try:
        jd_data = _extract_generic_jd(page)
        if jd_data.get("description"):
            result.update(jd_data)
            result["source_selectors"].append("generic")
            return result
    except Exception as e:
        logger.debug(f"Generic JD extraction failed: {e}")

    result["warnings"].append("No job description extracted from any known layout")
    return result


def _extract_linkedin_jd(page: Page) -> dict[str, Any]:
    """Extract JD from LinkedIn job page."""
    data = {}

    # Title
    title_selectors = [
        "h1.top-card-layout__title",
        "h1.job-title",
        "h1[data-test-job-title]",
        ".job-details-jobs-unified-top-card__job-title h1",
        "h1.jobs-unified-top-card__job-title",
    ]
    for sel in title_selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["title"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    # Company
    company_selectors = [
        "a.topcard__org-name-link",
        ".job-details-jobs-unified-top-card__company-name a",
        "[data-test-company-name]",
        ".jobs-unified-top-card__company-name a",
    ]
    for sel in company_selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["company"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    # Location
    location_selectors = [
        ".topcard__flavor--bullet",
        ".job-details-jobs-unified-top-card__primary-description-container span",
        "[data-test-location]",
        ".jobs-unified-top-card__bullet",
    ]
    for sel in location_selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                text = el.inner_text(timeout=1000).strip()
                if text and not text.lower().startswith(("full-time", "part-time", "contract", "intern")):
                    data["location"] = text
                    break
        except Exception:
            continue

    # Description - LinkedIn loads this dynamically
    desc_selectors = [
        "#job-details",
        ".jobs-description__content",
        ".job-details-jobs-unified-top-card__description",
        "[data-test-job-description]",
        ".jobs-box__html-content",
    ]
    for sel in desc_selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                # Wait a bit for content to load
                page.wait_for_timeout(500)
                data["description"] = el.inner_text(timeout=2000).strip()
                break
        except Exception:
            continue

    # If no description found, try the main content area
    if not data.get("description"):
        try:
            main = page.locator("main, [role='main'], .jobs-search-results").first
            if main.count() > 0:
                data["description"] = main.inner_text(timeout=2000).strip()
        except Exception:
            pass

    # Build raw text combining all fields
    parts = []
    if data.get("title"): parts.append(f"Title: {data['title']}")
    if data.get("company"): parts.append(f"Company: {data['company']}")
    if data.get("location"): parts.append(f"Location: {data['location']}")
    if data.get("description"): parts.append(f"Description: {data['description']}")
    data["raw_text"] = "\n\n".join(parts)

    return data


def _extract_greenhouse_jd(page: Page) -> dict[str, Any]:
    """Extract JD from Greenhouse-hosted job page (often in iframe)."""
    data = {}

    # Check if we're in a Greenhouse iframe
    frames = page.frames
    gh_frame = None
    for frame in frames:
        url = frame.url or ""
        if "greenhouse.io" in url or "grnh.se" in url:
            gh_frame = frame
            break

    target = gh_frame or page

    # Title
    for sel in ["h1#job-title", "h1.app-title", ".job-title", "h1"]:
        try:
            el = target.locator(sel).first
            if el.count() > 0:
                data["title"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    # Company
    for sel in [".company-name", "#company_name", "[data-company]"]:
        try:
            el = target.locator(sel).first
            if el.count() > 0:
                data["company"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    # Location
    for sel in [".location", "#location", "[data-location]"]:
        try:
            el = target.locator(sel).first
            if el.count() > 0:
                data["location"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    # Description
    for sel in ["#job-description", ".job-description", ".content", "#content"]:
        try:
            el = target.locator(sel).first
            if el.count() > 0:
                data["description"] = el.inner_text(timeout=2000).strip()
                break
        except Exception:
            continue

    parts = []
    if data.get("title"): parts.append(f"Title: {data['title']}")
    if data.get("company"): parts.append(f"Company: {data['company']}")
    if data.get("location"): parts.append(f"Location: {data['location']}")
    if data.get("description"): parts.append(f"Description: {data['description']}")
    data["raw_text"] = "\n\n".join(parts)

    return data


def _extract_lever_jd(page: Page) -> dict[str, Any]:
    """Extract JD from Lever-hosted job page."""
    data = {}

    for sel in ["h1.posting-headline", "h2.posting-headline", "h1"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["title"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    for sel in [".posting-company", ".company"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["company"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    for sel in [".posting-categories .location", ".location"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["location"] = el.inner_text(timeout=1000).strip()
                break
        except Exception:
            continue

    for sel in [".posting-description", ".description", "#content"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                data["description"] = el.inner_text(timeout=2000).strip()
                break
        except Exception:
            continue

    parts = []
    if data.get("title"): parts.append(f"Title: {data['title']}")
    if data.get("company"): parts.append(f"Company: {data['company']}")
    if data.get("location"): parts.append(f"Location: {data['location']}")
    if data.get("description"): parts.append(f"Description: {data['description']}")
    data["raw_text"] = "\n\n".join(parts)

    return data


def _extract_generic_jd(page: Page) -> dict[str, Any]:
    """Generic JD extraction fallback."""
    data = {}

    # Try common title selectors
    for sel in ["h1", "h2.job-title", ".job-title", "[data-testid='job-title']"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                text = el.inner_text(timeout=1000).strip()
                if len(text) > 3 and len(text) < 200:
                    data["title"] = text
                    break
        except Exception:
            continue

    # Try common description areas
    for sel in [
        "[data-testid='job-description']", ".job-description",
        "#job-description", ".description", ".content",
        "main", "[role='main']", "article"
    ]:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                text = el.inner_text(timeout=2000).strip()
                if len(text) > 100:
                    data["description"] = text
                    break
        except Exception:
            continue

    parts = []
    if data.get("title"): parts.append(f"Title: {data['title']}")
    if data.get("company"): parts.append(f"Company: {data['company']}")
    if data.get("location"): parts.append(f"Location: {data['location']}")
    if data.get("description"): parts.append(f"Description: {data['description']}")
    data["raw_text"] = "\n\n".join(parts)

    return data


def classify_questions_with_job_context(
    question_set: Any,
    job_context: Any,
    ollama_model: str = "qwen3.5:9b",
    ollama_base_url: str = "http://127.0.0.1:11434",
    enable_llm: bool = False,
) -> Any:
    """Classify questions using JobContext for context-aware classification."""
    from apps.application_intelligence.questions import QuestionClassifier

    classifier = QuestionClassifier(
        ollama_model=ollama_model,
        ollama_base_url=ollama_base_url,
        enable_llm=enable_llm,
    )

    # ExtractedQuestion is a strict pydantic model with no job_context
    # field, and the classifier never read one; assigning it raised and
    # aborted the whole question-intelligence step on every form.
    return classifier.classify(question_set)


@dataclass
class ApplicationIntelligenceContext:
    """Runtime context for an application with intelligence data."""

    # Job identification
    job_id: str
    company: str
    role_category: Optional[str] = None

    # Job Intelligence
    job_context: Optional[Any] = None  # JobContext
    job_classification: Optional[Any] = None  # JobClassification
    jd_extraction_result: Optional[Any] = None
    jd_normalization_result: Optional[Any] = None
    job_classification_result: Optional[Any] = None

    # Question Intelligence
    question_set: Optional[Any] = None  # QuestionSet (accumulated across steps)
    question_extraction_result: Optional[Any] = None
    question_normalization_result: Optional[Any] = None
    question_classification_result: Optional[Any] = None

    # Candidate Intelligence
    candidate_orchestrator: Optional[Any] = None  # CandidateIntelligenceOrchestrator
    generated_answers: dict[str, Any] = field(default_factory=dict)  # question_id -> ValidatedAnswer
    answer_validation_results: dict[str, Any] = field(default_factory=dict)

    # Form fingerprint for deduplication
    current_fingerprint: Optional[str] = None

    # Metadata
    job_description_text: str = ""
    job_url: str = ""
    extracted_at: Optional[str] = None

    # Page reference (set by workflow)
    page: Optional[Page] = None

    # Multi-step form tracking
    form_steps_scanned: int = 0
    step_question_map: dict[int, list[str]] = field(default_factory=dict)  # step -> question_ids


class ApplicationIntelligenceEngine:
    """Main engine for Application Intelligence - orchestrates JD and Question intelligence."""

    def __init__(
        self,
        ollama_model: str = "qwen3.5:9b",
        ollama_base_url: str = "http://127.0.0.1:11434",
        ollama_timeout: float = 120.0,
        enable_llm: bool = False,
        confidence_threshold: float = 0.6,
    ):
        # Lazy load components to avoid circular imports
        job_intel = _get_job_intelligence()
        question_intel = _get_question_intelligence()
        candidate_intel = _get_candidate_intelligence()

        # Job Intelligence components
        self.jd_extractor = job_intel['JDExporter'](
            ollama_model=ollama_model,
            ollama_base_url=ollama_base_url,
            ollama_timeout=ollama_timeout,
            enable_llm=enable_llm,
        )
        self.job_normalizer = job_intel['JobNormalizer']()
        self.job_classifier = job_intel['JobClassifier']()

        # Question Intelligence components
        self.question_extractor = question_intel['QuestionExtractor']()
        self.question_normalizer = question_intel['QuestionNormalizer']()
        self.question_classifier = question_intel['QuestionClassifier'](
            ollama_model=ollama_model,
            ollama_base_url=ollama_base_url,
            ollama_timeout=ollama_timeout,
            enable_llm=enable_llm,
            confidence_threshold=confidence_threshold,
        )

        # Candidate Intelligence
        self.candidate_orchestrator_factory = candidate_intel['CandidateIntelligenceOrchestrator']

        self.enabled = True
        self.enable_llm = enable_llm
        self.ollama_model = ollama_model
        self.confidence_threshold = confidence_threshold

    def start_application(
        self,
        job_id: str,
        company: str,
        role_category: Optional[str] = None,
    ) -> ApplicationIntelligenceContext:
        """Initialize intelligence context for a new application."""
        ctx = ApplicationIntelligenceContext(
            job_id=job_id,
            company=company,
            role_category=role_category,
        )
        # Initialize candidate orchestrator
        try:
            ctx.candidate_orchestrator = self.candidate_orchestrator_factory(
                enable_llm=self.enable_llm
            )
            logger.info(f"CandidateIntelligenceOrchestrator initialized for {job_id}")
        except Exception as e:
            logger.error(f"Failed to initialize CandidateIntelligenceOrchestrator: {e}")
        return ctx

    def on_job_opened(self, ctx: ApplicationIntelligenceContext) -> None:
        """Called when job page is opened - extract and classify JD."""
        if not self.enabled or not ctx.page:
            logger.warning(f"Cannot extract JD: page not available for {ctx.job_id}")
            return

        try:
            logger.info(f"Starting job intelligence for {ctx.job_id}")

            # Extract job description from page using real extraction
            jd_data = extract_job_description_from_page(ctx.page)
            ctx.job_description_text = jd_data.get("raw_text", "")
            ctx.job_url = jd_data.get("url", ctx.page.url)
            ctx.extracted_at = jd_data.get("extracted_at")

            # Update context with extracted metadata
            if jd_data.get("title"):
                ctx.job_context = ctx.job_context or _get_job_intelligence()['JobContext']()
                ctx.job_context.title = jd_data["title"]
            if jd_data.get("company"):
                ctx.company = jd_data["company"]

            if ctx.job_description_text:
                # Extract structured job context
                extraction_result = self.jd_extractor.extract(
                    raw_text=ctx.job_description_text,
                    source_url=ctx.job_url,
                    job_id=ctx.job_id,
                    title=jd_data.get("title", ""),
                    company_name=jd_data.get("company", ctx.company),
                )
                ctx.jd_extraction_result = extraction_result

                # Normalize
                normalization_result = self.job_normalizer.normalize(
                    extraction_result.job_context,
                    extraction_result.evidence_bundles,
                )
                ctx.jd_normalization_result = normalization_result
                ctx.job_context = normalization_result.job_context

                # Classify job (WITHOUT candidate profile - pure job classification)
                classification_result = self.job_classifier.classify(ctx.job_context)
                ctx.job_classification_result = classification_result
                ctx.job_classification = classification_result.classification

                logger.info(
                    f"Job intelligence complete: family={ctx.job_context.job_family.value}, "
                    f"seniority={ctx.job_context.seniority.value}, "
                    f"work_mode={ctx.job_context.work_mode.value}, "
                    f"location={ctx.job_context.location.city}, {ctx.job_context.location.country}"
                )
            else:
                logger.warning(f"No job description found for {ctx.job_id}")
                if jd_data.get("warnings"):
                    for w in jd_data["warnings"]:
                        logger.warning(f"  JD extraction warning: {w}")

        except Exception as e:
            logger.error(f"Job intelligence failed for {ctx.job_id}: {e}")

    def on_easy_apply_detected(self, ctx: ApplicationIntelligenceContext) -> None:
        """Called when Easy Apply dialog is detected."""
        if not self.enabled:
            return
        logger.info(f"Easy Apply detected for {ctx.job_id}")

    def on_form_detected(
        self,
        ctx: ApplicationIntelligenceContext,
        form_snapshot: Any,
        step_count: int = 1,
        has_review: bool = False,
        has_submit: bool = False,
        frame: Any = None,
    ) -> FormDetectionOutput:
        """Called when form is detected - extract and classify questions.

        This is the main integration point called from _handle_form.
        Returns typed FormDetectionOutput with hints for the form engine.
        """
        if not self.enabled:
            return FormDetectionOutput()

        try:
            logger.info(f"Extracting questions for {ctx.job_id} (step {ctx.form_steps_scanned + 1})")

            # Use the frame if provided (for iframe-hosted forms), otherwise main page
            target_page = frame if frame else ctx.page
            if not target_page:
                logger.error("No page/frame available for question extraction")
                return FormDetectionOutput()

            # Extract questions from current form step
            extraction_result = self.question_extractor.extract_from_page(
                target_page,
                form_id=ctx.job_id,
                page_url=ctx.job_url,
            )

            # Track step info
            step_num = ctx.form_steps_scanned + 1
            ctx.form_steps_scanned = step_num
            question_ids = [q.question_id for q in extraction_result.question_set.questions]
            ctx.step_question_map[step_num] = question_ids

            # Merge with existing question set (multi-step accumulation)
            if ctx.question_set is None:
                ctx.question_set = extraction_result.question_set
                ctx.question_extraction_result = extraction_result
            else:
                ctx.question_set = self._merge_question_sets(
                    ctx.question_set,
                    extraction_result.question_set
                )
                # Keep latest extraction result
                ctx.question_extraction_result = extraction_result

            # Normalize questions (deduplicate, clean)
            normalization_result = self.question_normalizer.normalize(ctx.question_set)
            ctx.question_normalization_result = normalization_result
            ctx.question_set = normalization_result.question_set

            # Classify questions WITH job context for context-aware classification
            classification_result = classify_questions_with_job_context(
                ctx.question_set,
                ctx.job_context,
                ollama_model=self.ollama_model,
                ollama_base_url="http://127.0.0.1:11434",
                enable_llm=self.enable_llm,
            )
            ctx.question_classification_result = classification_result
            ctx.question_set = classification_result.question_set

            # Generate hints for form engine
            hints = self._generate_form_hints(ctx.question_set)

            # Convert to adaptive hints format expected by form engine
            from apps.applications.intelligence.adaptive_hints import ScannerHints, ResolverHints
            scanner_hints = ScannerHints(
                expected_categories=[q.category.value for q in ctx.question_set.questions],
                confidence=0.8,
            )
            resolver_hints = ResolverHints(
                field_hints=hints.get("profile_mappings", {}),
                confidence=0.8,
            )

            logger.info(
                f"Question intelligence complete (step {step_num}): "
                f"{len(question_ids)} new questions, "
                f"{ctx.question_set.total_questions} total, "
                f"{ctx.question_set.classified_count} classified, "
                f"{ctx.question_set.knockout_count} knockout"
            )

            return FormDetectionOutput(
                scanner_hints=scanner_hints,
                resolver_hints=resolver_hints,
                question_set=ctx.question_set,
                extraction_warnings=extraction_result.warnings if hasattr(extraction_result, 'warnings') else [],
                schema_version="1.0",
            )

        except Exception as e:
            logger.error(f"Question intelligence failed for {ctx.job_id}: {e}")
            return FormDetectionOutput(extraction_warnings=[str(e)])

    def _merge_question_sets(self, existing: Any, new: Any) -> Any:
        """Merge two question sets, deduplicating by semantic identity."""
        from apps.application_intelligence.questions.schemas import QuestionSet

        # Build map of existing questions by canonical form
        existing_map = {q.canonical_question: q for q in existing.questions}
        merged_questions = list(existing.questions)

        for new_q in new.questions:
            canonical = new_q.canonical_question
            if canonical in existing_map:
                # Merge DOM metadata - keep both source references
                existing_q = existing_map[canonical]
                # Track that this question appears on multiple steps
                if not hasattr(existing_q, 'source_steps'):
                    existing_q.source_steps = [existing_q.dom_index]  # approximate
                existing_q.source_steps.append(new_q.dom_index)
                # Keep higher confidence classification
                if new_q.classification_confidence > existing_q.classification_confidence:
                    existing_q.category = new_q.category
                    existing_q.subcategory = new_q.subcategory
                    existing_q.classification_confidence = new_q.classification_confidence
                    existing_q.classification_method = new_q.classification_method
                    existing_q.classification_reasoning = new_q.classification_reasoning
            else:
                merged_questions.append(new_q)

        return QuestionSet(
            form_id=existing.form_id,
            page_url=existing.page_url,
            questions=merged_questions,
            total_questions=len(merged_questions),
            required_count=sum(1 for q in merged_questions if q.required),
            knockout_count=sum(1 for q in merged_questions if q.criticality.value == "knockout"),
            classified_count=sum(1 for q in merged_questions if q.subcategory.value != "other"),
            ambiguous_count=sum(1 for q in merged_questions if q.classification_confidence < 0.6),
        )

    def generate_candidate_answers(
        self,
        ctx: ApplicationIntelligenceContext,
    ) -> dict[str, ValidatedAnswer]:
        """Generate validated answers for all classified questions using Candidate Intelligence.

        This should be called AFTER question classification and BEFORE form filling.
        """
        if not self.enabled or not ctx.question_set or not ctx.candidate_orchestrator:
            logger.warning("Cannot generate answers: missing question set or candidate orchestrator")
            return {}

        if not ctx.job_context:
            logger.warning("No job context available for answer generation")
            return {}

        answers = {}

        for question in ctx.question_set.questions:
            try:
                # Skip if already answered
                if question.question_id in ctx.generated_answers:
                    continue

                # Generate answer using candidate intelligence
                answer = ctx.candidate_orchestrator.generate_answer(
                    question_id=question.question_id,
                    canonical_question_id=question.canonical_question,
                    question_text=question.question_text,
                    question_category=question.category.value,
                    question_subcategory=question.subcategory.value,
                    answer_type=question.answer_type,
                    required=question.required,
                    options=[opt.value for opt in question.options],
                    max_length=None,
                    job_context=ctx.job_context,
                )

                # Convert to ValidatedAnswer
                validated = ValidatedAnswer(
                    question_id=question.question_id,
                    answer_text=answer.answer_text,
                    answer_value=answer.answer_value,
                    selected_options=answer.selected_options,
                    answer_strategy=answer.answer_strategy.value,
                    evidence_ids=answer.evidence_ids,
                    confidence=answer.confidence,
                    validation_status=answer.validation_status.value,
                    requires_human_review=answer.requires_human_review,
                    review_reason=answer.review_reason or "",
                )

                answers[question.question_id] = validated
                ctx.generated_answers[question.question_id] = validated
                ctx.answer_validation_results[question.question_id] = {
                    "status": validated.validation_status,
                    "strategy": validated.answer_strategy,
                    "confidence": validated.confidence,
                    "evidence_ids": validated.evidence_ids,
                    "requires_review": validated.requires_human_review,
                }

                logger.debug(
                    f"Generated answer for {question.question_id}: "
                    f"strategy={validated.answer_strategy}, "
                    f"status={validated.validation_status}, "
                    f"confidence={validated.confidence:.2f}"
                )

            except Exception as e:
                logger.error(f"Answer generation failed for {question.question_id}: {e}")
                # Create blocked answer
                blocked = ValidatedAnswer(
                    question_id=question.question_id,
                    answer_text="",
                    answer_value=None,
                    selected_options=[],
                    answer_strategy="ERROR",
                    evidence_ids=[],
                    confidence=0.0,
                    validation_status="BLOCKED",
                    requires_human_review=True,
                    review_reason=f"Generation error: {e}",
                )
                answers[question.question_id] = blocked
                ctx.generated_answers[question.question_id] = blocked

        return answers

    def map_answers_to_form_controls(
        self,
        ctx: ApplicationIntelligenceContext,
        form_snapshot: Any,
    ) -> tuple[dict[str, Any], list[str]]:
        """Map validated answers to exact DOM controls.

        Returns (resolver_hints_dict, warnings)
        """
        if not ctx.generated_answers:
            return {}, ["No generated answers to map"]

        resolver_hints = {}
        warnings = []

        # Build field_id -> question mapping
        field_to_question = {}
        for field in form_snapshot.fields:
            # Try to match by question text
            for q in ctx.question_set.questions:
                if self._questions_match(field.question, q.question_text):
                    field_to_question[field.field_id] = q
                    break

        for field_id, question in field_to_question.items():
            if question.question_id not in ctx.generated_answers:
                warnings.append(f"No answer for question {question.question_id} mapped to field {field_id}")
                continue

            answer = ctx.generated_answers[question.question_id]

            # Validate answer against field options
            if question.answer_type in ("SELECT", "RADIO", "CHECKBOX", "COMBOBOX"):
                field_options = [opt.value for opt in field.options] if field.options else []
                invalid_opts = [opt for opt in answer.selected_options if opt not in field_options]
                if invalid_opts:
                    warnings.append(f"Answer options {invalid_opts} not in field options {field_options} for {field_id}")
                    answer.validation_status = "BLOCKED"
                    answer.requires_human_review = True
                    answer.review_reason = f"Selected option(s) not available: {invalid_opts}"
                    continue

            # Build resolver hint
            resolver_hints[field_id] = {
                "answer_text": answer.answer_text,
                "answer_value": answer.answer_value,
                "selected_options": answer.selected_options,
                "confidence": answer.confidence,
                "validation_status": answer.validation_status,
                "evidence_ids": answer.evidence_ids,
                "question_id": question.question_id,
                "subcategory": question.subcategory.value,
            }

        return resolver_hints, warnings

    def _questions_match(self, text1: str, text2: str) -> bool:
        """Check if two question texts match semantically."""
        from apps.forms.normalizer import canonicalize
        return canonicalize(text1) == canonicalize(text2)

    def on_form_processing(self, ctx: ApplicationIntelligenceContext) -> None:
        """Called during form processing - can provide dynamic hints."""
        if not self.enabled or not ctx.question_set:
            return
        logger.debug(f"Form processing for {ctx.job_id} with {len(ctx.question_set.questions)} questions")

    def on_blocked(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        """Called when application is blocked (auth, security, unavailable)."""
        if not self.enabled:
            return
        logger.warning(f"Application blocked for {ctx.job_id}: {reason}")

    def on_needs_review(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        """Called when human review is needed."""
        if not self.enabled:
            return
        logger.info(f"Human review needed for {ctx.job_id}: {reason}")

    def on_review(self, ctx: ApplicationIntelligenceContext) -> None:
        """Called when review page is reached."""
        if not self.enabled:
            return
        logger.info(f"Review page reached for {ctx.job_id}")

    def on_next_transition(self, ctx: ApplicationIntelligenceContext, success: bool) -> None:
        """Called after Next button click."""
        if not self.enabled:
            return
        logger.debug(f"Next transition for {ctx.job_id}: success={success}")

    def record_outcome(
        self,
        ctx: ApplicationIntelligenceContext,
        result: Any,
        snapshot: Any = None,
        transition_results: list = None,
    ) -> None:
        """Record application outcome for learning."""
        if not self.enabled:
            return

        note = getattr(result, 'note', '') or getattr(result, 'message', '') or str(result)
        status = getattr(result, 'status', 'unknown')

        logger.info(
            f"Application outcome for {ctx.job_id}: {status} - {note}"
        )
        # Could persist to DB for learning

    def on_form_processing(self, ctx: ApplicationIntelligenceContext) -> None:
        """Called during form processing - can provide dynamic hints."""
        if not self.enabled or not ctx.question_set:
            return
        logger.debug(f"Form processing for {ctx.job_id} with {len(ctx.question_set.questions)} questions")

    def on_blocked(self, ctx: ApplicationIntelligenceContext, reason: str) -> None:
        """Called when application is blocked (auth, security, unavailable)."""
        if not self.enabled:
            return
        logger.warning(f"Application blocked for {ctx.job_id}: {reason}")

    def record_outcome(
        self,
        ctx: ApplicationIntelligenceContext,
        result: Any,
        snapshot: Any = None,
        transition_results: list = None,
    ) -> None:
        """Record application outcome for learning."""
        if not self.enabled:
            return

        note = getattr(result, 'note', '') or getattr(result, 'message', '') or str(result)
        status = getattr(result, 'status', 'unknown')

        logger.info(
            f"Application outcome for {ctx.job_id}: {status} - {note}"
        )
        # Could persist to DB for learning

    def _extract_job_description(self, ctx: ApplicationIntelligenceContext) -> str:
        """Extract job description from the current page."""
        # This would be called with a page object
        # For now, return empty - the actual extraction happens in the workflow
        return ctx.job_description_text

    def _generate_form_hints(self, question_set: Any) -> dict[str, Any]:
        """Generate hints for the form engine based on classified questions."""
        hints = {
            "knockout_questions": [],
            "required_questions": [],
            "profile_mappings": {},
            "criticality_map": {},
        }

        for q in question_set.questions:
            if getattr(q, 'criticality', None) == "knockout":
                hints["knockout_questions"].append({
                    "question_id": q.question_id,
                    "subcategory": q.subcategory.value if hasattr(q.subcategory, 'value') else str(q.subcategory),
                    "knockout_values": q.knockout_values,
                })

            if q.required:
                hints["required_questions"].append({
                    "question_id": q.question_id,
                    "subcategory": q.subcategory.value if hasattr(q.subcategory, 'value') else str(q.subcategory),
                })

            if q.profile_key:
                hints["profile_mappings"][q.question_id] = {
                    "profile_key": q.profile_key,
                    "confidence": q.profile_key_confidence,
                    "transformer": self._get_transformer(q.subcategory),
                }

            hints["criticality_map"][q.question_id] = q.criticality.value if hasattr(q.criticality, 'value') else str(q.criticality)

        return hints

    def _get_transformer(self, subcategory: Any) -> str:
        """Get transformer name for a subcategory."""
        subcat_value = subcategory.value if hasattr(subcategory, 'value') else str(subcategory)
        transformers = {
            "full_name": "combine_first_last",
            "work_authorized": "bool_to_yes_no",
            "sponsorship_required": "bool_to_yes_no",
            "serving_notice": "bool_to_yes_no",
            "willing_to_relocate": "bool_to_yes_no",
            "remote_work": "bool_to_yes_no",
            "skill_experience_years": "skill_specific_years",
            "availability": "availability_date",
        }
        return transformers.get(subcat_value, "")


# Global engine instance (lazy initialization)
_engine: Optional[ApplicationIntelligenceEngine] = None


def get_application_intelligence(
    ollama_model: str = "qwen3.5:9b",
    ollama_base_url: str = "http://127.0.0.1:11434",
    ollama_timeout: float = 120.0,
    enable_llm: bool = False,
    confidence_threshold: float = 0.6,
) -> ApplicationIntelligenceEngine:
    """Get or create the global Application Intelligence Engine."""
    global _engine
    if _engine is None:
        _engine = ApplicationIntelligenceEngine(
            ollama_model=ollama_model,
            ollama_base_url=ollama_base_url,
            ollama_timeout=ollama_timeout,
            enable_llm=enable_llm,
            confidence_threshold=confidence_threshold,
        )
    return _engine


def reset_application_intelligence() -> None:
    """Reset the global engine (for testing)."""
    global _engine
    _engine = None


# Backward compatibility alias
ApplicationIntelligence = ApplicationIntelligenceEngine


# ============================================================
# Helper functions for workflow integration
# ============================================================

def extract_job_intelligence(
    jd_text: str,
    job_id: str,
    job_url: str = "",
    title: str = "",
    company_name: str = "",
    enable_llm: bool = False,
) -> tuple[Any, Any]:
    """Convenience function to extract and classify job intelligence."""
    engine = get_application_intelligence(enable_llm=enable_llm)

    # Extract
    extraction_result = engine.jd_extractor.extract(
        raw_text=jd_text,
        source_url=job_url,
        job_id=job_id,
        title=title,
        company_name=company_name,
    )

    # Normalize
    normalization_result = engine.job_normalizer.normalize(
        extraction_result.job_context,
        extraction_result.evidence_bundles,
    )

    # Classify
    classification_result = engine.job_classifier.classify(normalization_result.job_context)

    return normalization_result.job_context, classification_result.classification


def extract_question_intelligence(
    page: Page,
    job_id: str,
    job_url: str = "",
    enable_llm: bool = False,
) -> tuple[Any, dict[str, Any]]:
    """Convenience function to extract and classify question intelligence."""
    engine = get_application_intelligence(enable_llm=enable_llm)

    # Extract
    extraction_result = engine.question_extractor.extract_from_page(
        page,
        form_id=job_id,
        page_url=job_url,
    )

    # Normalize
    normalization_result = engine.question_normalizer.normalize(extraction_result.question_set)

    # Classify
    classification_result = engine.question_classifier.classify(normalization_result.question_set)

    # Generate hints
    hints = engine._generate_form_hints(classification_result.question_set)

    return classification_result.question_set, hints
