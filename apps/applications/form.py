from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.sync_api import Page

from apps.applications.form_parser import (
    FormField,
    extract_form_fields,
    form_signature,
    wait_for_form_stable,
)
from apps.applications.form_ollama import OllamaFormResolver
from apps.applications.form_resolver import FormResolver
from apps.applications.form_validator import is_field_satisfied
from apps.knowledge.knowledge import KnowledgeBase


@dataclass
class FormProcessResult:
    filled: int
    remaining_required: int
    unknown_required: list[str]
    signature: str
    fields: list[FormField]


def current_form_fields(
    page: Page,
) -> tuple[list[FormField], str]:
    html = page.content()
    fields = extract_form_fields(html)
    return fields, form_signature(fields)


def inspect_form(
    page: Page,
) -> FormProcessResult:
    fields, signature = current_form_fields(page)

    unknown = [
        field.question
        for field in fields
        if field.required
        and not is_field_satisfied(field)
        and field.actionable
    ]

    remaining = sum(
        1
        for field in fields
        if field.required
        and not is_field_satisfied(field)
    )

    return FormProcessResult(
        filled=0,
        remaining_required=remaining,
        unknown_required=unknown,
        signature=signature,
        fields=fields,
    )


def _dialog_locator(page: Page):
    dialogs = page.locator(
        "div[role='dialog']"
    )

    for i in range(dialogs.count()):
        dialog = dialogs.nth(i)
        try:
            if dialog.is_visible():
                return dialog
        except Exception:
            continue

    return page


def _candidate_locator(
    page: Page,
    field: FormField,
):
    root = _dialog_locator(page)

    if field.locator is None:
        return None

    try:
        locator = root.locator(
            field.locator.selector
        )
        if locator.count():
            # Prefer the first visible candidate.
            for i in range(locator.count()):
                item = locator.nth(i)
                try:
                    if item.is_visible():
                        return item
                except Exception:
                    continue
            return locator.first
    except Exception:
        return None

    return None


def _fill_native(
    locator,
    field: FormField,
    answer: str,
) -> bool:

    try:

        locator.scroll_into_view_if_needed(
            timeout=3000
        )

        kind = field.field_type.lower()

        # ====================================================
        # SELECT
        # ====================================================

        if kind == "select":

            target = answer.strip().lower()

            # Exact label first.
            try:

                locator.select_option(
                    label=answer,
                    timeout=3000,
                )

            except Exception:

                chosen_value = None

                options = locator.locator(
                    "option"
                )

                for i in range(
                    options.count()
                ):

                    option = options.nth(i)

                    label = (
                        option.inner_text()
                        .strip()
                        .lower()
                    )

                    value = (
                        option.get_attribute(
                            "value"
                        )
                        or ""
                    ).strip()

                    if (
                        label == target
                    ):
                        chosen_value = (
                            value
                        )
                        break

                if chosen_value is None:
                    return False

                locator.select_option(
                    value=chosen_value,
                    timeout=3000,
                )

            # Phase 1 item 12: strict verification. `bool(actual)`
            # returned success for ANY value, including the wrong
            # option. Compare normalized values instead.
            actual = (
                locator.input_value()
            )

            try:
                selected = locator.locator("option:checked")
                if selected.count() > 0:
                    actual_label = (
                        selected.first.inner_text().strip().lower()
                    )
                else:
                    actual_label = ""
            except Exception:
                actual_label = ""

            return (
                actual.strip().lower() == target
                or actual_label == target
            )

        # ====================================================
        # RADIO
        # ====================================================

        if kind == "radio":

            target = answer.strip().lower()

            # Find the correct option among the group's members.
            candidates = locator.page.locator(
                "input[type='radio']"
            )

            for i in range(
                candidates.count()
            ):

                radio = candidates.nth(i)

                if not radio.is_visible():
                    continue

                radio_value = (
                    radio.get_attribute(
                        "value"
                    )
                    or ""
                ).strip().lower()

                radio_id = (
                    radio.get_attribute(
                        "id"
                    )
                    or ""
                )

                label_text = ""

                if radio_id:

                    label = radio.page.locator(
                        f"label[for='{radio_id}']"
                    ).first

                    try:
                        if label.count():
                            label_text = (
                                label.inner_text()
                                .strip()
                                .lower()
                            )
                    except Exception:
                        pass

                # Phase 1 item 9 (legacy): exact match only. Substring
                # matching + page-wide radio search could check an
                # unrelated radio and report success.
                if (
                    target == radio_value
                    or target == label_text
                ):

                    radio.check(
                        timeout=5000
                    )

                    return radio.is_checked()

            return False

        # ====================================================
        # CHECKBOX
        # ====================================================

        if kind == "checkbox":

            normalized = (
                answer.strip().lower()
            )

            if normalized in {
                "yes",
                "true",
                "1",
                "agree",
                "i agree",
            }:

                locator.check(
                    timeout=5000
                )

                return locator.is_checked()

            if normalized in {
                "no",
                "false",
                "0",
                "disagree",
            }:

                locator.uncheck(
                    timeout=5000
                )

                return not locator.is_checked()

            return False

        # ====================================================
        # NORMAL INPUT / TEXTAREA
        # ====================================================

        locator.fill(
            answer,
            timeout=5000,
        )

        locator.page.wait_for_timeout(
            100
        )

        actual = (
            locator.input_value()
        )

        return (
            actual.strip()
            == answer.strip()
        )

    except Exception:
        return False
    
    
def _fill_custom_combobox(
    page: Page,
    field: FormField,
    answer: str,
) -> bool:
    """
    Conservative support for ARIA comboboxes.

    We only perform this when BeautifulSoup identified a role=combobox
    rather than blindly clicking arbitrary buttons.
    """
    locator = _candidate_locator(
        page,
        field,
    )

    if locator is None:
        return False

    try:
        locator.click(timeout=5000)
        page.wait_for_timeout(200)

        # Search visible option-like elements.
        candidates = page.locator(
            "[role='option']"
        )

        target = answer.strip().lower()

        for i in range(candidates.count()):
            option = candidates.nth(i)

            if not option.is_visible():
                continue

            text = (
                option.inner_text()
                .strip()
                .lower()
            )

            if (
                text == target
                or target in text
                or text in target
            ):
                option.click(timeout=5000)
                return True

    except Exception:
        return False

    return False


def fill_form_page(
    page: Page,
    profile: dict[str, Any],
    knowledge: KnowledgeBase,
    *,
    ollama: OllamaFormResolver | None = None,
    wait_for_stable: bool = True,
) -> FormProcessResult:

    # ========================================================
    # WAIT FOR REAL FORM
    # ========================================================

    if wait_for_stable:

        fields, signature = (
            wait_for_form_stable(
                page
            )
        )

    else:

        fields, signature = (
            current_form_fields(page)
        )

    if not fields:

        return FormProcessResult(
            filled=0,
            remaining_required=0,
            unknown_required=[],
            signature="",
            fields=[],
        )

    resolver = FormResolver(
        profile=profile,
        knowledge=knowledge,
    )

    filled = 0

    # ========================================================
    # FIRST RESOLUTION PASS
    # ========================================================

    for field in fields:

        if (
            not field.required
            and field.value
        ):
            continue

        answer, source, confidence, reason = (
            resolver.resolve(
                field
            )
        )

        # ----------------------------------------------------
        # Ollama only when deterministic resolution failed.
        # ----------------------------------------------------

        if (
            answer is None
            and ollama is not None
        ):

            answer, confidence, reason = (
                ollama.resolve(
                    field,
                    profile,
                )
            )

            if answer:
                source = "ollama"

        # ----------------------------------------------------
        # Still no answer.
        # ----------------------------------------------------

        if answer is None:

            if field.required:

                knowledge.record_unknown(
                    field.question,
                    metadata={
                        "field_type": field.field_type,
                        "options": [
                            option.label
                            for option in field.options
                        ],
                        "source_url": page.url,
                    },
                )

            continue

        # ----------------------------------------------------
        # Find browser element.
        # ----------------------------------------------------

        locator = _candidate_locator(
            page,
            field,
        )

        if locator is None:
            continue

        # ----------------------------------------------------
        # Fill.
        # ----------------------------------------------------

        success = _fill_native(
            locator,
            field,
            answer,
        )

        if (
            not success
            and field.field_type
            == "combobox"
        ):

            success = (
                _fill_custom_combobox(
                    page,
                    field,
                    answer,
                )
            )

        if success:

            filled += 1

            if source == "ollama":

                knowledge.save_answer(
                    field.question,
                    answer,
                    source="ollama",
                    confidence=confidence,
                    metadata={
                        "field_type": (
                            field.field_type
                        ),
                        "options": [
                            option.label
                            for option in (
                                field.options
                            )
                        ],
                        "source_url": page.url,
                    },
                )

    # ========================================================
    # FRESH DOM SNAPSHOT
    # ========================================================

    page.wait_for_timeout(
        300
    )

    final_fields, final_signature = (
        current_form_fields(
            page
        )
    )

    # ========================================================
    # SECOND PASS FOR NEWLY MOUNTED FIELDS
    # ========================================================

    unresolved = [
        field
        for field in final_fields
        if (
            field.required
            and not is_field_satisfied(
                field
            )
        )
    ]

    if unresolved:

        for field in unresolved:

            answer, source, confidence, reason = (
                resolver.resolve(
                    field
                )
            )

            if (
                answer is None
                and ollama is not None
            ):

                answer, confidence, reason = (
                    ollama.resolve(
                        field,
                        profile,
                    )
                )

                if answer:
                    source = "ollama"

            if answer is None:
                continue

            locator = _candidate_locator(
                page,
                field,
            )

            if locator is None:
                continue

            success = _fill_native(
                locator,
                field,
                answer,
            )

            if (
                not success
                and field.field_type
                == "combobox"
            ):
                success = (
                    _fill_custom_combobox(
                        page,
                        field,
                        answer,
                    )
                )

            if success:

                filled += 1

                if source == "ollama":

                    knowledge.save_answer(
                        field.question,
                        answer,
                        source="ollama",
                        confidence=confidence,
                        metadata={
                            "field_type": (
                                field.field_type
                            ),
                            "source_url": page.url,
                        },
                    )

    # ========================================================
    # FINAL VERIFICATION
    # ========================================================

    page.wait_for_timeout(
        250
    )

    final_fields, final_signature = (
        current_form_fields(
            page
        )
    )

    unknown_required = [
        field.question
        for field in final_fields
        if (
            field.required
            and not is_field_satisfied(
                field
            )
            and field.actionable
        )
    ]

    remaining = sum(
        1
        for field in final_fields
        if (
            field.required
            and not is_field_satisfied(
                field
            )
        )
    )

    return FormProcessResult(
        filled=filled,
        remaining_required=remaining,
        unknown_required=unknown_required,
        signature=final_signature,
        fields=final_fields,
    )
    
    
def fill_known_fields(
    page: Page,
    profile: dict[str, Any],
):
    """
    Compatibility wrapper for your older application.py.

    It does NOT use Ollama.
    """
    knowledge = KnowledgeBase()
    result = fill_form_page(
        page,
        profile,
        knowledge,
        ollama=None,
    )

    # Return an object compatible with the older code.
    class CompatibilityResult:
        pass

    compatibility = CompatibilityResult()
    compatibility.filled = result.filled
    compatibility.remaining_required = result.remaining_required
    compatibility.unknown_required = result.unknown_required
    compatibility.signature = result.signature
    return compatibility


def upload_resume(
    page: Page,
    resume_path: str,
) -> bool:
    path = Path(resume_path).expanduser().resolve()

    if not path.exists():
        print(
            f"[form] Resume not found: {path}"
        )
        return False

    root = _dialog_locator(page)
    inputs = root.locator(
        "input[type='file']"
    )

    for i in range(inputs.count()):
        locator = inputs.nth(i)
        try:
            locator.set_input_files(
                str(path)
            )
            print(
                f"[form] Resume uploaded: {path.name}"
            )
            return True
        except Exception:
            continue

    print(
        "[form] No resume upload input found."
    )
    return False
