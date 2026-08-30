from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Optional

from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
)


# ============================================================
# Result types
# ============================================================


@dataclass
class EasyApplyResult:
    found: bool
    opened: bool
    state: str
    message: str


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


def _contains_security_text(text: str) -> bool:
    normalized = str(text or "").lower()

    return any(
        term in normalized
        for term in SECURITY_TERMS
    )


def security_check(page: Page) -> bool:
    """
    Return True when a security/challenge page appears.

    This is intentionally conservative enough to avoid interacting
    with a page that may require manual intervention.
    """

    try:
        url = page.url.lower()

        if _contains_security_text(url):
            return True

        body = page.locator("body").inner_text(
            timeout=3000
        ).lower()

        return _contains_security_text(body)

    except Exception:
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
    Find visible elements whose exact rendered text is "Apply".

    This function is only used before the application dialog opens.
    """

    candidates: list[Locator] = []

    try:
        locator = page.get_by_text(
            "Apply",
            exact=True,
        )

        count = locator.count()

        for index in range(count):
            candidate = locator.nth(index)

            try:
                if candidate.is_visible():
                    candidates.append(candidate)

            except Exception:
                continue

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
        print(
            "[easy_apply] Application dialog already open; "
            "not searching background Apply button."
        )
        return None

    candidates = _get_exact_apply_candidates(page)

    print(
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

            print(
                "[easy_apply][debug] "
                f"candidate #{index}: "
                f"tag={tag} text={text!r}"
            )

            control = _clickable_ancestor(
                candidate
            )

            if control is None:
                print(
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

            print(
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
            print(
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
        print(
            "[easy_apply] Application dialog "
            "is already open."
        )

        return EasyApplyResult(
            found=True,
            opened=True,
            state=detect_application_state(page),
            message="Application dialog already open.",
        )

    print(
        "[easy_apply] Looking for Apply control..."
    )

    control = find_apply_control(page)

    if control is None:
        print(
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
        control.scroll_into_view_if_needed(
            timeout=5000
        )

        # ----------------------------------------------------
        # Click exactly once.
        # ----------------------------------------------------

        control.click(
            timeout=10_000
        )

        print(
            "[easy_apply] Apply clicked."
        )

    except Exception as exc:
        print(
            "[easy_apply] Click failed: "
            f"{type(exc).__name__}: {exc}"
        )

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
        print(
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

    print(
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

        state = detect_application_state(
            page
        )

        print(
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
        print(
            "[form] Inspection failed: "
            f"{type(exc).__name__}: {exc}"
        )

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

    elapsed = (
        time.monotonic()
        - started
    )

    print(
        "[easy_apply][timing] "
        f"get_open_dialog={elapsed:.3f}s"
    )

    if dialog is None:
        print(
            "[easy_apply] No active application dialog."
        )

    return dialog

def find_next_button(
    page: Page,
) -> Optional[Locator]:

    print(
        "[easy_apply] Looking for Next control..."
    )

    dialog = _get_application_dialog_or_log(
        page
    )

    if dialog is None:
        return None

    # Fast path: native button.
    for text in ("Next", "Continue"):

        try:
            button = dialog.get_by_role(
                "button",
                name=text,
                exact=True,
            )

            if button.count() > 0:

                button = button.first

                if (
                    button.is_visible()
                    and button.is_enabled()
                ):
                    print(
                        "[easy_apply] Next control found."
                    )
                    return button

        except Exception:
            pass

    # Existing fallback.
    return _find_clickable_text_control(
        dialog,
        (
            "next",
            "continue",
        ),
        exact=True,
    )

def find_review_button(
    page: Page,
) -> Optional[Locator]:

    print(
        "[easy_apply] Looking for Review control..."
    )

    dialog = _get_application_dialog_or_log(
        page
    )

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

                if (
                    button.is_visible()
                    and button.is_enabled()
                ):
                    print(
                        "[easy_apply] Review control found."
                    )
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

def find_submit_button(
    page: Page,
) -> Optional[Locator]:
    """
    Find the final submission control INSIDE the application dialog.

    LinkedIn's final review page normally exposes:

        Submit application

    as a native button.

    Detection order:
        1. Exact accessible button name.
        2. Exact visible button text.
        3. Existing generic clickable-text matcher.

    Never searches the underlying LinkedIn job page.
    """

    print(
        "[easy_apply] Looking for Submit control..."
    )

    dialog = _get_application_dialog_or_log(
        page
    )

    if dialog is None:
        return None

    # ========================================================
    # 1. Exact LinkedIn accessible button
    # ========================================================

    try:

        button = dialog.get_by_role(
            "button",
            name=re.compile(
                r"^\s*submit application\s*$",
                re.IGNORECASE,
            ),
        ).first

        if (
            button.count() > 0
            and button.is_visible()
            and button.is_enabled()
        ):

            print(
                "[easy_apply] Submit Application "
                "button found by role/name."
            )

            return button

    except Exception:
        pass

    # ========================================================
    # 2. Direct native button text fallback
    # ========================================================

    try:

        buttons = dialog.locator(
            "button"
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
                        timeout=500
                    )
                )

            except Exception:
                continue

            if text == "submit application":

                print(
                    "[easy_apply] Submit Application "
                    "button found by text."
                )

                return button

    except Exception:
        pass

    # ========================================================
    # 3. Existing generic matcher
    # ========================================================

    button = _find_clickable_text_control(
        dialog,
        (
            "submit application",
            "submit your application",
            "send application",
            "submit",
        ),
        exact=False,
    )

    if button is not None:

        try:

            text = (
                button.inner_text()
                .strip()
            )

            print(
                "[easy_apply] Submit control found "
                "via generic matcher: "
                f"{text!r}"
            )

        except Exception:
            pass

        return button

    print(
        "[easy_apply] Submit control not found."
    )

    return None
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


def _wait_for_submission_confirmation(
    page: Page,
    timeout_ms: int = 10_000,
) -> bool:
    """
    Poll for a real submission confirmation.

    LinkedIn can update the dialog asynchronously, so a single
    fixed sleep after clicking Submit is not sufficient.
    """
    deadline = (
        time.monotonic()
        + timeout_ms / 1000
    )

    while time.monotonic() < deadline:

        if _submission_confirmed(page):
            return True

        try:
            page.wait_for_timeout(300)
        except Exception:
            return False

    return _submission_confirmed(page)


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
        print(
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
        print(
            "[submit] Clicking final "
            "Submit Application..."
        )

        button.scroll_into_view_if_needed(
            timeout=5000
        )

        button.click(
            timeout=10_000
        )

    except Exception as exc:
        return EasyApplyResult(
            found=True,
            opened=True,
            state="review",
            message=(
                f"Submit failed: {exc}"
            ),
        )

    print(
        "[submit] Submit Application clicked; "
        "waiting for confirmation..."
    )

    if _wait_for_submission_confirmation(
        page,
        timeout_ms=10_000,
    ):
        print(
            "[submit] Application submitted."
        )

        return EasyApplyResult(
            found=True,
            opened=True,
            state="submitted",
            message="Application submitted.",
        )

    final_state = detect_application_state(page)

    print(
        "[submit] Submit clicked, "
        f"but confirmation state={final_state}"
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