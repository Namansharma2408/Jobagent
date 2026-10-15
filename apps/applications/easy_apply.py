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


def detect_application_state(page) -> str:
    """
    Detect the current Easy Apply workflow state conservatively.

    Returns:
        "submitted"
        "review"
        "application_form"
        "not_open"
        "unknown"
    """

    try:
        if security_check(page):
            return "security"
    except Exception:
        pass

    dialog = get_open_dialog(page)

    if dialog is None:
        return "not_open"

    # ------------------------------------------------------------
    # Submitted state
    # ------------------------------------------------------------

    try:
        body_text = (
            page.locator("body")
            .inner_text(timeout=1500)
            or ""
        ).lower()
    except Exception:
        body_text = ""

    submitted_terms = (
        "application submitted",
        "your application was submitted",
        "application has been submitted",
        "application successfully submitted",
    )

    if any(
        term in body_text
        for term in submitted_terms
    ):
        return "submitted"

    # ------------------------------------------------------------
    # Final-submit / review state
    # ------------------------------------------------------------

    final_submit = find_submit_button(page)

    if final_submit is not None:
        return "review"

    # ------------------------------------------------------------
    # Application form
    # ------------------------------------------------------------

    try:
        fields = dialog.locator(
            "input, textarea, select, [role='combobox']"
        )

        if fields.count() > 0:
            return "application_form"
    except Exception:
        pass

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
    Find the actual clickable LinkedIn Apply / Easy Apply control.

    This function is intentionally tolerant because LinkedIn can render
    the control as a button, role=button, link, or clickable element
    containing an Apply/Easy Apply label.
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

    for index, candidate in enumerate(candidates):
        try:
            tag = candidate.evaluate(
                "(el) => el.tagName.toLowerCase()"
            )

            text = candidate.inner_text().strip()

            control = _clickable_ancestor(candidate)

            if control is None:
                logger.debug(
                    "[easy_apply][debug] "
                    f"candidate #{index}: no clickable ancestor"
                )
                continue

            control_tag = control.evaluate(
                "(el) => el.tagName.toLowerCase()"
            )

            aria = (
                control.get_attribute("aria-label")
                or ""
            ).strip().lower()

            role = (
                control.get_attribute("role")
                or ""
            ).strip().lower()

            href = (
                control.get_attribute("href")
                or ""
            )

            logger.debug(
                "[easy_apply][debug] "
                f"candidate #{index}: "
                f"text={text!r} "
                f"control_tag={control_tag!r} "
                f"aria={aria!r} "
                f"role={role!r} "
                f"href={href!r}"
            )

            try:
                if not control.is_visible():
                    continue

                if not control.is_enabled():
                    continue
            except Exception:
                continue

            # Strong LinkedIn-specific signal.
            if (
                "linkedin apply" in aria
                or "easy apply" in aria
            ):
                return control

            # Any real button is acceptable when its text was already
            # matched as Apply / Easy Apply.
            if control_tag == "button":
                return control

            # ARIA button/link controls are also valid.
            if role in {"button", "link", "menuitem"}:
                return control

            # Anchors are valid too. Do not reject them just because
            # they have an href.
            if control_tag == "a":
                return control

        except Exception as exc:
            logger.debug(
                "[easy_apply][debug] "
                f"candidate #{index} failed: "
                f"{type(exc).__name__}: {exc}"
            )

    return None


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

    # --------------------------------------------------------
    # Find Apply control
    # --------------------------------------------------------

    logger.info("[easy_apply] Looking for Apply control...")

    control = None

    # LinkedIn may render the Apply button slightly after the
    # job-details page becomes available, so retry briefly.
    for attempt in range(1, 6):
        control = find_apply_control(page)

        if control is not None:
            logger.debug(
                f"[easy_apply] Apply control found "
                f"on attempt {attempt}/5."
            )
            break

        logger.debug(
            f"[easy_apply] Apply control not found "
            f"(attempt {attempt}/5)."
        )

        try:
            page.wait_for_timeout(500)
        except Exception:
            break

    if control is None:
        logger.warning(
            "[easy_apply] No clickable Apply "
            "element found after retries."
        )

        return EasyApplyResult(
            found=False,
            opened=False,
            state="job_details",
            message="Easy Apply control not found.",
        )

    # --------------------------------------------------------
    # Click Apply
    # --------------------------------------------------------

    try:
        control.scroll_into_view_if_needed(
            timeout=5000
        )

        # Click exactly once.
        control.click(
            timeout=10_000
        )

        logger.info(
            "[easy_apply] Apply clicked."
        )

    except Exception as exc:
        log_exception(
            logger,
            (
                "[easy_apply] Click failed: "
                f"{type(exc).__name__}: {exc}"
            ),
            exc_info=True,
        )

        return EasyApplyResult(
            found=True,
            opened=False,
            state="job_details",
            message=f"Apply click failed: {exc}",
        )

    # --------------------------------------------------------
    # Wait for application dialog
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
    # Verify the correct application dialog
    # --------------------------------------------------------

    dialog = get_open_dialog(page)

    if dialog is None:
        logger.warning(
            "[easy_apply] Dialog appeared, "
            "but application dialog verification failed."
        )

        return EasyApplyResult(
            found=True,
            opened=False,
            state="job_details",
            message="Dialog verification failed.",
        )

    # --------------------------------------------------------
    # Phase 5 item 33: dialog-open readiness. The dialog shell may
    # appear before React mounts the first control; scanning
    # immediately yields "no form fields" on a healthy application.
    # Poll for the first interactive control before reporting open.
    # An empty dialog afterwards still flows to needs_review (HITL),
    # never to a silent failure.
    # --------------------------------------------------------

    try:
        from apps.configs.models import get_dialog_open_timeout_ms
    except Exception:
        get_dialog_open_timeout_ms = None  # type: ignore[assignment]

    _ready_timeout = 5000
    if callable(get_dialog_open_timeout_ms):
        try:
            _ready_timeout = int(get_dialog_open_timeout_ms())
        except Exception:
            _ready_timeout = 5000

    import time as _time

    _deadline = _time.monotonic() + _ready_timeout / 1000
    _ready = False
    while _time.monotonic() < _deadline:
        try:
            for selector in (
                "input:not([type='hidden']), textarea, select, "
                "[role='combobox'], [role='spinbutton'], "
                "[role='checkbox'], [role='radio']"
            ).split(", "):
                controls = dialog.locator(selector)
                for index in range(controls.count()):
                    if controls.nth(index).is_visible():
                        _ready = True
                        break
                if _ready:
                    break
            if _ready:
                break
        except Exception:
            break
        try:
            page.wait_for_timeout(250)
        except Exception:
            break

    if not _ready:
        logger.warning(
            "[easy_apply] CODE=DIALOG_OPEN_TIMEOUT Dialog verified "
            "but no visible form fields rendered within %sms; "
            "proceeding to scan (empty form routes to HITL).",
            _ready_timeout,
        )

    # --------------------------------------------------------
    # Determine current state
    # --------------------------------------------------------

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


def find_review_button(page):
    """
    Find the application workflow's Review control.

    Only exact review-navigation labels are accepted.
    Generic substring matching is intentionally avoided because
    unrelated controls such as "Review Job Post" can appear in
    the Easy Apply dialog.
    """

    dialog = get_open_dialog(page)

    if dialog is None:
        return None

    exact_labels = (
        "Review",
        "Review application",
        "Preview",
        "Review your application",
        "Review and submit",
    )

    for label in exact_labels:
        try:
            button = dialog.get_by_role(
                "button",
                name=label,
                exact=True,
            )

            if button.count() > 0:
                candidate = button.first

                if candidate.is_visible() and candidate.is_enabled():
                    return candidate

        except Exception:
            continue

    return None


# ============================================================
# Final Submit Button Detection
# ============================================================

# Known legitimate final-submit labels (normalized).
# Phase 1 item 13: "review and submit" is a NAVIGATION button to the
# review step on LinkedIn, not a final submission. Clicking it early
# skips form pages. Final submit requires an explicit submit label
# AND review-state context (enforced in submit_application).
_FINAL_SUBMIT_LABELS = (
    "submit",
    "submit application",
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
    node,
    *,
    dialog=None,
) -> tuple[int, dict[str, object]]:
    """
    Score a possible final-submission control.

    Only genuine final application submission controls receive
    a positive score. Navigation buttons such as Next, Continue,
    Review, or Review Job Post score zero.
    """

    evidence = {
        "matched_text": False,
        "matched_aria": False,
        "exact_label": False,
        "review_context": False,
        "visible": False,
        "enabled": False,
        "candidate_text": "",
        "candidate_aria": None,
        "candidate_accessible": "",
    }

    try:
        if not node.is_visible():
            return 0, evidence

        evidence["visible"] = True
    except Exception:
        return 0, evidence

    try:
        if not node.is_enabled():
            return 0, evidence

        evidence["enabled"] = True
    except Exception:
        pass

    try:
        text = (
            node.inner_text(timeout=500)
            or ""
        ).strip()
    except Exception:
        text = ""

    try:
        aria = (
            node.get_attribute("aria-label")
            or ""
        ).strip()
    except Exception:
        aria = ""

    try:
        title = (
            node.get_attribute("title")
            or ""
        ).strip()
    except Exception:
        title = ""

    label = " ".join(
        part
        for part in (
            text,
            aria,
            title,
        )
        if part
    )

    normalized = _normalize_label(label)

    evidence["candidate_text"] = text[:120]
    evidence["candidate_aria"] = aria[:160] or None
    evidence["candidate_accessible"] = (
        normalized[:160]
    )

    # ------------------------------------------------------------
    # Explicit negative controls
    # ------------------------------------------------------------

    negative = {
        _normalize_label(value)
        for value in _NEGATIVE_SUBMIT_LABELS
    }

    if normalized in negative:
        return 0, evidence

    # Any navigation/review control is NOT final submission.
    if normalized in {
        _normalize_label(value)
        for value in _REVIEW_NAVIGATION_LABELS
    }:
        evidence["review_context"] = True
        return 0, evidence

    # ------------------------------------------------------------
    # Final submit labels
    # ------------------------------------------------------------

    final_labels = {
        _normalize_label(value)
        for value in _FINAL_SUBMIT_LABELS
    }

    if normalized in final_labels:
        evidence["matched_text"] = True
        evidence["exact_label"] = True

        if text:
            evidence["matched_text"] = True

        if aria:
            evidence["matched_aria"] = True

        return 110, evidence

    # Explicit application-submit phrase.
    if normalized == "submit application":
        evidence["matched_text"] = True
        evidence["exact_label"] = True
        return 110, evidence

    # Do not give generic positive scores.
    return 0, evidence


def find_submit_button(
    page,
):
    """
    Return the actual final application submission control.

    Backward-compatible function name:
    callers can continue using find_submit_button(),
    but it now means FINAL submission only.
    """

    dialog = get_open_dialog(page)

    if dialog is None:
        return None

    candidates = []

    try:
        controls = dialog.locator(
            "button, [role='button']"
        )
        count = min(
            controls.count(),
            100,
        )
    except Exception:
        return None

    for index in range(count):
        try:
            node = controls.nth(index)

            score, evidence = _candidate_score(
                node,
                dialog=dialog,
            )

            if score <= 0:
                continue

            candidates.append(
                (
                    score,
                    index,
                    node,
                    evidence,
                )
            )
        except Exception:
            continue

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: -item[0]
    )

    best_score = candidates[0][0]

    # Multiple equally strong final-submit candidates are unsafe.
    top = [
        item
        for item in candidates
        if item[0] == best_score
    ]

    if len(top) > 1:
        try:
            logger.warning(
                "[easy_apply] Ambiguous final submit "
                "controls: top_score=%s candidates=%s. "
                "NOT clicking.",
                best_score,
                len(top),
            )
        except Exception:
            pass

        return None

    score, _, node, evidence = candidates[0]

    try:
        logger.info(
            "[easy_apply] Final submit control selected: "
            "score=%s text=%r aria=%r evidence=%s",
            score,
            evidence.get("candidate_text"),
            evidence.get("candidate_aria"),
            evidence,
        )
    except Exception:
        pass

    return node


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

            # Phase 1 item 13: _candidate_score takes (node, *, dialog).
            # Never pass text/aria positionally — that TypeError made
            # this variant silently return no_valid_candidates.
            score, evidence = _candidate_score(button, dialog=dialog)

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
        f"[easy_apply] Submit control selected: CODE=SUBMISSION_CONFIRMED-check "
        f"score={candidates[0][0]} text={best_evidence['candidate_text']!r} "
        f"aria={best_evidence['candidate_aria']!r} evidence={best_evidence}"
    )

    # Phase 1 item 13: eliminate ambiguous submit selection. A submit
    # control with no text/aria evidence (score from visibility alone)
    # must never be clicked — that path picked text='next' at score=10.
    if not best_evidence.get("matched_text") and not best_evidence.get("matched_aria"):
        logger.critical(
            "[easy_apply] SUBMIT_AMBIGUOUS CODE=SUBMIT_AMBIGUOUS "
            f"score={candidates[0][0]} text={best_evidence.get('candidate_text')!r} "
            "reason='no text/aria evidence; refusing to click'"
        )
        return None, {
            "candidate_count": len(candidates),
            "selected_evidence": None,
            "all_candidates": all_evidence,
            "reason_rejected": "ambiguous_no_evidence",
        }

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

    Returns True when the Easy Apply/application dialog was
    successfully opened.

    The workflow state may still be "unknown" immediately after
    opening because LinkedIn renders the form asynchronously.
    """

    result = open_easy_apply(page)

    if not result.found:
        return False

    if not result.opened:
        return False

    # Opening the dialog is the success condition here.
    # State detection is allowed to be "unknown" temporarily.
    return True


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
