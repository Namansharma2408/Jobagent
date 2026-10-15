from __future__ import annotations

import logging
import re

from playwright.sync_api import Page

from apps.applications.easy_apply import find_submit_button, get_open_dialog
from apps.browser.state import WorkflowState

from apps.core.logging import get_logger, log_security_event


logger = get_logger(__name__)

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
    "verify it's you",
    "verification required",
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

def _body_text(page: Page) -> str:
    try:
        return page.locator("body").inner_text(timeout=3000).lower()
    except Exception:
        return ""


def _has_challenge_content(page: Page) -> bool:
    """Check for actual challenge content on the page, not just URL markers."""
    try:
        # Check body text for challenge indicators
        body = _body_text(page)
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


def is_security_challenge(page: Page) -> bool:
    """Enhanced security challenge detection that validates actual challenge content."""
    url = page.url.lower()
    body = _body_text(page)

    # Quick URL-based check first
    url_match = any(term in url for term in SECURITY_TERMS)
    body_match = any(term in body for term in SECURITY_TERMS)

    if not (url_match or body_match):
        return False

    # Additional validation: check for actual challenge content
    has_challenge = _has_challenge_content(page)

    if has_challenge:
        log_security_event(
            logger,
            "security_challenge_detected",
            f"Security challenge confirmed on {page.url}",
            severity="warning",
        )
        return True

    # Log potential false positive
    logger.warning(
        f"Security challenge URL/body markers found but no challenge content detected: {page.url}",
        extra={"url": page.url, "url_match": url_match, "body_match": body_match},
    )
    log_security_event(
        logger,
        "potential_false_positive_challenge",
        f"Challenge markers in URL/body but no interactive challenge found: {page.url}",
        severity="info",
    )

    # Still return True for safety (conservative approach)
    return True


def is_search_page(page: Page) -> bool:
    url = page.url.lower()

    return (
        "/jobs/search" in url
        or "/jobs/search-results" in url
    )


def find_easy_apply(page: Page):
    selectors = [
        "button:has-text('Easy Apply')",
        "[role='button']:has-text('Easy Apply')",
        "button[aria-label*='Easy Apply']",
        "[aria-label*='Easy Apply']",
    ]

    for selector in selectors:
        try:
            locator = page.locator(selector)

            for index in range(locator.count()):
                candidate = locator.nth(index)

                if candidate.is_visible() and candidate.is_enabled():
                    return candidate

        except Exception:
            continue

    return None


def find_external_apply(page: Page):
    selectors = [
        "a:has-text('Apply')",
        "button:has-text('Apply')",
        "[role='button']:has-text('Apply')",
    ]

    for selector in selectors:
        try:
            locator = page.locator(selector)

            for index in range(locator.count()):
                candidate = locator.nth(index)

                if not candidate.is_visible():
                    continue

                text = candidate.inner_text().strip().lower()

                if "easy apply" in text:
                    continue

                return candidate

        except Exception:
            continue

    return None


def has_application_dialog(page: Page) -> bool:
    selectors = [
        "[role='dialog']",
        ".jobs-easy-apply-modal",
        ".artdeco-modal",
    ]

    for selector in selectors:
        try:
            locator = page.locator(selector)

            if locator.count() == 0:
                continue

            for index in range(locator.count()):
                if locator.nth(index).is_visible():
                    return True

        except Exception:
            continue

    return False


def has_application_fields(page: Page) -> bool:
    """
    Only used after Easy Apply has been clicked.

    We deliberately do NOT use the existence of inputs on a /jobs/view/
    page to classify that page as an application form.
    """

    dialog = get_open_dialog(page)
    if dialog is None:
        return False

    selectors = [
        "input:not([type='hidden'])",
        "textarea",
        "select",
        "[role='combobox']",
        "[role='spinbutton']",
        "[role='radio']",
        "[role='checkbox']",
    ]

    for selector in selectors:
        try:
            locator = dialog.locator(selector)

            for index in range(locator.count()):
                if locator.nth(index).is_visible():
                    return True

        except Exception:
            continue

    return False


def is_review_page(page: Page) -> bool:
    """
    Return True only when the active application dialog contains
    a genuine final "Submit Application" control.
    """
    try:
        dialog = get_open_dialog(page)

        if dialog is None:
            return False

        submit = find_submit_button(page)

        if submit is None:
            return False

        try:
            text = (
                submit.inner_text(timeout=1000) or ""
            ).strip().lower()
        except Exception:
            text = ""

        try:
            aria = (
                submit.get_attribute("aria-label") or ""
            ).strip().lower()
        except Exception:
            aria = ""

        # Only the actual final submission control counts.
        return (
            text == "submit application"
            or "submit application" in text
            or "submit application" in aria
        )

    except Exception as exc:
        logger.debug(
            f"Review page detection error: {type(exc).__name__}: {exc}"
        )
        return False
    
    
def is_submitted(page: Page) -> bool:
    body = _body_text(page)

    submitted_terms = (
        "application submitted",
        "your application was submitted",
        "application has been submitted",
        "application successfully submitted",
    )

    return any(
        term in body
        for term in submitted_terms
    )
    
def detect_state(
    page: Page,
    previous_state: WorkflowState | None = None,
) -> WorkflowState:

    if is_security_challenge(page):
        return WorkflowState.SECURITY_CHALLENGE

    if is_search_page(page):
        return WorkflowState.SEARCH

    if is_submitted(page):
        return WorkflowState.SUBMITTED

    if is_review_page(page):
        return WorkflowState.REVIEW

    url = page.url.lower()

    if "/jobs/view/" in url:
        # CRITICAL:
        #
        # A LinkedIn job-details URL is ALWAYS treated as job_details
        # unless we have explicitly opened Easy Apply.
        #
        # We don't infer application_form from random inputs/buttons.
        if previous_state == WorkflowState.APPLICATION_FORM:
            if has_application_fields(page):
                return WorkflowState.APPLICATION_FORM

        if previous_state == WorkflowState.REVIEW:
            return WorkflowState.REVIEW

        return WorkflowState.JOB_DETAILS

    if has_application_fields(page):
        return WorkflowState.APPLICATION_FORM

    return WorkflowState.UNKNOWN
