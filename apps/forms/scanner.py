from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from typing import Iterable
from venv import logger

from playwright.sync_api import Locator, Page

from .models import (
    FieldKind,
    FormField,
    FormOption,
    FormSnapshot,
    LocatorSpec,
)
from .normalizer import canonicalize, clean_text, normalize


SKIP_INPUT_TYPES = {
    "hidden",
    "submit",
    "button",
    "reset",
    "image",
}


def _safe_attr(locator: Locator, name: str) -> str:
    try:
        return clean_text(
            locator.get_attribute(name) or ""
        )
    except Exception:
        return ""


def _is_visible(locator: Locator) -> bool:
    try:
        return locator.is_visible()
    except Exception:
        return False


def _is_enabled(locator: Locator) -> bool:
    try:
        return locator.is_enabled()
    except Exception:
        return False


def _input_type(locator: Locator) -> str:
    return _safe_attr(locator, "type").lower()


def _tag_name(locator: Locator) -> str:
    try:
        return str(
            locator.evaluate(
                "el => el.tagName.toLowerCase()"
            )
        )
    except Exception:
        return ""


def _effective_value(locator: Locator, kind: FieldKind) -> str:
    try:
        if kind == FieldKind.CHECKBOX:
            return "yes" if locator.is_checked() else ""

        if kind == FieldKind.RADIO:
            return (
                _safe_attr(locator, "value")
                if locator.is_checked()
                else ""
            )

        if kind == FieldKind.FILE:
            files = locator.evaluate(
                """
                el => Array.from(el.files || [])
                    .map(file => file.name)
                    .join(', ')
                """
            )
            return clean_text(files or "")

        return clean_text(
            locator.input_value()
        )
    except Exception:
        return ""


def _outer_html(locator: Locator) -> str:
    try:
        return locator.evaluate(
            "el => el.outerHTML"
        )
    except Exception:
        return ""


def _question_from_locator(
    page: Page,
    locator: Locator,
) -> str:
    """Resolve the semantic question for a live control."""

    # 1. Explicit ARIA label.
    aria = _safe_attr(
        locator,
        "aria-label",
    )
    if aria:
        return clean_text(aria)

    # 2. aria-labelledby.
    labelled_by = _safe_attr(
        locator,
        "aria-labelledby",
    )
    if labelled_by:
        parts: list[str] = []
        for ref in labelled_by.split():
            try:
                node = page.locator(
                    f"#{ref}"
                ).first
                if _is_visible(node):
                    try:
                        parts.append(
                            clean_text(
                                node.inner_text()
                            )
                        )
                    except Exception:
                        pass
            except Exception:
                continue
        value = clean_text(
            " ".join(parts)
        )
        if value:
            return value

    # 3. Associated <label for=...>.
    element_id = _safe_attr(
        locator,
        "id",
    )
    if element_id:
        try:
            label = page.locator(
                f"label[for='{element_id}']"
            ).first
            if label.count():
                text = clean_text(
                    label.inner_text()
                )
                if text:
                    return text
        except Exception:
            pass

    # 4. Fieldset legend. This is critical for radio groups.
    try:
        fieldset = locator.locator(
            "xpath=ancestor::fieldset[1]"
        ).first
        if fieldset.count():
            legend = fieldset.locator(
                "legend"
            ).first
            if legend.count():
                text = clean_text(
                    legend.inner_text()
                )
                if text:
                    return text
    except Exception:
        pass

    # 5. Nearest label wrapper.
    try:
        label = locator.locator(
            "xpath=ancestor::label[1]"
        ).first
        if label.count():
            text = clean_text(
                label.inner_text()
            )
            if text:
                return text
    except Exception:
        pass

    # 6. ARIA group / radiogroup.
    try:
        group = locator.locator(
            "xpath=ancestor::*[@role='radiogroup' or @role='group'][1]"
        ).first
        if group.count():
            labelled_by = _safe_attr(
                group,
                "aria-labelledby",
            )
            if labelled_by:
                parts = []
                for ref in labelled_by.split():
                    node = page.locator(
                        f"#{ref}"
                    ).first
                    if node.count():
                        try:
                            parts.append(
                                clean_text(
                                    node.inner_text()
                                )
                            )
                        except Exception:
                            pass
                value = clean_text(
                    " ".join(parts)
                )
                if value:
                    return value
    except Exception:
        pass

    # 7. Placeholder is a useful fallback.
    placeholder = _safe_attr(
        locator,
        "placeholder",
    )
    if placeholder:
        return placeholder

    # 8. Finally use name.
    return _safe_attr(
        locator,
        "name",
    )


def _question_context(
    page: Page,
    locator: Locator,
) -> str:
    try:
        container = locator.locator(
            "xpath=ancestor::*[@data-test-form-element or contains(@class,'field')][1]"
        ).first
        if container.count():
            return clean_text(
                container.inner_text()
            )[:700]
    except Exception:
        pass

    try:
        fieldset = locator.locator(
            "xpath=ancestor::fieldset[1]"
        ).first
        if fieldset.count():
            return clean_text(
                fieldset.inner_text()
            )[:700]
    except Exception:
        pass

    try:
        parent = locator.locator(
            "xpath=ancestor::div[1]"
        ).first
        if parent.count():
            return clean_text(
                parent.inner_text()
            )[:700]
    except Exception:
        pass

    return ""


def _required(
    page: Page,
    locator: Locator,
    question: str,
    context: str,
) -> bool:
    # Direct HTML attributes
    if _safe_attr(locator, "required") != "":
        return True

    if _safe_attr(locator, "aria-required").lower() == "true":
        return True

    if _safe_attr(locator, "data-required").lower() in {
        "true",
        "1",
        "yes",
    }:
        return True

    # Inspect nearby semantic DOM.
    pieces: list[str] = [
        question,
        context,
        _outer_html(locator),
    ]

    try:
        label = locator.locator(
            "xpath=ancestor::label[1]"
        ).first

        if label.count():
            pieces.append(
                clean_text(label.inner_text())
            )
    except Exception:
        pass

    try:
        field_container = locator.locator(
            """
            xpath=ancestor::*[
                @data-test-form-element
                or contains(@class, 'fb-dash-form-element')
                or contains(@class, 'form-element')
                or contains(@class, 'field')
            ][1]
            """
        ).first

        if field_container.count():
            pieces.append(
                clean_text(
                    field_container.inner_text()
                )
            )
            pieces.append(
                _outer_html(field_container)
            )
    except Exception:
        pass

    text = normalize(
        " ".join(pieces)
    )

    if "required" in text:
        return True

    # Asterisk in the semantic field area is commonly
    # LinkedIn's required-field marker.
    if "*" in text:
        return True

    return False


def _kind(locator: Locator) -> FieldKind:
    role = _safe_attr(
        locator,
        "role",
    ).lower()
    input_type = _input_type(locator)
    tag = _tag_name(locator)

    if role == "combobox":
        return FieldKind.COMBOBOX
    if role == "spinbutton":
        return FieldKind.NUMBER
    if role == "radio" or input_type == "radio":
        return FieldKind.RADIO
    if role == "checkbox" or input_type == "checkbox":
        return FieldKind.CHECKBOX
    if tag == "textarea":
        return FieldKind.TEXTAREA
    if tag == "select":
        return FieldKind.SELECT
    if input_type == "email":
        return FieldKind.EMAIL
    if input_type == "tel":
        return FieldKind.PHONE
    if input_type == "number":
        return FieldKind.NUMBER
    if input_type == "date":
        return FieldKind.DATE
    if input_type == "url":
        return FieldKind.URL
    if input_type == "file":
        return FieldKind.FILE
    if input_type in {
        "text",
        "search",
        "password",
        "",
    }:
        return FieldKind.TEXT
    return FieldKind.UNKNOWN


def _css_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _locator_spec(
    locator: Locator,
    kind: FieldKind,
) -> LocatorSpec | None:
    element_id = _safe_attr(
        locator,
        "id",
    )
    name = _safe_attr(
        locator,
        "name",
    )
    aria = _safe_attr(
        locator,
        "aria-label",
    )
    tag = _tag_name(locator)
    input_type = _input_type(locator)

    if element_id:
        return LocatorSpec(
            "css",
            f"#{_css_escape(element_id)}",
        )

    if (
        name
        and kind == FieldKind.RADIO
    ):
        return LocatorSpec(
            "css",
            f"{tag}[name='{_css_escape(name)}']",
        )

    if name:
        if input_type:
            return LocatorSpec(
                "css",
                f"{tag}[name='{_css_escape(name)}'][type='{_css_escape(input_type)}']",
            )
        return LocatorSpec(
            "css",
            f"{tag}[name='{_css_escape(name)}']",
        )

    if aria:
        return LocatorSpec(
            "css",
            f"{tag}[aria-label='{_css_escape(aria)}']",
        )

    return None


def _options_for_select(
    locator: Locator,
) -> list[FormOption]:
    result: list[FormOption] = []

    try:
        options = locator.locator(
            "option"
        )
        for index in range(
            options.count()
        ):
            option = options.nth(index)
            label = clean_text(
                option.inner_text()
            )
            if not label:
                continue
            result.append(
                FormOption(
                    value=_safe_attr(
                        option,
                        "value",
                    ),
                    label=label,
                    selected=(
                        _safe_attr(
                            option,
                            "value",
                        )
                        == _safe_attr(
                            locator,
                            "value",
                        )
                    ),
                )
            )
    except Exception:
        pass

    return result


def _field_id(
    kind: FieldKind,
    question: str,
    name: str,
    element_id: str,
    group_id: str = "",
) -> str:
    raw = "|".join(
        [
            kind.value,
            canonicalize(question),
            name,
            element_id,
            group_id,
        ]
    )
    return hashlib.sha1(
        raw.encode("utf-8")
    ).hexdigest()[:20]


def _live_field(
    page: Page,
    locator: Locator,
    *,
    question: str | None = None,
    group_id: str = "",
    options: list[FormOption] | None = None,
    checked: bool | None = None,
) -> FormField | None:
    if not _is_visible(locator):
        return None

    if not _is_enabled(locator):
        return None

    input_type = _input_type(locator)

    if input_type in SKIP_INPUT_TYPES:
        return None

    kind = _kind(locator)

    resolved_question = clean_text(
        question
        or _question_from_locator(
            page,
            locator,
        )
    )

    if not resolved_question:
        return None

    context = _question_context(
        page,
        locator,
    )

    required = _required(
        page,
        locator,
        resolved_question,
        context,
    )

    name = _safe_attr(
        locator,
        "name",
    )

    element_id = _safe_attr(
        locator,
        "id",
    )

    # ------------------------------------------------------------
    # Determine checked state BEFORE using it anywhere.
    # ------------------------------------------------------------

    if checked is None:
        try:
            if kind in {
                FieldKind.RADIO,
                FieldKind.CHECKBOX,
            }:
                checked = locator.is_checked()
            else:
                checked = False
        except Exception:
            checked = False

    # ------------------------------------------------------------
    # Determine the LIVE value BEFORE logging it.
    # ------------------------------------------------------------

    value = _effective_value(
        locator,
        kind,
    )

    # ------------------------------------------------------------
    # SELECT options
    # ------------------------------------------------------------

    if (
        kind == FieldKind.SELECT
        and options is None
    ):
        options = _options_for_select(
            locator
        )

    # ------------------------------------------------------------
    # DEBUG
    #
    # Everything referenced here has already been calculated.
    # ------------------------------------------------------------

    logger.debug(
        "field question=%r kind=%s required=%s value=%r",
        resolved_question,
        kind.value,
        required,
        value,
    )

    # ------------------------------------------------------------
    # Construct immutable FormField snapshot
    # ------------------------------------------------------------

    return FormField(
        field_id=_field_id(
            kind,
            resolved_question,
            name,
            element_id,
            group_id,
        ),
        question=clean_text(
            resolved_question
        ).rstrip("* ").strip(),
        canonical=canonicalize(
            resolved_question
        ),
        kind=kind,
        required=required,
        value=value,
        checked=bool(checked),
        options=options or [],
        locator=_locator_spec(
            locator,
            kind,
        ),
        group_id=group_id,
        placeholder=_safe_attr(
            locator,
            "placeholder",
        ),
        aria_label=_safe_attr(
            locator,
            "aria-label",
        ),
        name=name,
        element_id=element_id,
        context=context,
        visible=True,
        enabled=True,
        metadata={
            "outer_html": _outer_html(
                locator
            )[:1200]
        },
    )
    
    
def _scan_radio_groups(
    page: Page,
) -> list[FormField]:
    groups: dict[str, list[Locator]] = defaultdict(list)

    radios = page.locator(
        "input[type='radio'], [role='radio']"
    )

    for index in range(
        radios.count()
    ):
        radio = radios.nth(index)
        if not _is_visible(radio):
            continue
        if not _is_enabled(radio):
            continue

        name = _safe_attr(
            radio,
            "name",
        )

        # Prefer name. For unnamed ARIA radios, use fieldset/group identity.
        if name:
            key = f"name:{name}"
        else:
            try:
                fieldset = radio.locator(
                    "xpath=ancestor::fieldset[1]"
                ).first
                fieldset_id = _safe_attr(
                    fieldset,
                    "id",
                )
            except Exception:
                fieldset_id = ""

            question = _question_from_locator(
                page,
                radio,
            )
            key = (
                f"group:{fieldset_id or canonicalize(question)}"
            )

        groups[key].append(
            radio
        )

    result: list[FormField] = []

    for group_key, radios_in_group in groups.items():
        if not radios_in_group:
            continue

        representative = radios_in_group[0]
        question = _question_from_locator(
            page,
            representative,
        )
        context = _question_context(
            page,
            representative,
        )

        labels: list[str] = []
        options: list[FormOption] = []
        selected_value = ""
        selected = False

        for radio in radios_in_group:
            value = _safe_attr(
                radio,
                "value",
            )

            label_text = ""
            radio_id = _safe_attr(
                radio,
                "id",
            )

            if radio_id:
                try:
                    label = page.locator(
                        f"label[for='{_css_escape(radio_id)}']"
                    ).first
                    if label.count():
                        label_text = clean_text(
                            label.inner_text()
                        )
                except Exception:
                    pass

            if not label_text:
                try:
                    label = radio.locator(
                        "xpath=ancestor::label[1]"
                    ).first
                    if label.count():
                        label_text = clean_text(
                            label.inner_text()
                        )
                except Exception:
                    pass

            if not label_text:
                label_text = value

            labels.append(label_text)

            try:
                is_selected = radio.is_checked()
            except Exception:
                is_selected = False

            option = FormOption(
                value=value,
                label=label_text,
                selected=is_selected,
            )
            options.append(option)

            if is_selected:
                selected = True
                selected_value = value

        if not question:
            question = labels[0] if labels else group_key

        field = _live_field(
            page,
            representative,
            question=question,
            group_id=group_key,
            options=options,
            checked=selected,
        )

        if field is None:
            continue

        field.value = selected_value
        field.checked = selected
        field.options = options

        result.append(
            field
        )

    return result


def scan_page(
    page: Page,
) -> list[FormField]:
    fields: list[FormField] = []

    # Native inputs/selects/textarea.
    controls = page.locator(
        "input, textarea, select"
    )

    radio_locator_ids: set[str] = set()

    for index in range(
        controls.count()
    ):
        locator = controls.nth(index)

        if not _is_visible(locator):
            continue

        kind = _kind(locator)
        if kind == FieldKind.RADIO:
            radio_locator_ids.add(
                str(index)
            )
            continue

        field = _live_field(
            page,
            locator,
        )
        if field is not None:
            fields.append(field)

    # Custom ARIA controls not represented by native input/select tags.
    role_controls = page.locator(
        "[role='combobox'], [role='spinbutton'], [role='checkbox'], [role='radio']"
    )

    for index in range(
        role_controls.count()
    ):
        locator = role_controls.nth(index)
        if not _is_visible(locator):
            continue

        kind = _kind(locator)
        if kind in {
            FieldKind.RADIO,
            FieldKind.CHECKBOX,
        }:
            # Radios are handled as groups below. Native checkboxes were
            # already collected, but custom role checkboxes still need this.
            if kind == FieldKind.RADIO:
                continue

        field = _live_field(
            page,
            locator,
        )
        if field is None:
            continue

        if any(
            existing.field_id == field.field_id
            for existing in fields
        ):
            continue

        fields.append(field)

    fields.extend(
        field
        for field in _scan_radio_groups(page)
        if not any(
            existing.field_id == field.field_id
            for existing in fields
        )
    )

    # Stable order by DOM order when possible.
    def dom_index(field: FormField) -> int:
        if not field.locator:
            return 10**9
        try:
            locator = page.locator(
                field.locator.value
            ).first
            return int(
                locator.evaluate(
                    "el => Array.from(document.querySelectorAll('input,textarea,select,[role=combobox],[role=radio],[role=checkbox]')).indexOf(el)"
                )
            )
        except Exception:
            return 10**9

    fields.sort(
        key=dom_index
    )

    # Final deduplication by stable field identity.
    deduped: list[FormField] = []
    seen_ids: set[str] = set()

    for field in fields:
        if field.field_id in seen_ids:
            continue
        seen_ids.add(field.field_id)
        deduped.append(field)

    return deduped


def _signature(
    fields: Iterable[FormField],
) -> str:
    parts: list[str] = []

    for field in fields:
        options = ",".join(
            f"{option.value}:{option.label}"
            for option in field.options[:30]
        )

        parts.append(
            "|".join(
                [
                    field.field_id,
                    field.kind.value,
                    field.canonical,
                    str(field.required),
                    field.value,
                    str(field.checked),
                    options,
                ]
            )
        )

    return hashlib.sha256(
        "||".join(parts).encode(
            "utf-8"
        )
    ).hexdigest()


def snapshot(page: Page) -> FormSnapshot:
    fields = scan_page(page)

    return FormSnapshot(
        fields=fields,
        signature=_signature(fields),
        timestamp=time.monotonic(),
    )


class FormScanner:
    def __init__(
        self,
        timeout_ms: int = 4000,
        stable_ms: int = 350,
        poll_ms: int = 100,
    ) -> None:
        self.timeout_ms = timeout_ms
        self.stable_ms = stable_ms
        self.poll_ms = poll_ms

    def scan(
        self,
        page: Page,
    ) -> FormSnapshot:
        deadline = (
            time.monotonic()
            + self.timeout_ms / 1000
        )

        last_signature = ""
        stable_since = 0.0
        best = snapshot(page)

        while (
            time.monotonic()
            < deadline
        ):
            current = snapshot(page)

            if current.fields:
                best = current

            if (
                current.signature
                and current.signature
                == last_signature
            ):
                if not stable_since:
                    stable_since = time.monotonic()

                if (
                    time.monotonic()
                    - stable_since
                ) * 1000 >= self.stable_ms:
                    return current

            else:
                last_signature = (
                    current.signature
                )
                stable_since = (
                    time.monotonic()
                    if current.signature
                    else 0.0
                )

            page.wait_for_timeout(
                self.poll_ms
            )

        return best
