"""Indeed application-surface exploration (read-only dry run).

This module reuses the existing pieces rather than re-implementing them:

* **discovery** — the Indeed board adapter (``IndeedBoard``) produces the
  job listings; nothing here scrapes Indeed a second time.
* **listing observation** — ``apps.jobboards.boards.indeed_surface``
  (``observe_surface``) reports the apply controls, the embedded form
  controls and the iframes of a rendered listing.
* **field inspection** — the shared ``FormScanner``
  (``apps.forms.scanner``) detects fields, their required status, their
  options and their labels.
* **answer resolution** — the shared ``FormResolver``
  (``apps.forms.resolver``) and ``KnowledgeStore``
  (``apps.knowledge.store``) resolve an answer from verified applicant
  data; ``apps.knowledge.question_mapping`` and
  ``apps.knowledge.answering_policy`` classify the question.
* **filling** — the shared ``FormEngine`` (``apps.forms.engine``) applies
  answers to the live DOM. It has no submission path.
* **safety** — ``apps.applications.exploration.safety`` makes submission
  structurally impossible.

Nothing here submits, and nothing here can: see
:mod:`apps.applications.exploration.safety`. Every result carries
``submitted=False`` as an invariant, not as an observation.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from apps.applications.exploration.artifacts import (
    Timeline,
    ensure_job_dir,
    write_json,
    write_jsonl,
)
from apps.applications.exploration.failures import (
    ExplorationFailure,
    classify_exception,
)
from apps.applications.exploration.redact import redact_url, scrub_pii
from apps.applications.exploration.reveal import (
    FINAL_SUBMIT_RE,
    find_apply_trigger,
    find_step_control,
    scroll_probe,
)
from apps.applications.exploration.safety import NoSubmitGuard
from apps.jobboards.boards.indeed import (
    classify_indeed_session,
    detect_application_provider_safe,
    is_external_application_url,
)
from apps.jobboards.boards.indeed_surface import (
    SURFACE_EXTERNAL,
    SURFACE_NATIVE,
    observe_surface,
    sanitize_observation,
)

# ============================================================
# Field classification (§6 of the exploration contract)
# ============================================================

AUTO_ANSWER_CONFIDENT = "AUTO_ANSWER_CONFIDENT"
AUTO_ANSWER_LOW_CONFIDENCE = "AUTO_ANSWER_LOW_CONFIDENCE"
ANSWER_SOURCE_MISSING = "ANSWER_SOURCE_MISSING"
QUESTION_UNMAPPED = "QUESTION_UNMAPPED"
AMBIGUOUS_QUESTION = "AMBIGUOUS_QUESTION"
UNSUPPORTED_FIELD_TYPE = "UNSUPPORTED_FIELD_TYPE"
MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"
OPTIONAL_UNANSWERED = "OPTIONAL_UNANSWERED"
FILE_UPLOAD_REQUIRED = "FILE_UPLOAD_REQUIRED"
CONDITIONAL_FIELD_UNRESOLVED = "CONDITIONAL_FIELD_UNRESOLVED"

FIELD_CLASSIFICATIONS = (
    AUTO_ANSWER_CONFIDENT,
    AUTO_ANSWER_LOW_CONFIDENCE,
    ANSWER_SOURCE_MISSING,
    QUESTION_UNMAPPED,
    AMBIGUOUS_QUESTION,
    UNSUPPORTED_FIELD_TYPE,
    MANUAL_REVIEW_REQUIRED,
    OPTIONAL_UNANSWERED,
    FILE_UPLOAD_REQUIRED,
    CONDITIONAL_FIELD_UNRESOLVED,
)

#: Classifications that block a fully resolved required field.
BLOCKING_CLASSIFICATIONS = frozenset({
    QUESTION_UNMAPPED,
    ANSWER_SOURCE_MISSING,
    AMBIGUOUS_QUESTION,
    MANUAL_REVIEW_REQUIRED,
    UNSUPPORTED_FIELD_TYPE,
})

# ============================================================
# Readiness statuses (§9 of the exploration contract)
# ============================================================

DISCOVERY_FAILED = "DISCOVERY_FAILED"
APPLICATION_INACCESSIBLE = "APPLICATION_INACCESSIBLE"
FORM_NOT_FOUND = "FORM_NOT_FOUND"
SKIPPED_NON_NATIVE_APPLY = "SKIPPED_NON_NATIVE_APPLY"
FORM_PARTIALLY_EXPLORED = "FORM_PARTIALLY_EXPLORED"
BLOCKED_BY_ACCESS_CHALLENGE = "BLOCKED_BY_ACCESS_CHALLENGE"
BLOCKED_BY_UNSUPPORTED_FIELD = "BLOCKED_BY_UNSUPPORTED_FIELD"
BLOCKED_BY_MISSING_ANSWER = "BLOCKED_BY_MISSING_ANSWER"
DRY_RUN_VALIDATION_FAILED = "DRY_RUN_VALIDATION_FAILED"
READY_FOR_MANUAL_REVIEW = "READY_FOR_MANUAL_REVIEW"
READY_FOR_SEPARATE_AUTHORIZED_EXECUTION = (
    "READY_FOR_SEPARATE_AUTHORIZED_EXECUTION"
)
SUBMISSION_NOT_ATTEMPTED = "SUBMISSION_NOT_ATTEMPTED"

READINESS_STATUSES = (
    DISCOVERY_FAILED,
    APPLICATION_INACCESSIBLE,
    FORM_NOT_FOUND,
    SKIPPED_NON_NATIVE_APPLY,
    FORM_PARTIALLY_EXPLORED,
    BLOCKED_BY_ACCESS_CHALLENGE,
    BLOCKED_BY_UNSUPPORTED_FIELD,
    BLOCKED_BY_MISSING_ANSWER,
    DRY_RUN_VALIDATION_FAILED,
    READY_FOR_MANUAL_REVIEW,
    READY_FOR_SEPARATE_AUTHORIZED_EXECUTION,
    SUBMISSION_NOT_ATTEMPTED,
)

#: Control kinds the shared executor cannot fill safely.
UNSUPPORTED_KINDS = frozenset({"unknown"})

#: Answer sources that count as verified applicant data.
VERIFIED_SOURCES = frozenset({
    "profile", "knowledge", "deterministic", "user",
})

#: Host markers that identify an application-flow family. The exploration
#: records the family so an employer-hosted form is never assumed to be
#: an Indeed-native form. The host itself is always recorded as well.
PROVIDER_FAMILIES: tuple[tuple[str, str], ...] = (
    ("smartapply_indeed", "smartapply.indeed.com"),
    ("indeed_native", "indeed.com"),
    ("greenhouse", "greenhouse.io"),
    ("lever", "lever.co"),
    ("ashby", "ashbyhq.com"),
    ("workday", "myworkdayjobs.com"),
    ("taleo", "taleo.net"),
    ("icims", "icims.com"),
    ("successfactors", "successfactors"),
    ("bamboohr", "bamboohr.com"),
    ("jobvite", "jobvite.com"),
    ("smartrecruiters", "smartrecruiters.com"),
    ("recruitee", "recruitee.com"),
    ("personio", "personio"),
    ("teamtailor", "teamtailor.com"),
    ("oracle_recruit", "oraclecloud.com"),
    ("eightfold", "eightfold.ai"),
    ("avature", "avature.net"),
    ("jamie", "jobs.jamie.cc"),
    ("google_forms", "docs.google.com"),
)


#: Markers of a listing or posting that is no longer reachable. These
#: are a *listing* problem, not a form problem, and must not be reported
#: as a missing form.
UNAVAILABLE_MARKERS = (
    "the page you are looking for doesn't exist",
    "page not found",
    "we can't find that page",
    "sorry, we can't find that page",
    "job is no longer available",
    "no longer accepting applications",
    "this job has expired",
    "job has expired",
    "position is no longer available",
    "this position is no longer",
)


def is_unavailable_page(text: str) -> bool:
    """Whether a rendered page says the posting is gone."""
    lowered = (text or "").lower()
    return any(marker in lowered for marker in UNAVAILABLE_MARKERS)


#: Provider "apply mode" controls that open the application form
#: without finalising anything. Workday, for example, opens a
#: "Start Your Application" dialog whose only manual entry point is
#: "Apply Manually".
SAFE_APPLY_MODE_RE = re.compile(
    r"^\s*(apply(\s+manually|\s+now)?|start\s+application|"
    r"begin\s+application|continue\s+to\s+apply)\s*$",
    re.IGNORECASE,
)

#: Apply-mode controls that are **not** safe in a dry run: they upload a
#: document, replay a previous submission, or start an authentication
#: flow. They are never clicked.
UNSAFE_APPLY_MODE_RE = re.compile(
    r"(autofill|upload\s+(your\s+)?resume|use\s+my\s+last\s+application|"
    r"linkedin|sign\s*in|log\s*in|create\s+account|register|"
    r"password|upload\s+file)",
    re.IGNORECASE,
)


def find_safe_apply_mode_control(
    page: Any, *, exclude_texts: set[str] | None = None
) -> dict[str, Any] | None:
    """Find a provider control that opens the application form.

    Only controls that are known to be safe in a dry run are returned:
    the control must match :data:`SAFE_APPLY_MODE_RE` and must not match
    :data:`UNSAFE_APPLY_MODE_RE` (which covers document upload, replay
    of a previous application and authentication flows).

    ``exclude_texts`` holds the labels already clicked, so a reveal
    loop can move on to the *next* control instead of repeating the
    same one.
    """
    candidates = list_safe_apply_mode_controls(page, exclude_texts=exclude_texts)
    return candidates[0] if candidates else None


def list_safe_apply_mode_controls(
    page: Any, *, exclude_texts: set[str] | None = None
) -> list[dict[str, Any]]:
    """Every safe provider control that could open the application form.

    A provider often renders more than one control with the same label
    (a styled button and the link behind it). Only one of them may be
    wired up, so the exploration tries them in turn instead of assuming
    the first match is the live one.
    """
    excluded = {t.strip().lower() for t in (exclude_texts or set())}
    found: list[dict[str, Any]] = []
    try:
        candidates = page.locator(
            "button, a, [role='button'], input[type='submit']"
        )
        count = min(candidates.count(), 60)
    except Exception:
        return found
    for index in range(count):
        try:
            locator = candidates.nth(index)
            if not locator.is_visible():
                continue
            text = (locator.inner_text(timeout=500) or "").strip()
            if not text:
                text = str(
                    locator.get_attribute("aria-label", timeout=500) or ""
                ).strip()
            if not text:
                continue
            if text.strip().lower() in excluded:
                continue
            if UNSAFE_APPLY_MODE_RE.search(text):
                continue
            if SAFE_APPLY_MODE_RE.match(text):
                found.append({"text": text[:120], "locator": locator})
        except Exception:
            continue
    return found


def provider_family(url: str) -> str:
    """Classify the application-flow family of a URL.

    ``employer_hosted_unknown`` means: the application left Indeed and
    the employer runs a form this repository has no adapter for. That is
    a distinct flow family, not an Indeed-native form.
    """
    try:
        from urllib.parse import urlparse

        host = (urlparse(url or "").netloc or "").lower()
    except Exception:
        host = ""
    if not host:
        return "unknown"
    for family, marker in PROVIDER_FAMILIES:
        if host == marker or host.endswith("." + marker) or marker in host:
            return family
    return "employer_hosted_unknown"


@dataclass
class IndeedCandidate:
    """One Indeed job listing to explore."""

    job_id: str
    title: str = ""
    company: str = ""
    url: str = ""
    location: str = ""
    keyword: str = ""
    origin: str = "discovery"
    list_easy_apply: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "title": self.title[:200],
            "company": self.company[:200],
            "url": self.url[:400],
            "location": self.location[:200],
            "keyword": self.keyword[:120],
            "origin": self.origin,
            "list_easy_apply": self.list_easy_apply,
        }


@dataclass
class FieldFinding:
    """One observed field, with its classification and fill outcome."""

    job_id: str
    step: int
    index: int
    field_id: str
    original_label: str
    normalized_label: str
    control_type: str
    required: bool
    visible: bool
    enabled: bool
    placeholder: str = ""
    help_text: str = ""
    options: list[dict[str, Any]] = field(default_factory=list)
    has_value: bool = False
    value_length: int = 0
    ontology_concept: str = ""
    answer_source: list[str] = field(default_factory=list)
    answer_mode: str = ""
    answer: str | None = None
    confidence: float = 0.0
    resolution_source: str = ""
    classification: str = QUESTION_UNMAPPED
    reason: str = ""
    remediation: str = ""
    filled: bool = False
    verified: bool = False
    validation_error: str = ""
    #: The locator of the observed control, used to read the value back.
    #: Not serialised: it is a live-page handle, not evidence.
    locator_spec: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "step": self.step,
            "index": self.index,
            "field_id": self.field_id,
            "original_label": self.original_label[:300],
            "normalized_label": self.normalized_label[:200],
            "control_type": self.control_type,
            "required": self.required,
            "visible": self.visible,
            "enabled": self.enabled,
            "placeholder": self.placeholder[:200],
            "help_text": self.help_text[:200],
            "options": self.options[:40],
            "has_value": self.has_value,
            "value_length": self.value_length,
            "ontology_concept": self.ontology_concept[:120],
            "answer_source": self.answer_source[:12],
            "answer_mode": self.answer_mode,
            # The answer VALUE is never written: only its provenance and
            # length. The audit needs to know that an answer existed, not
            # what the applicant said.
            "answer_present": bool(self.answer),
            "answer_length": len(self.answer or ""),
            "confidence": round(float(self.confidence or 0.0), 3),
            "resolution_source": self.resolution_source,
            "classification": self.classification,
            "reason": self.reason[:300],
            "remediation": self.remediation[:300],
            "filled": self.filled,
            "verified": self.verified,
            "validation_error": self.validation_error[:200],
        }


@dataclass
class StepRecord:
    """One explored application step."""

    step: int
    url: str
    provider: str
    fields_detected: int = 0
    required_count: int = 0
    unresolved_questions: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    action_attempted: str = ""
    next_step_loaded: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "url": self.url[:400],
            "provider": self.provider,
            "fields_detected": self.fields_detected,
            "required_count": self.required_count,
            "unresolved_questions": self.unresolved_questions[:30],
            "validation_errors": self.validation_errors[:30],
            "action_attempted": self.action_attempted[:120],
            "next_step_loaded": self.next_step_loaded,
            "note": self.note[:300],
        }


@dataclass
class IndeedJobResult:
    """The outcome of exploring one job listing."""

    run_id: str
    job_id: str
    title: str = ""
    company: str = ""
    listing_url: str = ""
    application_url: str = ""
    provider: str = "unknown"
    provider_family: str = "unknown"
    apply_surface: str = "unknown"
    status: str = SUBMISSION_NOT_ATTEMPTED
    failure_class: str = ExplorationFailure.OK.value
    failure_detail: str = ""
    steps_explored: int = 0
    fields_detected: int = 0
    required_detected: int = 0
    fields_mapped: int = 0
    fields_filled: int = 0
    fields_verified: int = 0
    unresolved_required: int = 0
    validation_errors: int = 0
    uploads_required: int = 0
    uploads_available: int = 0
    readiness_score: float = 0.0
    readiness_conditions: dict[str, bool] = field(default_factory=dict)
    timings_ms: dict[str, int] = field(default_factory=dict)
    browser_errors: list[dict[str, Any]] = field(default_factory=list)
    guard_evidence: dict[str, Any] = field(default_factory=dict)
    redirect_chain: list[str] = field(default_factory=list)
    iframes: list[dict[str, str]] = field(default_factory=list)
    steps: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)
    artifact_dir: str = ""
    submitted: bool = False
    submission_note: str = "no application submission was attempted"

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "job_id": self.job_id,
            "title": self.title[:200],
            "company": self.company[:200],
            "listing_url": self.listing_url[:400],
            "application_url": self.application_url[:400],
            "provider": self.provider,
            "provider_family": self.provider_family,
            "apply_surface": self.apply_surface,
            "status": self.status,
            "failure_class": self.failure_class,
            "failure_detail": self.failure_detail[:400],
            "steps_explored": self.steps_explored,
            "fields_detected": self.fields_detected,
            "required_detected": self.required_detected,
            "fields_mapped": self.fields_mapped,
            "fields_filled": self.fields_filled,
            "fields_verified": self.fields_verified,
            "unresolved_required": self.unresolved_required,
            "validation_errors": self.validation_errors,
            "uploads_required": self.uploads_required,
            "uploads_available": self.uploads_available,
            "readiness_score": round(self.readiness_score, 3),
            "readiness_conditions": self.readiness_conditions,
            "timings_ms": self.timings_ms,
            "browser_errors": self.browser_errors[:50],
            "guard_evidence": self.guard_evidence,
            "redirect_chain": self.redirect_chain[:20],
            "iframes": self.iframes[:20],
            "steps": self.steps,
            "artifact_dir": self.artifact_dir,
            "submitted": self.submitted,
            "submission_note": self.submission_note,
        }


# ============================================================
# The explorer
# ============================================================


class IndeedExplorer:
    """Instrumented, read-only exploration of Indeed application flows.

    The explorer never submits. Every click goes through the
    :class:`~apps.applications.exploration.safety.NoSubmitGuard`, and
    the transport guard aborts every non-idempotent request, so no
    applicant data can leave the browser.
    """

    def __init__(
        self,
        *,
        profile: dict[str, Any],
        knowledge_path: str = "config/knowledge.json",
        max_steps: int = 4,
        navigation_timeout_ms: int = 45_000,
        max_passes: int = 2,
    ) -> None:
        self.profile = profile or {}
        self.knowledge_path = knowledge_path
        self.max_steps = max(1, max_steps)
        self.navigation_timeout_ms = navigation_timeout_ms
        self.max_passes = max_passes
        self._resolver = None
        self._knowledge = None
        self._engine = None
        #: The page the exploration is currently on (the listing page
        #: until Apply is clicked; the application page afterwards).
        self._active: Any = None

    # -- lazily built shared components --------------------------------

    def _knowledge_store(self):
        if self._knowledge is None:
            from apps.knowledge.store import KnowledgeStore

            self._knowledge = KnowledgeStore(path=self.knowledge_path)
        return self._knowledge

    def _form_resolver(self):
        if self._resolver is None:
            from apps.forms.resolver import FormResolver

            self._resolver = FormResolver(
                profile=self.profile,
                knowledge=self._knowledge_store(),
            )
        return self._resolver

    def _form_engine(self):
        if self._engine is None:
            from apps.forms.engine import FormEngine

            self._engine = FormEngine(
                profile=self.profile,
                knowledge_path=self.knowledge_path,
                max_passes=self.max_passes,
            )
        return self._engine

    # -- public ---------------------------------------------------------

    def explore(
        self,
        *,
        page: Any,
        candidate: IndeedCandidate,
        run_id: str,
        artifacts_root: Path,
        guard: NoSubmitGuard | None = None,
    ) -> IndeedJobResult:
        """Explore one listing. Never raises: a failure is recorded."""
        started = time.monotonic()
        guard = guard or NoSubmitGuard()
        result = IndeedJobResult(
            run_id=run_id,
            job_id=candidate.job_id,
            title=candidate.title,
            company=candidate.company,
            listing_url=redact_url(candidate.url)[:400],
        )
        job_dir = ensure_job_dir(
            artifacts_root, "indeed", _safe_int(candidate.job_id)
        )
        result.artifact_dir = str(job_dir)
        self._active = page
        timeline = Timeline()
        timeline.log("EXPLORATION_STARTED", result.listing_url[:200])

        try:
            self._explore_inner(
                page=page,
                candidate=candidate,
                result=result,
                timeline=timeline,
                job_dir=job_dir,
                guard=guard,
            )
        except Exception as exc:  # never propagate: record and continue
            result.failure_class = classify_exception(exc).value
            result.failure_detail = f"{type(exc).__name__}: {exc}"[:400]
            timeline.log(result.failure_class, result.failure_detail)
            if result.status == SUBMISSION_NOT_ATTEMPTED:
                result.status = APPLICATION_INACCESSIBLE
        finally:
            result.timings_ms["total_ms"] = int(
                (time.monotonic() - started) * 1000
            )
            # Invariant: exploration never submits.
            result.submitted = False
            result.submission_note = "no application submission was attempted"
            guard.collect_page_evidence(page)
            result.guard_evidence = guard.evidence()
            try:
                self._capture(self._active or page, job_dir, "02_final")
            except Exception:
                pass
            self._write_artifacts(result, timeline, job_dir, guard)
        return result

    # -- stages ----------------------------------------------------------

    def _explore_inner(
        self,
        *,
        page: Any,
        candidate: IndeedCandidate,
        result: IndeedJobResult,
        timeline: Timeline,
        job_dir: Path,
        guard: NoSubmitGuard,
    ) -> None:
        # -- 1. Navigate to the listing --------------------------------
        navigation = self._navigate(page, candidate.url)
        result.timings_ms["navigation_ms"] = navigation["elapsed_ms"]
        result.redirect_chain = navigation["redirect_chain"]
        if not navigation["ok"]:
            result.failure_class = ExplorationFailure.NAVIGATION_FAILED.value
            result.failure_detail = navigation["error"]
            result.status = APPLICATION_INACCESSIBLE
            timeline.log("NAVIGATION_FAILED", navigation["error"][:200])
            return

        # -- 2. Classify the session ------------------------------------
        session = classify_indeed_session(
            navigation["url"], navigation["body"], has_content=False
        )
        if session.is_checkpoint or session.is_access_denied:
            # The site's own protection decides whether the request is
            # allowed; the agent never influences that. It may however
            # clear on its own, so the page is given a bounded amount of
            # time to settle before the job is recorded as blocked.
            waited = self._await_usable_session(page)
            if waited is not None:
                session = waited
                navigation["body"] = _body_text(page)
        timeline.log(
            "SESSION_CLASSIFIED", f"{session.state}: {session.reason[:80]}"
        )
        if session.is_checkpoint or session.is_access_denied:
            result.failure_class = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
            result.failure_detail = (
                f"access challenge on the listing ({session.state}: "
                f"{session.reason}); no interaction attempted"
            )
            result.status = BLOCKED_BY_ACCESS_CHALLENGE
            timeline.log("CHALLENGE_RECORDED", result.failure_detail[:200])
            return
        if session.requires_manual_login:
            result.failure_class = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
            result.failure_detail = "the listing requires a signed-in session"
            result.status = APPLICATION_INACCESSIBLE
            return

        # A posting that is gone is a listing problem, not a form problem.
        if is_unavailable_page(navigation["body"]):
            result.failure_class = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
            result.failure_detail = (
                "the posting is no longer available (the employer page "
                "reports it as gone)"
            )
            result.status = APPLICATION_INACCESSIBLE
            timeline.log("LISTING_UNAVAILABLE", result.failure_detail[:200])
            return

        # -- 3. Observe the listing surface (read-only) ----------------
        observation = observe_surface(
            page, job_id=candidate.job_id, requested_url=candidate.url
        )
        result.apply_surface = observation.apply_surface
        result.provider = observation.apply_target_host or "indeed"
        result.iframes = list(observation.iframes or [])
        timeline.log(
            "SURFACE_OBSERVED",
            f"surface={observation.apply_surface} "
            f"apply_controls={len(observation.apply_controls)} "
            f"form_controls={len(observation.form_controls)} "
            f"iframes={len(observation.iframes)}",
        )
        write_json(job_dir / "surface.json", sanitize_observation(observation))

        # -- 3b. Smart Apply eligibility gate ----------------------------
        # Do not activate Apply for external or ambiguous application
        # routes. The listing has been observed and saved, but no apply
        # control has been clicked.
        if observation.apply_surface != SURFACE_NATIVE:
            if observation.apply_surface == SURFACE_EXTERNAL:
                reason = (
                    "excluded from Smart Apply: listing points to an "
                    "external company-site/ATS application"
                )
            else:
                reason = (
                    "held out of Smart Apply: native Indeed application "
                    "route could not be positively identified"
                )

            result.status = SKIPPED_NON_NATIVE_APPLY
            result.failure_class = ExplorationFailure.OK.value
            result.failure_detail = (
                f"{reason} (apply_surface={observation.apply_surface})"
            )
            timeline.log(
                "SMART_APPLY_FILTERED",
                result.failure_detail[:200],
            )
            return

        # -- 4. Locate the apply control --------------------------------
        control, control_label = self._find_apply_control(page, observation)
        if control is None:
            result.failure_class = ExplorationFailure.FORM_NOT_FOUND.value
            result.failure_detail = (
                "no apply control found on the listing "
                f"(surface={observation.apply_surface})"
            )
            result.status = FORM_NOT_FOUND
            timeline.log(
                "APPLY_CONTROL_NOT_FOUND", result.failure_detail[:200]
            )
            return

        # -- 5. Open the application surface (guarded click) -------------
        active, opened_new, click_record = self._open_application(
            page, control, guard
        )
        result.application_url = redact_url(_safe_url(active))[:400]
        timeline.log(
            "APPLY_CLICKED",
            f"label={control_label[:60]!r} "
            f"clicked={click_record.get('clicked')} "
            f"new_page={opened_new} refused={click_record.get('refused')} "
            f"reason={str(click_record.get('reason'))[:80]}",
        )
        if click_record.get("refused"):
            result.failure_class = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
            result.failure_detail = (
                "the apply control was refused by the safety guard: "
                f"{click_record.get('reason')}"
            )
            result.status = FORM_NOT_FOUND
            return
        if not click_record.get("clicked"):
            result.failure_class = ExplorationFailure.NAVIGATION_FAILED.value
            result.failure_detail = (
                "the apply control could not be activated: "
                f"{click_record.get('reason')}"
            )
            result.status = APPLICATION_INACCESSIBLE
            timeline.log("APPLY_CLICK_FAILED", result.failure_detail[:200])
            return

        # -- 6. Identify the application provider -----------------------
        try:
            active_url = active.url or ""
        except Exception:
            active_url = ""
        provider = detect_application_provider_safe(active_url)
        external = is_external_application_url(active_url)
        result.provider = provider or (
            "external" if external else "indeed_native"
        )
        result.provider_family = provider_family(active_url)
        result.application_url = redact_url(active_url)[:400]
        timeline.log(
            "PROVIDER_IDENTIFIED",
            f"provider={result.provider} family={result.provider_family} "
            f"external={external} host={_host_of(active_url)}",
        )

        # A challenge on the application page stops the flow.
        active_session = classify_indeed_session(
            active_url, _body_text(active), has_content=False
        )
        if active_session.is_checkpoint or active_session.is_access_denied:
            result.failure_class = ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
            result.failure_detail = (
                "access challenge on the application page "
                f"({active_session.state}: {active_session.reason})"
            )
            result.status = BLOCKED_BY_ACCESS_CHALLENGE
            timeline.log("CHALLENGE_RECORDED", result.failure_detail[:200])
            return

        # -- 7. Explore the application steps ---------------------------
        self._explore_steps(
            page=page,
            active=active,
            result=result,
            timeline=timeline,
            job_dir=job_dir,
            guard=guard,
        )

        # -- 8. Readiness ------------------------------------------------
        self._score_readiness(result)

    # -- navigation --------------------------------------------------------

    def _navigate(self, page: Any, url: str) -> dict[str, Any]:
        started = time.monotonic()
        chain: list[str] = []
        error = ""
        ok = False
        landed = ""
        body = ""
        try:
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=self.navigation_timeout_ms,
            )
            landed = str(getattr(response, "url", "") or "")
            chain.append(redact_url(landed)[:300])
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:300]
        try:
            page.wait_for_timeout(1500)
        except Exception:
            pass
        if not error:
            ok = True
            landed = _safe_url(page)
            body = _body_text(page)
        return {
            "ok": ok,
            "error": error,
            "url": landed,
            "body": body,
            "redirect_chain": chain,
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }

    # -- apply control -----------------------------------------------------

    def _find_apply_control(
        self, page: Any, observation: Any
    ) -> tuple[Any, str]:
        """Locate the apply control, preferring semantic roles/labels."""
        for control in observation.apply_controls or []:
            label = (getattr(control, "text", "") or "").strip()
            if not label:
                continue
            if FINAL_SUBMIT_RE.search(label):
                # A final submit on the *listing* is not an apply control.
                continue
            locator = self._apply_locator(page, control)
            if locator is not None:
                return locator, label
        trigger = find_apply_trigger(page)
        if trigger is not None:
            return trigger["locator"], str(trigger.get("text", ""))
        return None, ""

    def _apply_locator(self, page: Any, control: Any) -> Any | None:
        """Turn an observed apply control into a live locator."""
        href = (getattr(control, "href", "") or "").strip()
        text = (getattr(control, "text", "") or "").strip()
        selectors = []
        if href:
            selectors.append(f"a[href='{href}']")
        if text:
            escaped = text.replace("'", "\\'")
            selectors.append(f"button:has-text('{escaped}')")
            selectors.append(f"a:has-text('{escaped}')")
        for selector in selectors:
            try:
                locator = page.locator(selector)
                if locator.count() > 0 and locator.first.is_visible():
                    return locator.first
            except Exception:
                continue
        return None

    # -- opening the application -------------------------------------------

    def _open_application(
        self, page: Any, control: Any, guard: NoSubmitGuard
    ) -> tuple[Any, bool, dict[str, Any]]:
        """Click Apply under the safety guard and follow the resulting page."""
        active, opened_new, record = self._click_and_follow(page, control, guard)
        self._active = active
        return active, opened_new, record

    def _click_and_follow(
        self, page: Any, control: Any, guard: NoSubmitGuard
    ) -> tuple[Any, bool, dict[str, Any]]:
        """Click a control and follow the page it opens.

        A click can open a new tab (a popup). Playwright never
        retargets the original handle, so the new page is captured
        explicitly and the caller continues on it.
        """
        before = _page_ids(page)
        popup_cm = None
        popup_info = None
        if hasattr(page, "expect_popup"):
            try:
                popup_cm = page.expect_popup(timeout=8000)
                popup_info = popup_cm.__enter__()
            except Exception:
                popup_cm = None
                popup_info = None
        record = guard.safe_click(control)
        if popup_cm is not None:
            try:
                new_page = popup_info.value if popup_info is not None else None
            except Exception:
                new_page = None
            try:
                popup_cm.__exit__(None, None, None)
            except Exception:
                pass
            if new_page is not None:
                try:
                    new_page.wait_for_load_state(
                        "domcontentloaded", timeout=15000
                    )
                except Exception:
                    pass
                guard.install_page(new_page)
                return new_page, True, record
            return page, False, record
        if not record.get("clicked"):
            return page, False, record
        try:
            page.wait_for_timeout(1500)
        except Exception:
            pass
        after = _page_ids(page)
        if after - before:
            try:
                new_page = page.context.pages[-1]
            except Exception:
                return page, False, record
            guard.install_page(new_page)
            return new_page, True, record
        return page, False, record

    # -- the step loop -------------------------------------------------------


    def _explore_steps(
        self,
        *,
        page: Any,
        active: Any,
        result: IndeedJobResult,
        timeline: Timeline,
        job_dir: Path,
        guard: NoSubmitGuard,
    ) -> None:
        """Walk the non-final steps of one application flow."""
        from apps.forms.scanner import FormScanner

        scanner = FormScanner(timeout_ms=4000)
        seen_field_ids: set[str] = set()
        step_index = 0
        reveal_attempts = 0

        for _ in range(self.max_steps):
            step_index += 1
            try:
                active.wait_for_timeout(600)
            except Exception:
                pass

            # A challenge at any point stops the flow.
            session = classify_indeed_session(
                _safe_url(active), _body_text(active), has_content=False
            )
            if session.is_checkpoint or session.is_access_denied:
                result.failure_class = (
                    ExplorationFailure.HUMAN_REVIEW_REQUIRED.value
                )
                result.failure_detail = (
                    f"access challenge on step {step_index} "
                    f"({session.state}: {session.reason})"
                )
                result.status = BLOCKED_BY_ACCESS_CHALLENGE
                timeline.log("CHALLENGE_RECORDED", result.failure_detail[:200])
                break

            # ---- acquire a form ---------------------------------------
            fields, active = self._acquire_form(
                active=active,
                scanner=scanner,
                guard=guard,
                timeline=timeline,
                result=result,
                step_index=step_index,
                job_dir=job_dir,
                reveal_attempts=reveal_attempts,
            )
            if not fields:
                if step_index == 1:
                    result.failure_class = ExplorationFailure.FORM_NOT_FOUND.value
                    result.failure_detail = (
                        "no form control was found on the application page"
                    )
                    result.status = FORM_NOT_FOUND
                    self._capture(active, job_dir, "01_no_form")
                break

            step_record = StepRecord(
                step=step_index,
                url=redact_url(_safe_url(active))[:400],
                provider=result.provider,
                fields_detected=len(fields),
            )

            # ---- classify + resolve ------------------------------------
            findings = self._classify_fields(
                fields=fields,
                result=result,
                step=step_index,
                seen=seen_field_ids,
            )
            for finding in findings:
                seen_field_ids.add(finding.field_id)

            step_record.required_count = sum(
                1 for finding in findings if finding.required
            )
            step_record.unresolved_questions = [
                finding.original_label
                for finding in findings
                if finding.required
                and finding.classification in BLOCKING_CLASSIFICATIONS
            ][:30]

            # ---- fill (production engine, no submission) ---------------
            fill_started = time.monotonic()
            filled_count = 0
            engine_filled_ids: set[str] = set()
            fill_error = ""

            try:
                engine = self._form_engine()
                outcome = engine.process(active)
                filled_count = int(outcome.result.filled or 0)
                engine_filled_ids = set(outcome.result.filled_ids or set())
            except Exception as exc:
                fill_error = f"{type(exc).__name__}: {exc}"[:200]
                timeline.log("FILL_FAILED", fill_error)

            result.timings_ms[f"fill_ms_step{step_index}"] = int(
                (time.monotonic() - fill_started) * 1000
            )

            # ---- read back + validation --------------------------------
            verification = self._verify_fields(active, findings)
            validation = self._validation_signals(active)
            step_record.validation_errors = list(validation.get("errors") or [])
            result.validation_errors += int(validation.get("error_count") or 0)

            for finding in findings:
                state = verification.get(finding.field_id) or {}
                finding.filled = bool(state.get("filled"))
                finding.verified = bool(state.get("verified"))
                finding.validation_error = str(state.get("error") or "")

            # ---- aggregate field-level results --------------------------
            result.fields_detected += len(findings)
            result.required_detected += step_record.required_count
            result.fields_mapped += sum(
                1
                for finding in findings
                if finding.classification
                in {AUTO_ANSWER_CONFIDENT, AUTO_ANSWER_LOW_CONFIDENCE}
            )

            step_filled = sum(1 for finding in findings if finding.filled)
            step_verified = sum(1 for finding in findings if finding.verified)

            result.fields_filled += step_filled
            result.fields_verified += step_verified
            result.unresolved_required += len(step_record.unresolved_questions)
            result.uploads_required += sum(
                1
                for finding in findings
                if finding.classification == FILE_UPLOAD_REQUIRED
            )
            result.findings.extend(finding.to_dict() for finding in findings)

            # Engine IDs are diagnostic only until identity equivalence between
            # the explorer scan and engine scan has been established.
            timeline.log(
                "STEP_SCANNED",
                f"step={step_index} fields={len(findings)} "
                f"required={step_record.required_count} "
                f"engine_filled={filled_count} "
                f"engine_filled_ids={len(engine_filled_ids)} "
                f"readback_filled={step_filled} "
                f"readback_verified={step_verified}",
            )

            if fill_error:
                step_record.note = f"fill error: {fill_error}"

            # ---- advance to the next step (never a final submit) --------
            control = find_step_control(active, direction="next")
            if control is None:
                step_record.action_attempted = ""
                step_record.note = step_record.note or (
                    "no safe next control: this is the last reachable step"
                )
                result.steps.append(step_record.to_dict())
                timeline.log(
                    "NO_NEXT_CONTROL",
                    f"step={step_index} (final step reached, not submitted)",
                )
                break

            step_record.action_attempted = str(control.get("text", ""))[:120]
            before_url = _safe_url(active)
            before_fields = len(fields)

            click = guard.safe_click(control["locator"])
            if click.get("refused"):
                step_record.note = (
                    "the next control looked like a final submission and was "
                    "refused by the safety guard"
                )
                result.steps.append(step_record.to_dict())
                timeline.log("NEXT_REFUSED", step_record.note[:200])
                break

            try:
                active.wait_for_timeout(1500)
            except Exception:
                pass

            after_url = _safe_url(active)
            step_record.next_step_loaded = after_url != before_url

            if not step_record.next_step_loaded:
                # Same URL: the step may have advanced in place. Re-scan rather
                # than assuming that a URL change is required.
                try:
                    recheck = scanner.scan(active)
                    step_record.next_step_loaded = (
                        len(recheck.fields or []) != before_fields
                    )
                except Exception:
                    step_record.next_step_loaded = False

            result.steps.append(step_record.to_dict())
            timeline.log(
                "NEXT_CLICKED",
                f"step={step_index} text={step_record.action_attempted!r} "
                f"loaded={step_record.next_step_loaded}",
            )

            if not step_record.next_step_loaded:
                step_record.note = (
                    step_record.note
                    or "the next control did not advance the form"
                )
                break

        result.steps_explored = step_index

        if result.status == SUBMISSION_NOT_ATTEMPTED:
            if result.fields_detected:
                result.status = FORM_PARTIALLY_EXPLORED
            else:
                result.status = FORM_NOT_FOUND

    def _acquire_form(
        self,
        *,
        active: Any,
        scanner: Any,
        guard: NoSubmitGuard,
        timeline: Timeline,
        result: IndeedJobResult,
        step_index: int,
        job_dir: Path,
        reveal_attempts: int,
    ) -> tuple[list, Any]:
        """Get a scannable form onto the active page.

        Three ways, in order:

        1. the form is already rendered — scan it;
        2. the employer's own job page carries an "Apply Now" control
           that opens the application form — click it (guarded) and
           wait for the form to mount;
        3. the form lives in an embedded frame — scan the frame.

        A page that needs a *final* action to reveal the form is not
        entered: the guard refuses it and the step is recorded as
        untested.

        Returns ``(fields, active_page)`` — the active page can change
        when the provider's control opens a new tab.
        """
        from apps.applications.exploration.reveal import wait_for_form_signal

        # (0) Let the page settle. A single-page application frontend
        #     (Workday, for example) renders nothing until its own
        #     bootstrap finished, and a scan that runs too early sees an
        #     empty document.
        self._wait_for_settle(active)

        # (1) Already rendered?
        fields = self._scan_page(scanner, active, timeline)
        if fields:
            return fields, active

        # (2) A provider apply control that opens the form. The loop can
        #     run twice: a provider may open a dialog whose only manual
        #     entry point is a second control ("Apply Manually").
        #
        #     A control may also be clicked twice: a single-page
        #     application frontend can render the button before it is
        #     interactive, and the first click is then a no-op.
        click_counts: dict[str, int] = {}
        tried: set[tuple[str, str, str]] = set()
        for _attempt in range(4):
            # The page may still be rendering between two clicks.
            self._wait_for_settle(active)
            candidates = self._apply_candidates(active, tried)
            if not candidates:
                break
            trigger = candidates[0]
            locator = trigger.get("locator")
            tried.add(
                (
                    str(trigger.get("text", "")).strip().lower(),
                    _element_tag(locator),
                    _element_attr(locator, "href")[:60],
                )
            )
            label = str(trigger.get("text", "")).strip()
            key = label.lower()
            click_counts[key] = click_counts.get(key, 0) + 1
            pre_click_len = len(_body_text(active))
            # The provider's apply control may open the form in a new
            # tab; _click_and_follow does the single guarded click and
            # follows whatever it opens.
            followed, opened_new, record = self._click_and_follow(
                active, trigger["locator"], guard
            )
            timeline.log(
                "PROVIDER_APPLY_CLICKED",
                f"text={label[:60]!r} "
                f"tag={_element_tag(trigger.get('locator'))} "
                f"aid={_element_attr(trigger.get('locator'), 'data-automation-id')} "
                f"href={_element_attr(trigger.get('locator'), 'href')[:80]} "
                f"clicked={record.get('clicked')} "
                f"refused={record.get('refused')} "
                f"pre_click_body={pre_click_len} "
                f"new_tab={opened_new} reason={str(record.get('reason'))[:80]}",
            )
            if record.get("refused"):
                result.failure_detail = (
                    "the employer's apply control looked like a final "
                    "submission and was refused by the safety guard"
                )
                return [], active
            if not record.get("clicked"):
                result.failure_detail = (
                    "the employer's apply control could not be activated: "
                    f"{record.get('reason')}"
                )
                return [], active
            if opened_new:
                active = followed
                self._active = active
                result.application_url = redact_url(
                    _safe_url(active)
                )[:400]
                timeline.log(
                    "PROVIDER_APPLY_NEW_TAB",
                    f"url={result.application_url[:120]}",
                )
            try:
                active.wait_for_timeout(1500)
            except Exception:
                pass
            wait_for_form_signal(active, timeout_ms=15_000)
            fields = self._scan_page(scanner, active, timeline)
            if fields:
                return fields, active
            # A dialog that carries the next control ("Apply
            # Manually") is a valid outcome of this click.
            dialogs = _dialog_count(active)
            timeline.log(
                "PROVIDER_STATE_AFTER_CLICK",
                f"dialogs={dialogs} body_len={len(_body_text(active))} "
                f"ready={_ready_state(active)} url={_safe_url(active)[:90]}",
            )
            if dialogs:
                timeline.log("PROVIDER_DIALOG_OPEN", label[:60])
                continue
            # The click executed but nothing changed. A framework whose
            # handler is attached but whose actionability check keeps
            # failing is retried with a dispatched DOM event.
            if not fields and _dialog_count(active) == 0:
                dispatched = guard.dispatch_click(trigger["locator"])
                timeline.log(
                    "PROVIDER_DISPATCH_RETRY",
                    f"clicked={dispatched.get('clicked')} "
                    f"reason={str(dispatched.get('reason'))[:80]}",
                )
                if dispatched.get("clicked"):
                    try:
                        active.wait_for_timeout(2000)
                    except Exception:
                        pass
                    wait_for_form_signal(active, timeout_ms=15_000)
                    fields = self._scan_page(scanner, active, timeline)
                    if fields:
                        return fields, active
                    if _dialog_count(active):
                        timeline.log("PROVIDER_DIALOG_OPEN", label[:60])
                        continue

        # (3) An embedded frame.
        fields = self._scan_frames(active)
        if fields:
            timeline.log(
                "FORM_IN_FRAME", f"step={step_index} fields={len(fields)}"
            )
        else:
            timeline.log(
                "NO_FIELDS", f"step={step_index} (no form control found)"
            )
        return fields, active

    def _await_usable_session(self, page: Any, timeout_ms: int = 45_000):
        """Wait a bounded time for the page to become usable.

        The site's protection is not influenced, bypassed or worked
        around: the page is simply given time to finish its own
        handshake, which a real browser does on its own. Returns the
        new classification, or None when the page stays restricted.
        """
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            try:
                page.wait_for_timeout(3000)
            except Exception:
                break
            session = classify_indeed_session(
                _safe_url(page), _body_text(page), has_content=False
            )
            if not (
                session.is_checkpoint
                or session.is_access_denied
                or session.requires_manual_login
            ):
                return session
        return None

    def _apply_candidates(
        self, page: Any, tried: set[tuple[str, str, str]]
    ) -> list[dict[str, Any]]:
        """Every provider control that could open the application form.

        The shared finder runs first: it is the production path and it
        resolves the control the page actually wires up. The
        exploration's own finder follows, and it only returns controls
        that are known to be safe in a dry run.
        """
        candidates: list[dict[str, Any]] = []
        shared = find_apply_trigger(page)
        if shared is not None:
            candidates.append(shared)
        for candidate in list_safe_apply_mode_controls(page):
            if candidate not in candidates:
                candidates.append(candidate)
        fresh: list[dict[str, Any]] = []
        for candidate in candidates:
            locator = candidate.get("locator")
            key = (
                str(candidate.get("text", "")).strip().lower(),
                _element_tag(locator),
                _element_attr(locator, "href")[:60],
            )
            if key in tried:
                continue
            fresh.append(candidate)
        return fresh

    def _pick_apply_trigger(
        self, page: Any, click_counts: dict[str, int]
    ) -> dict[str, Any] | None:
        """The next provider control to click (label-level fallback)."""
        trigger = find_apply_trigger(page)
        if trigger is not None:
            key = str(trigger.get("text", "")).strip().lower()
            if click_counts.get(key, 0) < 2:
                return trigger
        excluded = {
            key for key, count in click_counts.items() if count >= 2
        }
        return find_safe_apply_mode_control(page, exclude_texts=excluded)
    def _wait_for_settle(
        self, page: Any, timeout_ms: int = 30_000, min_chars: int = 300
    ) -> bool:
        """Wait until the page has really rendered (bounded, condition-based).

        Replaces an arbitrary fixed sleep. The page is considered ready
        when its rendered text is long enough to be a real page *and*
        has been stable for two consecutive samples.

        The length floor matters: a single-page application frontend
        renders a short shell first (Workday's is ~200 characters) and
        that shell is stable for a second or two before the real content
        arrives. Waiting for stability alone therefore returns too
        early, and a click on the shell's controls does nothing.
        """
        deadline = time.monotonic() + timeout_ms / 1000
        previous = -1
        stable = 0
        while time.monotonic() < deadline:
            try:
                length = len(page.locator("body").inner_text(timeout=3000) or "")
            except Exception:
                length = -1
            if length >= min_chars and length == previous:
                stable += 1
                if stable >= 2:
                    return True
            else:
                stable = 0
            previous = length
            try:
                page.wait_for_timeout(700)
            except Exception:
                break
        return False

    def _scan_page(self, scanner: Any, page: Any, timeline: Timeline) -> list:
        """Scan the page for form fields, scrolling so lazy forms mount.

        Mirrors the production exploration runner: when the dialog-scoped
        scan is blind, the shared document-scope extractor is used. Both
        are production code paths, not exploration-only algorithms.
        """
        from apps.applications.exploration.iframe_scan import (
            document_scan_fields,
        )

        try:
            scroll_probe(page, steps=2)
        except Exception:
            pass
        try:
            snapshot = scanner.scan(page)
            fields = list(snapshot.fields or [])
        except Exception as exc:
            timeline.log(
                "SCAN_FAILED", f"{type(exc).__name__}: {exc}"[:200]
            )
            fields = []
        if not fields:
            try:
                fields = list(document_scan_fields(page))
            except Exception:
                fields = []
            if fields:
                timeline.log(
                    "SCAN_DOCUMENT_SCOPE", f"fields={len(fields)}"
                )
        return fields

    def _capture(self, page: Any, job_dir: Path, name: str) -> None:
        """Save a sanitised HTML snapshot and a screenshot.

        Applicant data is scrubbed from the HTML; the screenshot is of
        the visible page, which is what the operator would see.
        """
        try:
            html = page.content() or ""
            (job_dir / "dom").mkdir(parents=True, exist_ok=True)
            (job_dir / "dom" / f"{name}.html").write_text(
                scrub_pii(html[:400_000]), encoding="utf-8"
            )
        except Exception:
            pass
        try:
            (job_dir / "screenshots").mkdir(parents=True, exist_ok=True)
            page.screenshot(
                path=str(job_dir / "screenshots" / f"{name}.png"),
                full_page=False,
            )
        except Exception:
            pass

    def _scan_frames(self, page: Any) -> list:
        """Look for a form in an embedded frame, then at document scope."""
        from apps.applications.exploration.iframe_scan import (
            document_scan_fields,
            richest_form_frame,
            scan_frame_fields,
        )

        try:
            target = richest_form_frame(page)
        except Exception:
            target = None
        if target is not None:
            try:
                fields = scan_frame_fields(target)
                if fields:
                    return fields
            except Exception:
                pass
        try:
            return document_scan_fields(page)
        except Exception:
            return []

    # -- classification --------------------------------------------------------

    def _classify_fields(
        self,
        *,
        fields: list,
        result: IndeedJobResult,
        step: int,
        seen: set[str],
    ) -> list[FieldFinding]:
        """Map every observed field onto the ontology and classify it."""
        from apps.knowledge.answering_policy import classify_answer_mode
        from apps.knowledge.question_mapping import (
            map_question_to_concept,
            map_question_to_facts,
        )

        resolver = self._form_resolver()
        findings: list[FieldFinding] = []
        for index, fld in enumerate(fields):
            label = (
                fld.question
                or fld.aria_label
                or fld.placeholder
                or fld.name
                or ""
            ).strip()
            kind = getattr(fld.kind, "value", str(fld.kind))
            finding = FieldFinding(
                job_id=result.job_id,
                step=step,
                index=index,
                field_id=fld.field_id,
                original_label=label[:300],
                normalized_label=(fld.canonical or "")[:200],
                control_type=kind,
                required=bool(fld.required),
                visible=bool(fld.visible),
                enabled=bool(fld.enabled),
                placeholder=(fld.placeholder or "")[:200],
                help_text=(fld.context or "")[:200],
                options=[
                    {
                        "value": (o.value or "")[:200],
                        "label": (o.label or "")[:200],
                        "selected": bool(o.selected),
                    }
                    for o in (fld.options or [])[:40]
                ],
                has_value=bool(fld.value),
                value_length=len(fld.value or ""),
                locator_spec=fld.locator,
            )

            # -- ontology mapping ---------------------------------------
            concept = ""
            source_key = ""
            fact_keys: list[str] = []
            mapping_reason = ""
            if label:
                try:
                    fact_keys, mapping_reason = map_question_to_facts(label)
                except Exception:
                    fact_keys, mapping_reason = [], "mapping failed"
                try:
                    concept, _source_type, source_key = map_question_to_concept(
                        label
                    )
                except Exception:
                    concept, source_key = "", ""
            finding.ontology_concept = concept or ""
            finding.answer_source = list(fact_keys) or (
                [source_key] if source_key else []
            )

            # -- answer mode --------------------------------------------
            mode = ""
            mode_reason = ""
            try:
                mode_value, mode_reason = classify_answer_mode(
                    label,
                    field_kind=kind,
                    required=bool(fld.required),
                )
                mode = getattr(mode_value, "value", str(mode_value))
            except Exception:
                mode, mode_reason = "", "answer-mode classification failed"
            finding.answer_mode = mode

            # -- resolution ---------------------------------------------
            resolution = None
            try:
                resolution = resolver.resolve(fld)
            except Exception as exc:
                finding.reason = f"resolution failed: {type(exc).__name__}"
            if resolution is not None:
                finding.answer = resolution.answer
                finding.confidence = float(resolution.confidence or 0.0)
                finding.resolution_source = getattr(
                    resolution.source, "value", str(resolution.source)
                )
                if resolution.reason:
                    finding.reason = resolution.reason[:300]
            if mode_reason:
                finding.reason = f"{finding.reason}; {mode_reason}"[:300]
            if not finding.reason and mapping_reason:
                finding.reason = mapping_reason[:300]

            finding.classification = classify_field(
                kind=kind,
                mode=mode,
                concept=concept,
                fact_keys=fact_keys,
                has_answer=bool(finding.answer),
                confidence=finding.confidence,
                resolution_source=finding.resolution_source,
                required=bool(fld.required),
                is_conditional=fld.field_id in seen,
            )
            finding.remediation = remediation_for(finding.classification)
            findings.append(finding)
        return findings

    # -- verification ----------------------------------------------------------

    def _verify_fields(
        self, page: Any, findings: list[FieldFinding]
    ) -> dict[str, dict[str, Any]]:
        """Read every filled control back from the live page."""
        states: dict[str, dict[str, Any]] = {}
        for finding in findings:
            if finding.classification == FILE_UPLOAD_REQUIRED:
                states[finding.field_id] = {
                    "filled": False,
                    "verified": False,
                    "error": "file upload not attempted in a dry run",
                }
                continue
            states[finding.field_id] = self._read_back(page, finding)
        return states

    def _read_back(self, page: Any, finding: FieldFinding) -> dict[str, Any]:
        """Read one control's live value and compare it with the answer."""
        spec = finding.locator_spec
        if spec is None:
            return {
                "filled": False,
                "verified": False,
                "error": "no locator for the observed control",
            }
        locator = _resolve_locator(page, spec)
        if locator is None:
            return {
                "filled": False,
                "verified": False,
                "error": "the observed control could not be located again",
            }
        kind = finding.control_type
        live = ""
        try:
            if kind in {"radio", "checkbox"}:
                live = "checked" if locator.is_checked() else "unchecked"
            else:
                live = str(locator.input_value() or "")
        except Exception as exc:
            return {
                "filled": False,
                "verified": False,
                "error": f"read-back failed: {type(exc).__name__}",
            }
        filled = bool(live.strip()) and live.strip() != "unchecked"
        expected = (finding.answer or "").strip()
        if not expected:
            return {
                "filled": filled,
                "verified": False,
                "error": "no answer was resolved for this field",
            }
        verified = _values_match(live, expected, kind, finding.options)
        return {
            "filled": filled,
            "verified": bool(filled and verified),
            "error": "" if verified else "the value read back differs from the answer",
        }

    def _validation_signals(self, page: Any) -> dict[str, Any]:
        from apps.applications.exploration.recon import validation_signals

        try:
            return validation_signals(page)
        except Exception:
            return {"error_count": 0, "errors": []}

    # -- readiness --------------------------------------------------------------

    def _score_readiness(self, result: IndeedJobResult) -> None:
        """Compute the diagnostic readiness score and status.

        The score is diagnostic only. It never bypasses an approval, an
        authorisation or a submission gate.
        """
        findings = result.findings
        required = [f for f in findings if f.get("required")]
        mapped = [
            f
            for f in required
            if f.get("classification")
            in {AUTO_ANSWER_CONFIDENT, AUTO_ANSWER_LOW_CONFIDENCE}
        ]
        filled = [f for f in findings if f.get("filled")]
        verified = [f for f in findings if f.get("verified")]
        uploads = [
            f
            for f in findings
            if f.get("classification") == FILE_UPLOAD_REQUIRED
        ]

        conditions = {
            "listing_and_application_url_accessible": bool(result.application_url),
            "application_provider_identified": result.provider
            not in {"", "unknown", "none"},
            "application_form_detected": result.fields_detected > 0,
            "all_reachable_steps_explored": result.steps_explored >= 1,
            "required_fields_identified": bool(required),
            "required_fields_mapped_to_answer_sources": (
                bool(required) and len(mapped) == len(required)
            ),
            "supported_fields_filled_and_verified": (
                bool(filled) and len(verified) == len(filled)
            ),
            "no_unresolved_validation_errors": result.validation_errors == 0,
            "required_uploads_identified_and_available": (
                not uploads or result.uploads_available >= len(uploads)
            ),
            "remaining_steps_and_blockers_documented": bool(result.steps),
        }
        result.readiness_conditions = conditions
        result.readiness_score = (
            sum(1 for value in conditions.values() if value) / len(conditions)
        )

        if result.status in {
            BLOCKED_BY_ACCESS_CHALLENGE,
            APPLICATION_INACCESSIBLE,
            FORM_NOT_FOUND,
        }:
            return
        if not conditions["application_form_detected"]:
            result.status = FORM_NOT_FOUND
            return
        if result.unresolved_required > 0 and not mapped:
            result.status = BLOCKED_BY_MISSING_ANSWER
            return
        if any(
            f.get("classification") == UNSUPPORTED_FIELD_TYPE for f in required
        ):
            result.status = BLOCKED_BY_UNSUPPORTED_FIELD
            return
        if result.validation_errors > 0:
            result.status = DRY_RUN_VALIDATION_FAILED
            return
        if (
            conditions["required_fields_mapped_to_answer_sources"]
            and conditions["supported_fields_filled_and_verified"]
        ):
            result.status = READY_FOR_MANUAL_REVIEW
            return
        result.status = FORM_PARTIALLY_EXPLORED

    # -- artifacts ----------------------------------------------------------------

    def _write_artifacts(
        self,
        result: IndeedJobResult,
        timeline: Timeline,
        job_dir: Path,
        guard: NoSubmitGuard,
    ) -> None:
        write_json(job_dir / "result.json", result.to_dict())
        write_json(job_dir / "timeline.jsonl", timeline.events)
        write_jsonl(job_dir / "forms" / "fields.jsonl", result.findings)
        write_json(job_dir / "forms" / "steps.json", result.steps)
        write_json(job_dir / "guard_evidence.json", guard.evidence())


# ============================================================
# Pure helpers
# ============================================================


def classify_field(
    *,
    kind: str,
    mode: str,
    concept: str,
    fact_keys: list[str],
    has_answer: bool,
    confidence: float,
    resolution_source: str,
    required: bool,
    is_conditional: bool = False,
) -> str:
    """Classify one observed field into exactly one category.

    Pure function, so the classification is unit-testable without a
    browser.
    """
    if kind == "file":
        return FILE_UPLOAD_REQUIRED

    if kind in UNSUPPORTED_KINDS:
        return UNSUPPORTED_FIELD_TYPE

    if not concept and not fact_keys:
        if not required:
            return OPTIONAL_UNANSWERED
        return QUESTION_UNMAPPED

    if mode == "DO_NOT_ANSWER":
        return MANUAL_REVIEW_REQUIRED

    if mode == "ASK_USER":
        return MANUAL_REVIEW_REQUIRED

    if not has_answer:
        if not required:
            return OPTIONAL_UNANSWERED
        return ANSWER_SOURCE_MISSING

    if mode == "JOB_CONTEXT":
        return MANUAL_REVIEW_REQUIRED

    if mode == "VERIFY":
        return AUTO_ANSWER_LOW_CONFIDENCE

    if confidence >= 0.9 and resolution_source in VERIFIED_SOURCES:
        return AUTO_ANSWER_CONFIDENT

    if confidence >= 0.9:
        # A high-confidence answer from a non-verified source (e.g. the
        # local model) is never treated as confident.
        return AUTO_ANSWER_LOW_CONFIDENCE

    if is_conditional:
        return CONDITIONAL_FIELD_UNRESOLVED

    return AUTO_ANSWER_LOW_CONFIDENCE


def remediation_for(classification: str) -> str:
    """The suggested remediation for a classification."""
    return {
        FILE_UPLOAD_REQUIRED: (
            "provide a local document fixture and attach it in an explicitly "
            "authorised run; the dry run never uploads"
        ),
        UNSUPPORTED_FIELD_TYPE: (
            "add the control kind to the shared executor, or map it to a "
            "supported control"
        ),
        QUESTION_UNMAPPED: (
            "add the question to the ontology (apps/knowledge) with an "
            "explicit answer source, or answer it manually"
        ),
        ANSWER_SOURCE_MISSING: (
            "the concept is known but the configured answer source has no "
            "value; add the fact to config/profile.json or "
            "config/knowledge.json"
        ),
        MANUAL_REVIEW_REQUIRED: (
            "the answering policy forbids an automatic answer for this "
            "question; a human must answer it"
        ),
        AMBIGUOUS_QUESTION: (
            "the question matches more than one concept; disambiguate the "
            "label or answer it manually"
        ),
        OPTIONAL_UNANSWERED: (
            "optional field with no ontology match: leave empty in an "
            "automated run"
        ),
        AUTO_ANSWER_LOW_CONFIDENCE: (
            "the answer exists but the policy requires a human to verify it "
            "before it is used"
        ),
        AUTO_ANSWER_CONFIDENT: (
            "the answer comes from verified applicant data and was read "
            "back from the control: no remediation needed"
        ),
        CONDITIONAL_FIELD_UNRESOLVED: (
            "the field only appears after an interaction and was not "
            "resolved; re-run with the interaction recorded"
        ),
    }.get(classification, "")


def _values_match(
    live: str, expected: str, kind: str, options: list[dict[str, Any]]
) -> bool:
    """Whether the value read back from the control matches the answer."""
    live_norm = (live or "").strip().lower()
    expected_norm = (expected or "").strip().lower()
    if not expected_norm:
        return False
    if kind in {"radio", "checkbox"}:
        if live_norm != "checked":
            return False

        for option in options or []:
            if not option.get("selected"):
                continue

            label = str(option.get("label") or "").strip().lower()
            value = str(option.get("value") or "").strip().lower()

            if expected_norm in {label, value}:
                return True

        return False
    if live_norm == expected_norm:
        return True
    # A <select> reads back the option *value*, which may differ from the
    # label the answer matched.
    for option in options or []:
        label = str(option.get("label") or "").strip().lower()
        value = str(option.get("value") or "").strip().lower()
        if expected_norm == label and live_norm == value:
            return True
    return False


def _resolve_locator(page: Any, spec: Any) -> Any | None:
    """Resolve a LocatorSpec against a page, preferring a visible control."""
    strategy = getattr(spec, "strategy", "")
    value = getattr(spec, "value", "") or ""
    if not value:
        return None
    try:
        if strategy == "css":
            locator = page.locator(value)
        elif strategy == "label":
            locator = page.get_by_label(value, exact=False)
        else:
            return None
        count = min(locator.count(), 5)
        for index in range(count):
            item = locator.nth(index)
            try:
                if item.is_visible() and item.is_enabled():
                    return item
            except Exception:
                continue
    except Exception:
        return None
    return None


def _element_tag(locator: Any) -> str:
    """The tag name of a locator (for diagnostics only)."""
    try:
        return str(locator.evaluate("el => el.tagName") or "")[:24]
    except Exception:
        return ""


def _element_attr(locator: Any, name: str) -> str:
    """One attribute of a locator (for diagnostics only)."""
    try:
        return str(locator.get_attribute(name, timeout=500) or "")[:100]
    except Exception:
        return ""


def _dialog_count(page: Any) -> int:
    """How many dialogs are open on the page."""
    try:
        return int(page.locator("[role='dialog']").count())
    except Exception:
        return 0


def _ready_state(page: Any) -> str:
    """The document ready state (for diagnostics only)."""
    try:
        return str(page.evaluate("document.readyState") or "")[:16]
    except Exception:
        return ""


def _safe_int(value: str) -> int:
    try:
        digits = "".join(ch for ch in str(value) if ch.isdigit())
        return int(digits) if digits else 0
    except Exception:
        return 0


def _host_of(url: str) -> str:
    try:
        from urllib.parse import urlparse

        return urlparse(url or "").netloc or ""
    except Exception:
        return ""


def _safe_url(page: Any) -> str:
    try:
        return str(page.url or "")
    except Exception:
        return ""


def _body_text(page: Any, limit: int = 20_000) -> str:
    try:
        return (page.locator("body").inner_text(timeout=5000) or "")[:limit]
    except Exception:
        return ""


def _page_ids(page: Any) -> set[int]:
    try:
        return {id(p) for p in page.context.pages}
    except Exception:
        return set()
