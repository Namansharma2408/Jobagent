"""Application-method detection for LinkedIn job detail pages.

Determines HOW a job can be applied to before the application agent
commits to a workflow:

    EASY_APPLY       LinkedIn native Easy Apply button present
    EXTERNAL_APPLY   "Apply on company website" style external link
    NO_APPLY_BUTTON  detail page loaded, no apply control found
    JOB_UNAVAILABLE  closed / removed / no-longer-accepting job
    AUTH_REQUIRED    redirected to a login page
    CHECKPOINT       security challenge / verification wall
    UNKNOWN          anything else (conservative fallback)

Every verdict carries the evidence that produced it so logs stay
actionable. Text classifiers are pure functions (unit-testable);
the Playwright wrapper only gathers signals.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass


EASY_APPLY = "easy_apply"
EXTERNAL_APPLY = "external_apply"
NO_APPLY_BUTTON = "no_apply_button"
JOB_UNAVAILABLE = "job_unavailable"
AUTH_REQUIRED = "auth_required"
CHECKPOINT = "checkpoint"
UNKNOWN = "unknown"


@dataclass
class MethodVerdict:
    method: str
    evidence: str = ""
    # Relevant control metadata when found.
    control_text: str = ""
    control_aria: str = ""
    control_href: str = ""


CLOSED_JOB_TERMS = (
    "no longer accepting applications",
    "no longer accept applications",
    "job no longer available",
    "this job is no longer available",
    "job has been closed",
    "job is closed",
    "position has been filled",
    "no longer under consideration",
    "application deadline has passed",
    "unable to load the page",
    "may not be valid",
    "posting has been removed",
    "job posting has been removed",
    "this job posting is no longer available",
)

AUTH_URL_MARKERS = (
    "/login",
    "/signin",
    "/sign-in",
    "/checkpoint",
)

CHECKPOINT_URL_MARKERS = (
    "checkpoint",
    "challenge",
    "captcha",
    "verify",
    "verification",
)


def _has_term(
    text: str,
    terms,
) -> str | None:
    lowered = (text or "").lower()
    for term in terms:
        if term in lowered:
            return term
    return None


def classify_unavailable(
    body_text: str,
) -> str | None:
    """Return the matched closed-job term, or None."""
    return _has_term(body_text, CLOSED_JOB_TERMS)


def classify_auth_state(
    url: str,
) -> str | None:
    """AUTH_REQUIRED / CHECKPOINT from URL, else None."""
    lowered = (url or "").lower()
    if _has_term(lowered, CHECKPOINT_URL_MARKERS):
        return CHECKPOINT
    if _has_term(lowered, AUTH_URL_MARKERS):
        return AUTH_REQUIRED
    return None


def is_easy_apply_signal(
    text: str,
    aria: str,
) -> bool:
    blob = f"{text or ''} {aria or ''}".strip().lower()
    return "easy apply" in blob


def is_external_apply_signal(
    text: str,
    aria: str,
    tag: str = "a",
) -> bool:
    """Tight matcher for external apply links.

    Similar-job cards are also anchors whose text contains the job
    title/company/location (long, multi-line). They must never match:
    text-based matching therefore requires a SHORT label, while
    aria-based matching carries the explicit "apply on company"
    style labels LinkedIn uses for the real external control.
    """
    blob_text = (text or "").strip().lower()
    blob_aria = (aria or "").strip().lower()
    if tag != "a":
        return False
    if len(blob_text) <= 24 and blob_text in {"apply", "apply now"}:
        return True
    return (
        "apply on company" in blob_aria
        or "apply externally" in blob_aria
        or "apply off linkedin" in blob_aria
        or "apply on employer" in blob_aria
    )


def _scan_controls(
    page,
) -> tuple[MethodVerdict | None, MethodVerdict | None]:
    """Single pass over visible controls.

    Returns (easy_candidate, external_candidate). Easy Apply is only
    ever matched on BUTTON/role=button elements — similar-job cards
    are anchors and must never match. External apply is only matched
    on anchors with a short Apply label or an explicit
    apply-on-company style aria-label.
    """
    easy_candidate: MethodVerdict | None = None
    external_candidate: MethodVerdict | None = None
    try:
        controls = page.locator(
            "button, a[href], [role='button']"
        )
        count = min(controls.count(), 150)
    except Exception:
        return None, None

    for index in range(count):
        try:
            node = controls.nth(index)
            if not node.is_visible():
                continue
            text = (node.inner_text(timeout=400) or "").strip()
            aria = (node.get_attribute("aria-label") or "").strip()
            href = (node.get_attribute("href") or "")[:200]
            try:
                tag = str(
                    node.evaluate("el => el.tagName.toLowerCase()")
                ).lower()
            except Exception:
                tag = ""
            try:
                role = (node.get_attribute("role") or "").lower()
            except Exception:
                role = ""
        except Exception:
            continue

        is_button = tag == "button" or role == "button"

        if is_button and is_easy_apply_signal(text, aria):
            try:
                enabled = node.is_enabled()
            except Exception:
                enabled = True
            easy_candidate = MethodVerdict(
                method=EASY_APPLY,
                evidence=(
                    f"Easy Apply control #{index}: "
                    f"text={text[:60]!r} aria={aria[:80]!r}"
                ),
                control_text=text[:120],
                control_aria=aria[:160],
                control_href=href,
            )
            if enabled:
                return easy_candidate, external_candidate
            # Disabled Easy Apply still counts as the method; the
            # agent reports it honestly downstream.
            continue

        if is_external_apply_signal(text, aria, tag=(tag or "a")):
            if external_candidate is None:
                external_candidate = MethodVerdict(
                    method=EXTERNAL_APPLY,
                    evidence=(
                        f"External apply control #{index}: "
                        f"text={text[:60]!r} aria={aria[:80]!r}"
                    ),
                    control_text=text[:120],
                    control_aria=aria[:160],
                    control_href=href,
                )
            # Keep scanning: an Easy Apply button elsewhere wins.

    return easy_candidate, external_candidate


def detect_application_method(
    page,
    *,
    timeout_ms: int = 8000,
) -> MethodVerdict:
    """Inspect a LinkedIn job detail page and classify the apply path.

    The detail pane renders asynchronously, so controls are polled
    until `timeout_ms` instead of scanned once — a single premature
    scan previously misreported "no apply button" on pages whose
    Easy Apply control appeared a moment later.
    """
    try:
        url = page.url or ""
    except Exception:
        url = ""

    auth_state = classify_auth_state(url)
    if auth_state == CHECKPOINT:
        return MethodVerdict(
            method=CHECKPOINT,
            evidence=f"challenge markers in URL: {url[:160]}",
        )
    if auth_state == AUTH_REQUIRED:
        return MethodVerdict(
            method=AUTH_REQUIRED,
            evidence=f"auth markers in URL: {url[:160]}",
        )

    deadline = time.monotonic() + max(0, timeout_ms) / 1000
    body = ""

    while True:
        try:
            body = page.locator("body").inner_text(timeout=3000) or ""
        except Exception:
            body = ""

        closed_term = classify_unavailable(body)
        if closed_term:
            return MethodVerdict(
                method=JOB_UNAVAILABLE,
                evidence=f"closed-job wording: {closed_term!r}",
            )

        easy_candidate, external_candidate = _scan_controls(page)

        if easy_candidate is not None:
            return easy_candidate
        if external_candidate is not None:
            return external_candidate

        if time.monotonic() >= deadline:
            break
        try:
            page.wait_for_timeout(500)
        except Exception:
            break

    lowered_body = (body or "").lower()
    if "easy apply" in lowered_body:
        return MethodVerdict(
            method=EASY_APPLY,
            evidence="page mentions Easy Apply but no clickable "
            "control was isolated",
        )
    if "responses managed off linkedin" in lowered_body:
        return MethodVerdict(
            method=EXTERNAL_APPLY,
            evidence="page states responses are managed off LinkedIn",
        )

    return MethodVerdict(
        method=NO_APPLY_BUTTON,
        evidence="detail page loaded and controls settled; no Easy "
        "Apply or external apply control found among visible "
        "buttons/links",
    )
