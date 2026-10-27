from __future__ import annotations

import re
from typing import Any, Iterable

from playwright.sync_api import Page

from .state import Candidate, PageState, WorkflowState


EASY_APPLY_RE = re.compile(
    r"^easy apply$",
    re.IGNORECASE,
)

EXTERNAL_APPLY_RE = re.compile(
    r"^(apply|apply now|apply externally|apply on company website)$",
    re.IGNORECASE,
)

NEXT_RE = re.compile(
    r"^(next|continue|review|review application)$",
    re.IGNORECASE,
)

SUBMIT_RE = re.compile(
    r"^(submit|submit application|send application)$",
    re.IGNORECASE,
)

SECURITY_TERMS = (
    "captcha",
    "unusual activity",
    "verify it's you",
    "verification required",
    "security check",
    "checkpoint",
    "identity verification",
)

from .normalizer import clean_text

def _text(locator) -> str:
    try:
        return clean_text(locator.inner_text())
    except Exception:
        return ""


def _aria(locator) -> str:
    try:
        return (locator.get_attribute("aria-label") or "").strip()
    except Exception:
        return ""


def _name(locator) -> str:
    try:
        return (locator.get_attribute("name") or "").strip()
    except Exception:
        return ""


def _visible(locator) -> bool:
    try:
        return locator.is_visible()
    except Exception:
        return False


def _enabled(locator) -> bool:
    try:
        return locator.is_enabled()
    except Exception:
        return False


def _candidate_id(locator, fallback: str) -> str:
    try:
        existing = locator.get_attribute("data-agent-id")
        if existing:
            return existing
    except Exception:
        pass

    try:
        locator.evaluate(
            """
            (el, id) => {
                el.setAttribute("data-agent-id", id);
            }
            """,
            fallback,
        )
    except Exception:
        pass

    return fallback


def _all_interactive(page: Page) -> Iterable:
    selectors = (
        "button",
        "a",
        "input",
        "textarea",
        "select",
        "[role='button']",
        "[role='radio']",
        "[role='checkbox']",
    )

    for selector in selectors:
        locator = page.locator(selector)

        for i in range(locator.count()):
            yield locator.nth(i)


def _application_container(page: Page):
    """
    Prefer the Easy Apply dialog/modal.

    This prevents LinkedIn's normal search/navigation inputs from
    being mistaken for application form fields.
    """

    dialogs = page.locator(
        "[role='dialog'], "
        "div.artdeco-modal, "
        "div.jobs-easy-apply-modal"
    )

    for i in range(dialogs.count()):
        dialog = dialogs.nth(i)

        if _visible(dialog):
            return dialog

    return page


def detect_security(page: Page) -> bool:
    try:
        text = page.locator("body").inner_text().lower()
    except Exception:
        return False

    return any(term in text for term in SECURITY_TERMS)


def extract_application_controls(page: Page) -> list[Candidate]:
    result: list[Candidate] = []
    seen: set[str] = set()

    for index, locator in enumerate(_all_interactive(page)):
        if not _visible(locator):
            continue

        text = _text(locator)
        aria = _aria(locator)
        label = aria or text

        if not label:
            continue

        label = " ".join(label.split())

        kind = None

        if EASY_APPLY_RE.fullmatch(label):
            kind = "easy_apply"

        elif EXTERNAL_APPLY_RE.fullmatch(label):
            kind = "external_apply"

        if kind is None:
            continue

        target_id = _candidate_id(
            locator,
            f"apply_{index}",
        )

        if target_id in seen:
            continue

        seen.add(target_id)

        result.append(
            Candidate(
                target_id=target_id,
                text=label,
                role="button",
                kind=kind,
                visible=True,
                enabled=_enabled(locator),
            )
        )

    return result


def extract_navigation_controls(page: Page) -> list[Candidate]:
    container = _application_container(page)

    result: list[Candidate] = []

    for index, locator in enumerate(
        _interactive_from_container(container)
    ):
        if not _visible(locator):
            continue

        text = _aria(locator) or _text(locator)

        if not text:
            continue

        text = " ".join(text.split())

        if not (
            NEXT_RE.fullmatch(text)
            or SUBMIT_RE.fullmatch(text)
        ):
            continue

        target_id = _candidate_id(
            locator,
            f"nav_{index}",
        )

        kind = (
            "submit"
            if SUBMIT_RE.fullmatch(text)
            else "navigation"
        )

        result.append(
            Candidate(
                target_id=target_id,
                text=text,
                role="button",
                kind=kind,
                visible=True,
                enabled=_enabled(locator),
            )
        )

    return result


def _interactive_from_container(container) -> Iterable:
    selectors = (
        "button",
        "a",
        "input",
        "textarea",
        "select",
        "[role='button']",
        "[role='radio']",
        "[role='checkbox']",
    )

    for selector in selectors:
        locator = container.locator(selector)

        for i in range(locator.count()):
            yield locator.nth(i)


def extract_form_fields(page: Page) -> list[Candidate]:
    container = _application_container(page)

    result: list[Candidate] = []

    index = 0

    for selector in (
        "input",
        "textarea",
        "select",
    ):
        locator = container.locator(selector)

        for i in range(locator.count()):
            element = locator.nth(i)

            if not _visible(element):
                continue

            input_type = (
                element.get_attribute("type")
                or "text"
            ).lower()

            if input_type in {
                "hidden",
                "submit",
                "button",
                "reset",
            }:
                continue

            label = ""

            try:
                element_id = element.get_attribute("id")

                if element_id:
                    label_locator = container.locator(
                        f"label[for='{element_id}']"
                    )

                    if label_locator.count():
                        label = _text(
                            label_locator.first
                        )
            except Exception:
                pass

            if not label:
                label = (
                    _aria(element)
                    or _name(element)
                    or element.get_attribute("placeholder")
                    or ""
                )

            label = " ".join(label.split())

            target_id = _candidate_id(
                element,
                f"field_{index}",
            )

            required = (
                element.get_attribute("required")
                is not None
                or element.get_attribute("aria-required")
                == "true"
            )

            result.append(
                Candidate(
                    target_id=target_id,
                    text=label,
                    role=input_type,
                    kind="form_field",
                    required=required,
                    visible=True,
                    enabled=_enabled(element),
                )
            )

            index += 1

    return result


def detect_confirmation(page: Page) -> bool:
    try:
        text = page.locator("body").inner_text().lower()
    except Exception:
        return False

    confirmation_terms = (
        "application submitted",
        "application successfully submitted",
        "your application has been sent",
        "application sent",
        "application received",
    )

    return any(
        term in text
        for term in confirmation_terms
    )


def classify_page(page: Page) -> WorkflowState:
    if detect_security(page):
        return WorkflowState.SECURITY_CHALLENGE

    if detect_confirmation(page):
        return WorkflowState.SUBMITTED

    url = page.url.lower()

    if "/jobs/view/" not in url:
        return WorkflowState.SEARCH

    navigation_controls = extract_navigation_controls(page)

    if any(
        c.kind == "submit"
        for c in navigation_controls
    ):
        return WorkflowState.REVIEW

    form_fields = extract_form_fields(page)

    if form_fields:
        return WorkflowState.APPLICATION_FORM

    return WorkflowState.JOB_DETAILS


def extract_page_state(page: Page) -> PageState:
    workflow = classify_page(page)

    title = ""

    try:
        title_locator = page.locator("h1").first

        if title_locator.count():
            title = _text(title_locator)
    except Exception:
        pass

    application_controls: list[Candidate] = []
    if workflow == WorkflowState.JOB_DETAILS:
        try:
            application_controls = extract_application_controls(page)
        except Exception:
            pass

    form_fields: list[Candidate] = []
    if workflow == WorkflowState.APPLICATION_FORM:
        try:
            form_fields = extract_form_fields(page)
        except Exception:
            pass

    navigation_controls: list[Candidate] = []
    try:
        navigation_controls = extract_navigation_controls(page)
    except Exception:
        pass

    try:
        has_security = detect_security(page)
    except Exception:
        has_security = False

    try:
        has_confirmation = detect_confirmation(page)
    except Exception:
        has_confirmation = False

    has_easy_apply = any(
        c.kind == "easy_apply"
        for c in application_controls
    )

    has_external_apply = any(
        c.kind == "external_apply"
        for c in application_controls
    )

    return PageState(
        workflow=workflow,
        url=page.url,
        title=title,
        application_controls=application_controls,
        form_fields=form_fields,
        navigation_controls=navigation_controls,
        has_security_challenge=has_security,
        has_more_content=True,
        final_submit_visible=any(
            c.kind == "submit"
            for c in navigation_controls
        ),
        confirmation_detected=has_confirmation,
        has_easy_apply=has_easy_apply,
        has_external_apply=has_external_apply,
    )

def observe(page: Page) -> Any:
    from apps.forms.scanner import FormScanner
    return FormScanner().scan(page)

def compact_snapshot(snapshot: Any) -> Any:
    return snapshot