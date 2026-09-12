from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from typing import Optional

from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
)

from apps.core.logging import get_logger, log_security_event


logger = get_logger(__name__)

# ============================================================
# Result types
# ============================================================


@dataclass
class EasyApplyResult:
    found: bool
    opened: bool
    state: str
    message: str
    confirmation_evidence: list[str] = None

    def __post_init__(self):
        if self.confirmation_evidence is None:
            self.confirmation_evidence = []


@dataclass
class FormState:
    state: str
    dialog: Optional[Locator]
    inputs: int = 0
    selects: int = 0
    textareas: int = 0
    buttons: int = 0


# ============================================================
# Security
# ============================================================


SECURITY_TERMS = (
    "captcha",
    "unusual activity",
    "verify it's you",
    "verification required",
    "security check",
    "checkpoint",
    "identity verification",
)

CHALLENGE_INDICATORS = (
    "captcha",
    "verify",
    "human verification",
    "check the box",
    "select all",
    "i'm not a robot",
    "i am not a robot",
    "press & hold",
    "drag to verify",
    "slide to verify",
    "recaptcha",
    "hcaptcha",
    "turnstile",
)


def _contains_security_text(text: str) -> bool:
    normalized = str(text or "").lower()

    return any(
        term in normalized
        for term in SECURITY_TERMS
    )


def _has_challenge_content(page: Page) -> bool:
    """Check for actual challenge content on the page."""
    try:
        # Check body text
        body = page.locator("body").inner_text(timeout=3000).lower()
        if any(indicator in body for indicator in CHALLENGE_INDICATORS):
            return True

        # Check for challenge-related DOM elements
        challenge_selectors = (
            "iframe[src*='recaptcha']",
            "iframe[src*='hcaptcha']",
            "iframe[src*='turnstile']",
            "iframe[title*='challenge']",
            ".g-recaptcha",
            ".h-captcha",
            "[data-sitekey]",
            "#cf-chl-widget",
            "#challenge-form",
            "[id*='captcha']",
            "[class*='captcha']",
        )

        for selector in challenge_selectors:
            try:
                if page.locator(selector).first.is_visible():
                    return True
            except Exception:
                continue

    except Exception as exc:
        logger.debug(f"Challenge content check error: {exc}")

    return False


def security_check(page: Page) -> bool:
    """
    Return True when a security/challenge page appears.

    This is intentionally conservative enough to avoid interacting
    with a page that may require manual intervention.
    """

    try:
        url = page.url.lower()

        if _contains_security_text(url):
            # Verify actual challenge content
            if _has_challenge_content(page):
                log_security_event(
                    logger,
                    "security_challenge_detected",
                    f"Security challenge confirmed via URL and content: {page.url}",
                    severity="warning",
                )
                return True
            else:
                logger.warning(
                    f"Security challenge URL markers found but no challenge content: {page.url}"
                )
                # Conservative: still return True
                return True

        body = page.locator("body").inner_text(timeout=3000).lower()

        if _contains_security_text(body):
            # Verify actual challenge content
            if _has_challenge_content(page):
                log_security_event(
                    logger,
                    "security_challenge_detected",
                    f"Security challenge confirmed via body text and content: {page.url}",
                    severity="warning",
                )
                return True
            else:
                logger.warning(
                    f"Security challenge body markers found but no challenge content: {page.url}"
                )
                # Conservative: still return True
                return True

    except Exception as exc:
        logger.debug(f"Security check error: {exc}")

    return False


# ============================================================
# Dialog detection
# ============================================================


def _dialog_text(dialog: Locator) -> str:
    try:
        return re.sub(
            r"\s+",
            " ",
            dialog.inner_text(timeout=1500),
        ).strip().lower()
    except Exception:
        return ""


def _looks_like_application_dialog(
    dialog: Locator,
) -> bool:
    """
    Determine whether a visible dialog looks like an application
    dialog rather than an unrelated LinkedIn modal.

    We do not require one exact LinkedIn phrase because LinkedIn's
    wording and DOM change frequently.
    """

    try:
        if not dialog.is_visible():
            return False
    except Exception:
        return False

    text = _dialog_text(dialog)

    if not text:
        return False

    application_terms = (
        "easy apply",
        "application",
        "contact info",
        "resume",
        "cover letter",
        "phone number",
        "email address",
        "first name",
        "last name",
        "submit application",
        "review your application",
        "review application",
    )

    if any(
        term in text
        for term in application_terms
    ):
        return True

    # A dialog containing actual form controls is a useful fallback.
    try:
        form_controls = dialog.locator(
            "input, textarea, select, [role='combobox']"
        ).count()

        if form_controls > 0:
            return True
    except Exception:
        pass

    return False


def get_open_dialog(
    page: Page,
) -> Optional[Locator]:
    """
    Return the active visible Easy Apply/application dialog.

    IMPORTANT:
    All application interaction should be scoped to this locator.

    Never use page.locator(...) for Next/Review/Submit after the
    application dialog is open.
    """

    try:
        dialogs = page.locator(
            "dialog[open], div[role='dialog']"
        )

        count = dialogs.count()

    except Exception:
        return None

    if count == 0:
        return None

    candidates: list[Locator] = []

    for index in range(count):
        dialog = dialogs.nth(index)

        try:
            if not dialog.is_visible():
                continue

            candidates.append(dialog)

        except Exception:
            continue

    if not candidates:
        return None

    # Prefer a dialog that clearly looks like an application.
    for dialog in candidates:
        if _looks_like_application_dialog(dialog):
            return dialog

    # Fallback: LinkedIn generally puts the active modal last.
    return candidates[-1]


# ============================================================
# State detection
# ============================================================


def detect_application_state(
    page: Page,
) -> str:
    """
    Deterministically determine the current application state.

    Possible states:

        security_challenge
        submitted
        review
        application_form
        job_details
        unknown
    """

    if security_check(page):
        return "security_challenge"

    dialog = get_open_dialog(page)

    if dialog is not None:

        try:
            normalized = _dialog_text(dialog)

            # ------------------------------------------------
            # Successful application
            # ------------------------------------------------

            submitted_terms = (
                "application submitted",
                "your application was submitted",
                "application has been submitted",
                "you've applied",
                "you have applied",
                "application sent",
                "application was sent",
            )

            if any(
                term in normalized
                for term in submitted_terms
            ):
                return "submitted"

            # ------------------------------------------------
            # Review/final stage
            # ------------------------------------------------

            # A visible/enabled final submit control is the strongest
            # deterministic signal that the application reached review.
            try:
                if find_submit_button(page) is not None:
                    return "review"
            except Exception:
                pass

            review_terms = (
                "review your application",
                "review application",
                "review and submit",
                "check your application",
                "review before submitting",
                "application review",
                "submit application",
                "submit your application",
            )

            if any(
                term in normalized
                for term in review_terms
            ):
                return "review"

            return "application_form"

        except Exception:
            return "application_form"

    url = page.url.lower()

    if "/jobs/view/" in url:
        return "job_details"

    return "unknown"


# ============================================================
# Apply text detection
# ============================================================


def _get_exact_apply_candidates(
    page: Page,
) -> list[Locator]:
    """
    Find visible candidate elements for the Easy Apply control.

    This function is only used before the application dialog opens.
    Matches:
      - Buttons/anchors/role=button with exact inner text "Apply" or "Easy Apply"
      - Elements with aria-label (case-insensitive) equal to "apply",
        "easy apply", "easy apply to this job", or containing "easy apply"
      - Any visible element with exact text "Easy Apply"
    """

    candidates: list[Locator] = []
    seen: set[str] = set()

    def _add_if_visible(loc: Locator, key: str) -> None:
        if key in seen:
            return
        try:
            if loc.count() == 0:
                return
            for i in range(loc.count()):
                candidate = loc.nth(i)
                try:
                    if candidate.is_visible():
                        candidates.append(candidate)
                        seen.add(key)
                        break
                except Exception:
                    continue
        except Exception:
            pass

    # 1. Elements with exact text "Apply"
    _add_if_visible(page.get_by_text("Apply", exact=True), "exact:Apply")

    # 2. Elements with exact text "Easy Apply"
    _add_if_visible(page.get_by_text("Easy Apply", exact=True), "exact:Easy Apply")

    # 3. Buttons/role=button/anchors whose inner text normalizes to "Apply" or "Easy Apply"
    try:
        for role in ("button", "link"):
            for text in ("Apply", "Easy Apply"):
                loc = page.get_by_role(role, name=text, exact=True)
                _add_if_visible(loc, f"role:{role}:{text}")
    except Exception:
        pass

    # 4. Elements with aria-label matching apply/easy apply variants
    aria_patterns = [
        'apply',
        'easy apply',
        'easy apply to this job',
    ]
    for pattern in aria_patterns:
        try:
            loc = page.locator(f'[aria-label="{pattern}"]')
            _add_if_visible(loc, f"aria-label:{pattern}")
        except Exception:
            pass

    # 5. Elements with aria-label containing "easy apply" (case-insensitive)
    try:
        loc = page.locator('[aria-label*="easy apply" i]')
        _add_if_visible(loc, "aria-label:contains:easy apply")
    except Exception:
        pass

    return candidates


def _clickable_ancestor(
    element: Locator,
) -> Optional[Locator]:
    """
    Walk from a text element to its nearest clickable ancestor.

    Supports:

        button
        a
        [role=button]
        [role=link]
        [role=menuitem]
    """

    try:
        clickable = element.locator(
            """
            xpath=ancestor-or-self::*[
                self::button
                or self::a
                or @role='button'
                or @role='link'
                or @role='menuitem'
            ][1]
            """
        ).first

        if clickable.count() == 0:
            return None

        if not clickable.is_visible():
            return None

        try:
            if not clickable.is_enabled():
                return None
        except Exception:
            pass

        return clickable

    except Exception:
        return None


def find_apply_control(
    page: Page,
) -> Optional[Locator]:
    """
    Find the actual clickable Apply control.

    If an application dialog is already open, NEVER search the
    underlying job page for another Apply control.
    """

    dialog = get_open_dialog(page)

    if dialog is not None:
        logger.debug(
            "[easy_apply] Application dialog already open; "
            "not searching background Apply button."
        )
        return None

    candidates = _get_exact_apply_candidates(page)

    logger.debug(
        "[easy_apply][debug] "
        f"exact Apply candidates={len(candidates)}"
    )

    fallback: Optional[Locator] = None

    for index, candidate in enumerate(candidates):

        try:
            tag = candidate.evaluate(
                "(el) => el.tagName.toLowerCase()"
            )

            text = candidate.inner_text().strip()

            logger.debug(
                "[easy_apply][debug] "
                f"candidate #{index}: "
                f"tag={tag} text={text!r}"
            )

            control = _clickable_ancestor(
                candidate
            )

            if control is None:
                logger.debug(
                    "[easy_apply][debug] "
                    f"candidate #{index}: "
                    "no clickable ancestor"
                )
                continue

            control_tag = control.evaluate(
                "(el) => el.tagName.toLowerCase()"
            )

            aria = (
                control.get_attribute("aria-label")
                or ""
            )

            href = (
                control.get_attribute("href")
                or ""
            )

            role = (
                control.get_attribute("role")
                or ""
            )

            logger.debug(
                "[easy_apply][debug] "
                f"candidate #{index}: "
                f"clickable={control_tag} "
                f"aria={aria!r} "
                f"role={role!r} "
                f"href={href!r}"
            )

            # ------------------------------------------------
            # Strongest LinkedIn signal.
            # ------------------------------------------------

            aria_normalized = aria.strip().lower()

            if (
                "linkedin apply" in aria_normalized
                or aria_normalized
                == "linkedin apply to this job"
            ):
                return control

            # Don't immediately trust arbitrary <a> elements.
            # Prefer buttons or role=button as fallback.
            if control_tag == "button":
                fallback = control
                continue

            if role.lower() == "button":
                fallback = control
                continue

            # An anchor with href is lower confidence.
            if (
                control_tag == "a"
                and not href
            ):
                fallback = control

        except Exception as exc:
            logger.debug(
                "[easy_apply][debug] "
                f"candidate #{index} failed: "
                f"{type(exc).__name__}: {exc}"
            )

    return fallback


# ============================================================
# Open Easy Apply
# ============================================================


def open_easy_apply(
    page: Page,
) -> EasyApplyResult:
    """
    Click LinkedIn's Easy Apply control.

    This function only opens the application dialog.
    It does not fill the form.
    """

    # --------------------------------------------------------
    # Already open?
    # --------------------------------------------------------

    existing_dialog = get_open_dialog(page)

    if existing_dialog is not None:
        logger.info(
            "[easy_apply] Application dialog "
            "is already open."
        )

        return EasyApplyResult(
            found=True,
            opened=True,
            state=detect_application_state(page),
            message="Application dialog already open.",
        )

    logger.info("[easy_apply] Looking for Apply control...")

    control = find_apply_control(page)

    if control is None:
        logger.warning(
            "[easy_apply] No clickable Apply "
            "element found."
        )

        return EasyApplyResult(
            found=False,
            opened=False,
            state="job_details",
            message="Easy Apply not available.",
        )

    try:
        control.scroll_into_view_if_needed(timeout=5000)

        # ----------------------------------------------------
        # Click exactly once.
        # ----------------------------------------------------

        control.click(timeout=10_000)

        logger.info("[easy_apply] Apply clicked.")

    except Exception as exc:
        log_exception(logger, f"[easy_apply] Click failed: {type(exc).__name__}: {exc}", exc_info=True)

        return EasyApplyResult(
            found=True,
            opened=False,
            state="job_details",
            message=f"Apply click failed: {exc}",
        )

    # --------------------------------------------------------
    # Wait for application dialog.
    # --------------------------------------------------------

    try:
        page.locator(
            "dialog[open], div[role='dialog']"
        ).first.wait_for(
            state="visible",
            timeout=5000,
        )

    except PlaywrightTimeoutError:
        logger.warning(
            "[easy_apply] Apply clicked, "
            "but no dialog appeared."
        )

        return EasyApplyResult(
            found=True,
            opened=False,
            state=detect_application_state(page),
            message=(
                "Apply clicked but "
                "application dialog not detected."
            ),
        )

    # --------------------------------------------------------
    # Verify the correct dialog.
    # --------------------------------------------------------

    dialog = get_open_dialog(page)

    if dialog is None:
        return EasyApplyResult(
            found=True,
            opened=False,
            state="job_details",
            message="Dialog verification failed.",
        )

    state = detect_application_state(page)

    logger.info(
        "[easy_apply] Easy Apply dialog detected. "
        f"state={state}"
    )

    return EasyApplyResult(
        found=True,
        opened=True,
        state=state,
        message="Easy Apply dialog opened.",
    )


# ============================================================
# Form inspection
# ============================================================


def inspect_application_form(
    page: Page,
) -> FormState:
    """
    Inspect ONLY the active Easy Apply dialog.
    """

    dialog = get_open_dialog(page)

    if dialog is None:
        return FormState(
            state=detect_application_state(page),
            dialog=None,
        )

    try:
        inputs = dialog.locator(
            "input"
        ).count()

        selects = dialog.locator(
            "select"
        ).count()

        textareas = dialog.locator(
            "textarea"
        ).count()

        buttons = dialog.locator(
            "button"
        ).count()

        state = detect_application_state(page)

        logger.debug(
            "[form] "
            f"state={state} "
            f"inputs={inputs} "
            f"selects={selects} "
            f"textareas={textareas} "
            f"buttons={buttons}"
        )

        return FormState(
            state=state,
            dialog=dialog,
            inputs=inputs,
            selects=selects,
            textareas=textareas,
            buttons=buttons,
        )

    except Exception as exc:
        log_exception(logger, f"[form] Inspection failed: {type(exc).__name__}: {exc}", exc_info=True)

        return FormState(
            state="unknown",
            dialog=dialog,
        )


# ============================================================
# Form fields
# ============================================================


def get_form_fields(
    page: Page,
) -> list[dict]:
    """
    Extract useful metadata from the current application form.

    Only the active application dialog is inspected.
    """

    dialog = get_open_dialog(page)

    if dialog is None:
        return []

    fields: list[dict] = []

    selectors = (
        "input",
        "textarea",
        "select",
    )

    for selector in selectors:

        locator = dialog.locator(
            selector
        )

        try:
            count = locator.count()
        except Exception:
            continue

        for index in range(count):

            element = locator.nth(index)

            try:
                if not element.is_visible():
                    continue

                tag = element.evaluate(
                    "(el) => el.tagName.toLowerCase()"
                )

                field_type = (
                    element.get_attribute("type")
                    or ""
                )

                name = (
                    element.get_attribute("name")
                    or ""
                )

                aria = (
                    element.get_attribute("aria-label")
                    or ""
                )

                placeholder = (
                    element.get_attribute("placeholder")
                    or ""
                )

                if tag in {
                    "input",
                    "textarea",
                }:
                    try:
                        value = element.input_value()
                    except Exception:
                        value = ""
                else:
                    value = ""

                required_attr = (
                    element.get_attribute("required")
                )

                aria_required = (
                    element.get_attribute(
                        "aria-required"
                    )
                    or ""
                ).lower()

                required = (
                    required_attr is not None
                    or aria_required == "true"
                )

                fields.append(
                    {
                        "index": len(fields),
                        "tag": tag,
                        "type": field_type,
                        "name": name,
                        "aria": aria,
                        "placeholder": placeholder,
                        "value": value,
                        "required": required,
                    }
                )

            except Exception:
                continue

    return fields


# ============================================================
# Navigation controls
# ============================================================


def _normalize_text(
    value: object,
) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(value or "").strip().lower(),
    )


def _find_clickable_text_control(
    root: Locator,
    texts: tuple[str, ...],
    *,
    exact: bool = True,
) -> Optional[Locator]:
    """
    Find a visible, enabled clickable control inside the
    active Easy Apply dialog.

    Optimized for LinkedIn:
    - Prefer button / role=button.
    - Avoid scanning every div/span unless necessary.
    - Never wait for the control to appear.
    """

    targets = {
        _normalize_text(text)
        for text in texts
        if _normalize_text(text)
    }

    if not targets:
        return None

    # --------------------------------------------------------
    # 1. Native buttons
    # --------------------------------------------------------

    try:
        buttons = root.locator(
            "button, [role='button']"
        )

        count = buttons.count()

        for index in range(count):
            button = buttons.nth(index)

            try:
                if not button.is_visible():
                    continue

                if not button.is_enabled():
                    continue
            except Exception:
                continue

            try:
                text = _normalize_text(
                    button.inner_text(
                        timeout=300
                    )
                )
            except Exception:
                continue

            if not text:
                continue

            if exact:
                if text in targets:
                    return button
            else:
                if any(
                    target in text
                    for target in targets
                ):
                    return button

    except Exception:
        pass

    # --------------------------------------------------------
    # 2. Links / other clickable controls
    # --------------------------------------------------------

    try:
        controls = root.locator(
            "a, [role='link'], [role='menuitem']"
        )

        count = controls.count()

        for index in range(count):
            control = controls.nth(index)

            try:
                if not control.is_visible():
                    continue
            except Exception:
                continue

            try:
                text = _normalize_text(
                    control.inner_text(
                        timeout=300
                    )
                )
            except Exception:
                continue

            if not text:
                continue

            if exact:
                matched = text in targets
            else:
                matched = any(
                    target in text
                    for target in targets
                )

            if not matched:
                continue

            try:
                if not control.is_enabled():
                    continue
            except Exception:
                pass

            return control

    except Exception:
        pass

    # --------------------------------------------------------
    # 3. Targeted text fallback
    #
    # Do NOT scan every div/span in the dialog.
    # Search only for text matching our target.
    # --------------------------------------------------------

    for target in targets:

        try:
            if exact:
                candidates = root.get_by_text(
                    target,
                    exact=True,
                )
            else:
                candidates = root.get_by_text(
                    target,
                    exact=False,
                )

            count = candidates.count()

        except Exception:
            continue

        for index in range(count):

            node = candidates.nth(index)

            try:
                if not node.is_visible():
                    continue
            except Exception:
                continue

            # First try the node itself.
            try:
                tag = node.evaluate(
                    "el => el.tagName.toLowerCase()"
                )

                if tag in {
                    "button",
                    "a",
                }:
                    try:
                        if node.is_enabled():
                            return node
                    except Exception:
                        return node
            except Exception:
                pass

            # Then find the nearest clickable ancestor.
            try:
                parent = node.locator(
                    """
                    xpath=ancestor::*[
                        self::button
                        or self::a
                        or @role='button'
                        or @role='link'
                        or @role='menuitem'
                    ][1]
                    """
                ).first

                if parent.count() == 0:
                    continue

                if not parent.is_visible():
                    continue

                try:
                    if not parent.is_enabled():
                        continue
                except Exception:
                    pass

                return parent

            except Exception:
                continue

    return None

def _get_application_dialog_or_log(
    page: Page,
) -> Optional[Locator]:

    started = time.monotonic()

    dialog = get_open_dialog(page)
    elapsed = time.monotonic() - started

    logger.debug(
        "[easy_apply][timing] "
        f"get_open_dialog={elapsed:.3f}s"
    )

    if dialog is None:
        logger.debug("[easy_apply] No active application dialog.")

    return dialog


def find_next_button(
    page: Page,
) -> Optional[Locator]:

    logger.debug("[easy_apply] Looking for Next control...")

    dialog = _get_application_dialog_or_log(page)

    if dialog is None:
        return None

    # Fast path: native button.
    for text in ("Next", "Continue"):

        try:
            button = dialog.get_by_role("button", name=text, exact=True)

            if button.count() > 0:
                button = button.first

                if button.is_visible() and button.is_enabled():
                    logger.debug("[easy_apply] Next control found.")
                    return button

        except Exception:
            pass

    # Existing fallback.
    return _find_clickable_text_control(
        dialog,
        ("next", "continue"),
        exact=True,
    )


def find_review_button(
    page: Page,
) -> Optional[Locator]:

    logger.debug("[easy_apply] Looking for Review control...")

    dialog = _get_application_dialog_or_log(page)

    if dialog is None:
        return None

    for text in (
        "Review",
        "Review application",
        "Preview",
        "Review your application",
        "Review and submit",
    ):
        try:
            button = dialog.get_by_role(
                "button",
                name=text,
                exact=True,
            )

            if button.count() > 0:

                button = button.first

                if button.is_visible() and button.is_enabled():
                    logger.debug("[easy_apply] Review control found.")
                    return button

        except Exception:
            pass

    return _find_clickable_text_control(
        dialog,
        (
            "review",
            "review application",
            "preview",
            "review your application",
            "review and submit",
        ),
        exact=False,
    )

# ============================================================
# Final Submit Button Detection
# ============================================================

# Known legitimate final-submit labels (normalized)
_FINAL_SUBMIT_LABELS = (
    "submit",
    "submit application",
    "review and submit",
    "review & submit",
    "submit application now",
)

# Labels that indicate a "go to review" button, NOT a final submit
_REVIEW_NAVIGATION_LABELS = (
    "review",
    "review application",
    "preview",
    "review your application",
)

# Negative labels that must be rejected
_NEGATIVE_SUBMIT_LABELS = (
    "submit feedback",
    "submit a comment",
    "submit search",
    "submit job",
    "submit review",
    "send message",
    "send inquiry",
    "apply for",
    "apply now",
    "apply here",
    "dismiss",
    "close",
    "cancel",
    "back",
    "previous",
    "discard",
    "skip",
    "not now",
    "maybe later",
    "save",
    "save for later",
)


def _normalize_label(text: str) -> str:
    """
    Normalize a button label for comparison.

    - trim whitespace
    - lowercase
    - collapse repeated spaces
    - normalize & vs and
    - remove harmless punctuation
    """
    if not text:
        return ""
    normalized = re.sub(r"\s+", " ", str(text).strip().lower())
    normalized = normalized.replace("&", "and")
    normalized = re.sub(r"[.,;:]+$", "", normalized)
    return normalized


def _is_negative_label(text: str) -> bool:
    """Check if label is a known negative (non-submit) action."""
    normalized = _normalize_label(text)
    return any(neg in normalized for neg in _NEGATIVE_SUBMIT_LABELS)


def _candidate_score(
    button: Locator,
    text: str,
    aria_label: str | None,
    accessible_name: str | None,
) -> tuple[int, dict]:
    """
    Score a submit button candidate.

    Returns (score, evidence_dict). Higher score = better candidate.

    Scoring precedence:
    1. Exact known final-submit label match (via accessible name or text)
    2. Exact aria-label match
    3. Known review-dialog context
    4. Application-modal containment
    5. Visible
    6. Enabled
    7. Strong semantic match (contains known submit term)
    8. Weak text match (generic "submit" only)
    """
    evidence = {
        "matched_text": False,
        "matched_aria": False,
        "exact_label": False,
        "review_context": False,
        "visible": False,
        "enabled": False,
        "candidate_text": text,
        "candidate_aria": aria_label,
        "candidate_accessible": accessible_name,
    }

    score = 0

    # Visibility and enabled are prerequisites
    try:
        evidence["visible"] = button.is_visible()
        evidence["enabled"] = button.is_enabled()
    except Exception:
        evidence["visible"] = False
        evidence["enabled"] = False

    if not evidence["visible"] or not evidence["enabled"]:
        return -100, evidence  # Disqualified

    normalized_text = _normalize_label(text)
    normalized_aria = _normalize_label(aria_label) if aria_label else ""
    normalized_accessible = _normalize_label(accessible_name) if accessible_name else ""

    # Check all text sources for exact known labels
    all_sources = [
        ("text", normalized_text),
        ("aria", normalized_aria),
        ("accessible", normalized_accessible),
    ]

    # 1. Exact known final-submit label (highest priority)
    # Prioritize more specific labels over generic "submit"
    label_priority = {
        "submit application now": 110,
        "review and submit": 105,
        "review & submit": 105,
        "submit application": 100,
        "submit": 90,
    }

    for source_name, source_value in all_sources:
        if source_value in label_priority:
            evidence[f"matched_{source_name}"] = True
            evidence["exact_label"] = True
            score += label_priority[source_value]
            break

    # 2. Exact aria-label match for known submit terms
    if not evidence["matched_aria"] and normalized_aria in label_priority:
        evidence["matched_aria"] = True
        evidence["exact_label"] = True
        score += label_priority[normalized_aria] - 5  # Slightly lower than text match

    # 3. Strong semantic match: contains known submit terms
    # Prefer "review and submit" pattern over generic "submit"
    strong_terms = ("review and submit", "review & submit", "submit application")
    for term in strong_terms:
        for source_name, source_value in all_sources:
            if term in source_value:
                if source_name == "aria":
                    evidence["matched_aria"] = True
                elif source_name == "text":
                    evidence["matched_text"] = True
                score += 50
                break
        if score >= 50:
            break

    # 4. Generic "submit" term (lower priority)
    if score < 50:
        for source_name, source_value in all_sources:
            if "submit" in source_value:
                if source_name == "aria":
                    evidence["matched_aria"] = True
                elif source_name == "text":
                    evidence["matched_text"] = True
                score += 20
                break

    # 5. Penalize review navigation buttons (not final submit)
    # Buttons that say just "Review", "Preview" etc. without "Submit" are for navigating TO review page
    review_nav_terms = ("review", "preview", "review your application", "review application")
    for source_name, source_value in all_sources:
        if source_value in _REVIEW_NAVIGATION_LABELS:
            score -= 50
            evidence["is_review_navigation"] = True
            break

    # 6. Review context bonus (button appears on review page)
    # Only give bonus if it's not a review navigation button
    if not evidence.get("is_review_navigation", False):
        try:
            # Check if we're in a review-like context
            dialog = button.locator("xpath=ancestor::dialog[1] | ancestor::*[@role='dialog'][1]")
            if dialog.count() > 0:
                dialog_text = _normalize_label(dialog.first.inner_text(timeout=300))
                if any(term in dialog_text for term in ("review", "preview")):
                    evidence["review_context"] = True
                    score += 15
        except Exception:
            pass

    # 7. Application modal containment (already scoped to dialog, but verify)
    score += 10

    return score, evidence


def find_submit_button(
    page: Page,
) -> Optional[Locator]:
    """
    Find the final submission control INSIDE the application dialog.

    Supports LinkedIn's final review page variants:
        - Submit
        - Submit application
        - Review and submit
        - Review & submit
        - Submit application now

    Detection strategy:
        1. Exact accessible button name (role=button, name match)
        2. Exact visible button text
        3. aria-label / accessible name
        4. Nested span text content
        5. Generic clickable-text matcher (fallback)

    Returns the best-ranked candidate or None if ambiguous/not found.
    Never searches the underlying LinkedIn job page.
    """

    logger.debug("[easy_apply] Looking for Submit control...")

    dialog = _get_application_dialog_or_log(page)

    if dialog is None:
        logger.debug("[easy_apply] No application dialog found.")
        return None

    candidates: list[tuple[int, Locator, dict]] = []

    try:
        buttons = dialog.locator("button, [role='button']")
        count = buttons.count()

        for index in range(count):
            button = buttons.nth(index)

            try:
                if not button.is_visible():
                    continue
                if not button.is_enabled():
                    continue
            except Exception:
                continue

            # Get visible text
            try:
                text = _normalize_label(button.inner_text(timeout=500))
            except Exception:
                text = ""

            # Get aria-label
            try:
                aria_label = button.get_attribute("aria-label")
            except Exception:
                aria_label = None

            # Get accessible name (Playwright's get_by_role uses this)
            try:
                accessible_name = button.get_attribute("aria-labelledby")
                if accessible_name:
                    # Resolve aria-labelledby to actual text
                    try:
                        labelled_by = page.locator(f"#{accessible_name}").first
                        if labelled_by.count() > 0:
                            accessible_name = _normalize_label(labelled_by.inner_text(timeout=300))
                        else:
                            accessible_name = None
                    except Exception:
                        accessible_name = None
                else:
                    # Try to compute accessible name from button content
                    accessible_name = text
            except Exception:
                accessible_name = None

            # Skip negative labels
            if _is_negative_label(text) or _is_negative_label(aria_label or "") or _is_negative_label(accessible_name or ""):
                logger.debug(f"[easy_apply] Rejected negative submit candidate: text={text!r} aria={aria_label!r}")
                continue

            # Score the candidate
            score, evidence = _candidate_score(button, text, aria_label, accessible_name)

            if score > 0:
                candidates.append((score, button, evidence))
                logger.debug(
                    f"[easy_apply] Submit candidate: score={score} "
                    f"text={text!r} aria={aria_label!r} evidence={evidence}"
                )

    except Exception as exc:
        logger.debug(f"[easy_apply] Submit candidate enumeration error: {exc}")

    if not candidates:
        logger.debug("[easy_apply] Submit control not found (no valid candidates).")
        return None

    # Sort by score descending
    candidates.sort(key=lambda x: x[0], reverse=True)

    # Check for ambiguity: top two candidates with same/close score
    if len(candidates) >= 2:
        top_score = candidates[0][0]
        second_score = candidates[1][0]
        # Allow clicking if top candidate is significantly better
        if top_score == second_score or (top_score - second_score) < 10:
            logger.warning(
                f"[easy_apply] AMBIGUOUS submit buttons: "
                f"top_score={top_score} second_score={second_score} "
                f"candidates={len(candidates)}. NOT clicking."
            )
            return None

    best_button = candidates[0][1]
    best_evidence = candidates[0][2]

    logger.info(
        f"[easy_apply] Submit control selected: "
        f"score={candidates[0][0]} text={best_evidence['candidate_text']!r} "
        f"aria={best_evidence['candidate_aria']!r} evidence={best_evidence}"
    )

    return best_button


def find_submit_button_with_evidence(
    page: Page,
) -> tuple[Optional[Locator], dict]:
    """
    Find the final submission control and return evidence.

    Returns:
        (button_locator, evidence_dict) or (None, evidence_dict)

    Evidence dict contains:
        - candidate_count: number of valid candidates found
        - selected_evidence: evidence for the selected button (if any)
        - all_candidates: list of all candidate evidence
        - reason_rejected: reason if no button selected
    """
    logger.debug("[easy_apply] Looking for Submit control (with evidence)...")

    dialog = _get_application_dialog_or_log(page)

    if dialog is None:
        logger.debug("[easy_apply] No application dialog found.")
        return None, {
            "candidate_count": 0,
            "selected_evidence": None,
            "all_candidates": [],
            "reason_rejected": "no_dialog",
        }

    candidates: list[tuple[int, Locator, dict]] = []

    try:
        buttons = dialog.locator("button, [role='button']")
        count = buttons.count()

        for index in range(count):
            button = buttons.nth(index)

            try:
                if not button.is_visible():
                    continue
                if not button.is_enabled():
                    continue
            except Exception:
                continue

            try:
                text = _normalize_label(button.inner_text(timeout=500))
            except Exception:
                text = ""

            try:
                aria_label = button.get_attribute("aria-label")
            except Exception:
                aria_label = None

            try:
                accessible_name = button.get_attribute("aria-labelledby")
                if accessible_name:
                    try:
                        labelled_by = page.locator(f"#{accessible_name}").first
                        if labelled_by.count() > 0:
                            accessible_name = _normalize_label(labelled_by.inner_text(timeout=300))
                        else:
                            accessible_name = None
                    except Exception:
                        accessible_name = None
                else:
                    accessible_name = text
            except Exception:
                accessible_name = None

            # Log ALL buttons for diagnostics
            logger.info(f"  [diag] Button {index}: text={text!r} aria={aria_label!r} accessible={accessible_name!r}")

            if _is_negative_label(text) or _is_negative_label(aria_label or "") or _is_negative_label(accessible_name or ""):
                logger.info(f"  [diag] Rejected negative: text={text!r} aria={aria_label!r}")
                continue

            score, evidence = _candidate_score(button, text, aria_label, accessible_name)

            if score > 0:
                candidates.append((score, button, evidence))
                logger.debug(
                    f"[easy_apply] Submit candidate: score={score} "
                    f"text={text!r} aria={aria_label!r} evidence={evidence}"
                )
            else:
                logger.debug(f"[easy_apply] Rejected low score: score={score} text={text!r} aria={aria_label!r}")

    except Exception as exc:
        logger.debug(f"[easy_apply] Submit candidate enumeration error: {exc}")

    # Diagnostic: log all buttons found (even rejected ones)
    logger.debug(f"[easy_apply] Submit detection complete. Total buttons checked: {count}, valid candidates: {len(candidates)}")
    for c in candidates:
        logger.debug(f"  Candidate: score={c[0]} text={c[2]['candidate_text']!r} aria={c[2]['candidate_aria']!r}")

    all_evidence = [c[2] for c in candidates]

    if not candidates:
        logger.debug("[easy_apply] Submit control not found (no valid candidates).")
        return None, {
            "candidate_count": 0,
            "selected_evidence": None,
            "all_candidates": all_evidence,
            "reason_rejected": "no_valid_candidates",
        }

    candidates.sort(key=lambda x: x[0], reverse=True)

    if len(candidates) >= 2:
        top_score = candidates[0][0]
        second_score = candidates[1][0]
        # Allow clicking if top candidate is significantly better
        if top_score == second_score or (top_score - second_score) < 10:
            logger.warning(
                f"[easy_apply] AMBIGUOUS submit buttons: "
                f"top_score={top_score} second_score={second_score} "
                f"candidates={len(candidates)}. NOT clicking."
            )
            return None, {
                "candidate_count": len(candidates),
                "selected_evidence": None,
                "all_candidates": all_evidence,
                "reason_rejected": "ambiguous",
            }

    best_button = candidates[0][1]
    best_evidence = candidates[0][2]

    logger.info(
        f"[easy_apply] Submit control selected: "
        f"score={candidates[0][0]} text={best_evidence['candidate_text']!r} "
        f"aria={best_evidence['candidate_aria']!r} evidence={best_evidence}"
    )

    return best_button, {
        "candidate_count": len(candidates),
        "selected_evidence": best_evidence,
        "all_candidates": all_evidence,
        "reason_rejected": None,
    }
# ============================================================
# Final submission
# ============================================================


def _submission_confirmed(
    page: Page,
) -> bool:
    """
    Verify that LinkedIn has actually confirmed the application.

    A submit click alone is never treated as success.
    """
    try:
        if detect_application_state(page) == "submitted":
            return True
    except Exception:
        pass

    # Also inspect the active dialog directly. This catches
    # confirmation wording even when state detection is conservative.
    try:
        dialog = get_open_dialog(page)

        if dialog is None:
            return False

        text = _dialog_text(dialog)

        success_terms = (
            "application submitted",
            "your application was submitted",
            "application has been submitted",
            "you've applied",
            "you have applied",
            "application sent",
            "application was sent",
            "successfully submitted",
        )

        return any(
            term in text
            for term in success_terms
        )

    except Exception:
        return False


def _collect_confirmation_evidence(page: Page) -> list[str]:
    """
    Collect structured confirmation evidence from the page.

    Returns a list of safe evidence identifiers (never raw text).
    """
    evidence: list[str] = []

    try:
        # Signal 1: Application state detector says submitted
        if detect_application_state(page) == "submitted":
            evidence.append("detector_submitted")
    except Exception:
        pass

    try:
        dialog = get_open_dialog(page)

        if dialog is not None:
            text = _dialog_text(dialog)

            # Signal 2: Explicit success message in dialog
            success_terms = (
                "application submitted",
                "your application was submitted",
                "application has been submitted",
                "you've applied",
                "you have applied",
                "application sent",
                "application was sent",
                "successfully submitted",
            )

            if any(term in text for term in success_terms):
                evidence.append("explicit_success_message")

            # Signal 3: Confirmation heading/UI
            confirm_headings = (
                "application confirmed",
                "submission confirmed",
                "thank you for applying",
                "your application has been received",
            )
            if any(term in text for term in confirm_headings):
                evidence.append("confirmation_heading")

    except Exception:
        pass

    try:
        # Signal 4: URL/state change to success page
        url = page.url.lower()
        if any(term in url for term in ("/jobs/apply/success", "/jobs/apply/confirm")):
            evidence.append("success_url")
    except Exception:
        pass

    try:
        # Signal 5: Application status indicator in UI
        status_indicators = page.locator(
            "[data-test-application-status], "
            ".application-status, "
            "[aria-label*='application status']"
        )
        if status_indicators.count() > 0:
            for i in range(status_indicators.count()):
                try:
                    indicator_text = _normalize_text(
                        status_indicators.nth(i).inner_text(timeout=500)
                    )
                    if any(term in indicator_text for term in (
                        "submitted", "applied", "confirmed"
                    )):
                        evidence.append("status_indicator")
                        break
                except Exception:
                    continue
    except Exception:
        pass

    return evidence


def _confirmation_result_from_evidence(evidence: list[str]) -> str:
    """
    Determine confirmation result from collected evidence.

    Strong evidence -> CONFIRMED
    Weak/ambiguous -> NEEDS_REVIEW
    No evidence -> FAILED
    """
    strong_evidence = {
        "detector_submitted",
        "explicit_success_message",
        "confirmation_heading",
        "success_url",
        "status_indicator",
    }

    if evidence and any(e in strong_evidence for e in evidence):
        return "CONFIRMED"
    elif evidence:
        return "NEEDS_REVIEW"
    else:
        return "FAILED"


def _wait_for_submission_confirmation(
    page: Page,
    timeout_ms: int = 10_000,
) -> tuple[bool, list[str]]:
    """
    Poll for a real submission confirmation.

    Returns (confirmed, evidence_list).
    """
    deadline = (
        time.monotonic()
        + timeout_ms / 1000
    )

    while time.monotonic() < deadline:

        evidence = _collect_confirmation_evidence(page)
        result = _confirmation_result_from_evidence(evidence)

        if result == "CONFIRMED":
            return True, evidence

        try:
            page.wait_for_timeout(300)
        except Exception:
            return False, evidence

    # Final check
    evidence = _collect_confirmation_evidence(page)
    result = _confirmation_result_from_evidence(evidence)
    return result == "CONFIRMED", evidence


def submit_application(
    page: Page,
    auto_submit: bool = False,
) -> EasyApplyResult:
    """
    Submit the application only when explicitly enabled.

    auto_submit=False:
        Stop at review.

    auto_submit=True:
        Click the final Submit Application button and wait for
        deterministic confirmation before reporting success.
    """

    state = detect_application_state(page)

    # A submitted state should never attempt another click.
    if state == "submitted":
        return EasyApplyResult(
            found=True,
            opened=True,
            state="submitted",
            message="Application already submitted.",
        )

    if state != "review":
        return EasyApplyResult(
            found=False,
            opened=True,
            state=state,
            message=(
                "Application is not at "
                "review stage."
            ),
        )

    button = find_submit_button(page)

    if button is None:
        return EasyApplyResult(
            found=False,
            opened=True,
            state="review",
            message=(
                "Final Submit Application "
                "button not found."
            ),
        )

    # Verify the actual control before clicking.
    try:
        if not button.is_visible():
            return EasyApplyResult(
                found=True,
                opened=True,
                state="review",
                message=(
                    "Submit Application control "
                    "is not visible."
                ),
            )

        if not button.is_enabled():
            return EasyApplyResult(
                found=True,
                opened=True,
                state="review",
                message=(
                    "Submit Application control "
                    "is disabled."
                ),
            )
    except Exception as exc:
        return EasyApplyResult(
            found=True,
            opened=True,
            state="review",
            message=(
                "Could not verify Submit Application "
                f"control: {type(exc).__name__}: {exc}"
            ),
        )

    if not auto_submit:
        logger.info(
            "[submit] Review reached; "
            "auto_submit=False."
        )

        return EasyApplyResult(
            found=True,
            opened=True,
            state="review",
            message=(
                "Application ready for submission."
            ),
        )

    try:
        logger.info(
            "[submit] Clicking final "
            "Submit Application..."
        )

        button.scroll_into_view_if_needed(timeout=5000)
        button.click(timeout=10_000)

    except Exception as exc:
        log_exception(logger, f"Submit failed: {exc}", exc_info=True)
        return EasyApplyResult(
            found=True,
            opened=True,
            state="review",
            message=(f"Submit failed: {exc}"),
        )

    logger.info(
        "[submit] Submit Application clicked; "
        "waiting for confirmation..."
    )

    confirmed, evidence = _wait_for_submission_confirmation(page, timeout_ms=10_000)

    if confirmed:
        logger.info("[submit] Application submitted.")

        return EasyApplyResult(
            found=True,
            opened=True,
            state="submitted",
            message="Application submitted.",
            confirmation_evidence=evidence,
        )

    final_state = detect_application_state(page)

    logger.warning(
        "[submit] Submit clicked, "
        f"but confirmation state={final_state} "
        f"evidence={evidence}"
    )

    return EasyApplyResult(
        found=True,
        opened=True,
        state=final_state,
        message=(
            "Submit clicked but "
            "submission confirmation "
            "was not detected."
        ),
        confirmation_evidence=evidence,
    )


# ============================================================
# Compatibility wrappers
# ============================================================


def click_easy_apply(
    page: Page,
) -> bool:
    """
    Compatibility wrapper used by application.py.

    Returns True when Easy Apply was successfully opened.
    """

    result = open_easy_apply(
        page
    )

    return (
        result.found
        and result.opened
        and result.state in {
            "application_form",
            "review",
        }
    )


def is_review_page(
    page: Page,
) -> bool:
    """
    Determine whether the current application dialog is at the
    final review/submission stage.

    Primary signal:
        A visible, enabled Submit Application control.

    Secondary signal:
        Strong review wording plus a submit control.

    This intentionally does not require a particular LinkedIn
    heading because LinkedIn changes review-page wording over time.
    """

    try:
        dialog = get_open_dialog(page)

        if dialog is None:
            return False

        # Strongest deterministic signal: the final submit control
        # exists inside the active application dialog.
        submit = find_submit_button(page)

        if submit is not None:
            return True

        text = _dialog_text(dialog)

        if not text:
            return False

        review_terms = (
            "review your application",
            "review application",
            "review and submit",
            "check your application",
            "review before submitting",
            "application review",
        )

        has_review_text = any(
            term in text
            for term in review_terms
        )

        # Review wording by itself is not enough; require the
        # final submit control as well.
        if not has_review_text:
            return False

        submit = find_submit_button(page)

        return submit is not None

    except Exception:
        return False


def is_easy_apply_dialog_open(
    page: Page,
) -> bool:
    """
    Return True if an Easy Apply/application dialog
    is currently visible.
    """

    return (
        get_open_dialog(page)
        is not None
    )


# ============================================================
# Optional diagnostics
# ============================================================


def debug_application_dialog(
    page: Page,
) -> None:
    """
    Print useful diagnostics for the active application dialog.

    This is intentionally read-only.
    """

    dialog = get_open_dialog(
        page
    )

    print(
        "[easy_apply][debug] "
        f"dialog={'FOUND' if dialog else 'NONE'}"
    )

    if dialog is None:
        return

    try:
        print(
            "[easy_apply][debug] "
            f"dialog_text={_dialog_text(dialog)[:1000]!r}"
        )
    except Exception:
        pass

    try:
        buttons = dialog.locator(
            "button"
        )

        for index in range(
            buttons.count()
        ):
            button = buttons.nth(index)

            try:
                if not button.is_visible():
                    continue

                text = _normalize_text(
                    button.inner_text()
                )

                aria = (
                    button.get_attribute(
                        "aria-label"
                    )
                    or ""
                )

                disabled = (
                    not button.is_enabled()
                )

                print(
                    "[easy_apply][debug] "
                    f"button#{index} "
                    f"text={text!r} "
                    f"aria={aria!r} "
                    f"disabled={disabled}"
                )

            except Exception:
                continue

    except Exception:
        pass