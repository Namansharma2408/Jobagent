from __future__ import annotations

import re

from playwright.sync_api import Page

from apps.browser.state import WorkflowState


SECURITY_TERMS = (
    "captcha",
    "unusual activity",
    "verify it's you",
    "verification required",
    "security check",
    "checkpoint",
    "identity verification",
)


def _body_text(page: Page) -> str:
    try:
        return page.locator("body").inner_text(timeout=3000).lower()
    except Exception:
        return ""


def is_security_challenge(page: Page) -> bool:
    url = page.url.lower()
    body = _body_text(page)

    return any(
        term in url or term in body
        for term in SECURITY_TERMS
    )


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

    if not has_application_dialog(page):
        return False

    selectors = [
        "input",
        "textarea",
        "select",
        "[role='combobox']",
        "[role='radio']",
        "[role='checkbox']",
    ]

    for selector in selectors:
        try:
            locator = page.locator(selector)

            for index in range(locator.count()):
                if locator.nth(index).is_visible():
                    return True

        except Exception:
            continue

    return False


def is_review_page(page: Page) -> bool:
    body = _body_text(page)

    review_terms = (
        "review your application",
        "review application",
        "review and submit",
        "check your application",
    )

    return any(term in body for term in review_terms)


def is_submitted(page: Page) -> bool:
    body = _body_text(page)

    submitted_terms = (
        "application submitted",
        "your application was submitted",
        "application has been submitted",
        "you've applied",
        "you have applied",
    )

    return any(term in body for term in submitted_terms)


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