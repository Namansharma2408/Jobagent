from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional, Any

from bs4 import BeautifulSoup, Tag
from playwright.sync_api import Page

@dataclass
class LocatorSpec:
    selector: str
    scope: str = "dialog"

LocatorConfig = LocatorSpec

@dataclass
class FormProcessResult:
    filled: int
    remaining_required: int
    unknown_required: list[str]
    signature: str
    fields: list[Any] = field(default_factory=list)


@dataclass
class FormOption:
    value: str
    label: str
    selected: bool = False


@dataclass
class FormField:
    question: str
    canonical: str
    field_type: str
    required: bool

    value: str = ""
    checked: bool = False

    options: list[FormOption] = field(
        default_factory=list
    )

    locator: Optional[LocatorSpec] = None

    group_name: str = ""
    placeholder: str = ""
    aria_label: str = ""
    name: str = ""
    element_id: str = ""
    context: str = ""

    # Useful for radio/checkbox groups.
    group_members: list[LocatorSpec] = field(
        default_factory=list
    )

    @property
    def actionable(self) -> bool:
        return bool(
            self.question
            and self.locator is not None
        )

    @property
    def is_choice(self) -> bool:
        return self.field_type in {
            "radio",
            "checkbox",
            "select",
            "combobox",
        }

def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.replace("\xa0", " ")).strip()


def canonicalize(question: str) -> str:
    q = clean_text(question).lower()
    q = re.sub(r"\s*\*\s*$", "", q)
    q = re.sub(r"\s*\(required\)\s*$", "", q, flags=re.I)
    q = re.sub(r"[^a-z0-9]+", "_", q)
    q = re.sub(r"_+", "_", q)
    return q.strip("_")[:200]


def _attr(tag: Tag, name: str) -> str:
    value = tag.get(name)
    if isinstance(value, list):
        value = " ".join(str(x) for x in value)
    return clean_text(str(value)) if value is not None else ""


def _selector_value(value: str) -> str:
    # CSS.escape isn't available in Python. IDs/names are usually simple,
    # but quote them safely for Playwright's attribute selectors.
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _locator_for(
    tag: Tag,
    soup: BeautifulSoup,
) -> LocatorSpec | None:

    element_id = _attr(tag, "id")
    name = _attr(tag, "name")
    tag_name = tag.name.lower()

    aria = _attr(tag, "aria-label")
    placeholder = _attr(tag, "placeholder")
    field_type = _attr(tag, "type")

    # 1. name + type is usually much safer than a generated ID.
    if name and field_type:
        return LocatorSpec(
            selector=(
                f"{tag_name}"
                f"[name='{_selector_value(name)}']"
                f"[type='{_selector_value(field_type)}']"
            )
        )

    if name:
        return LocatorSpec(
            selector=(
                f"{tag_name}"
                f"[name='{_selector_value(name)}']"
            )
        )

    # 2. aria-label
    if aria:
        return LocatorSpec(
            selector=(
                f"{tag_name}"
                f"[aria-label='{_selector_value(aria)}']"
            )
        )

    # 3. placeholder
    if placeholder:
        return LocatorSpec(
            selector=(
                f"{tag_name}"
                f"[placeholder='{_selector_value(placeholder)}']"
            )
        )

    # 4. Stable DOM id as fallback.
    if element_id and not element_id.startswith("«"):
        return LocatorSpec(
            selector=(
                f"#{_selector_value(element_id)}"
            )
        )

    # 5. Associated label as fallback.
    if element_id:

        label = soup.find(
            "label",
            attrs={"for": element_id},
        )

        if isinstance(label, Tag):

            return LocatorSpec(
                selector=(
                    f"label[for='{_selector_value(element_id)}']"
                    f" >> xpath=.. >> {tag_name}"
                )
            )

    # Never return bare `input`, `select`, etc.
    return None
def _nearest_question_text(tag: Tag) -> str:
    # Prefer a nearby form element/fieldset rather than the entire dialog.
    for parent in tag.parents:
        if not isinstance(parent, Tag):
            continue
        if parent.name in {"fieldset", "label", "li"}:
            text = clean_text(parent.get_text(" ", strip=True))
            if text and len(text) <= 600:
                return text

        classes = " ".join(parent.get("class", []) or [])
        role = _attr(parent, "role")
        if role in {"group", "radiogroup", "combobox"} or "form" in classes.lower():
            text = clean_text(parent.get_text(" ", strip=True))
            if text and len(text) <= 700:
                return text

    parent = tag.parent
    if isinstance(parent, Tag):
        text = clean_text(parent.get_text(" ", strip=True))
        if text and len(text) <= 500:
            return text

    return ""


def _label_for(tag: Tag, soup: BeautifulSoup) -> str:
    element_id = _attr(tag, "id")

    if element_id:
        label = soup.find("label", attrs={"for": element_id})
        if isinstance(label, Tag):
            text = clean_text(label.get_text(" ", strip=True))
            if text:
                return text

    aria_label = _attr(tag, "aria-label")
    if aria_label:
        return aria_label

    labelled_by = _attr(tag, "aria-labelledby")
    if labelled_by:
        parts: list[str] = []
        for ref in labelled_by.split():
            target = soup.find(id=ref)
            if isinstance(target, Tag):
                parts.append(clean_text(target.get_text(" ", strip=True)))
        text = clean_text(" ".join(p for p in parts if p))
        if text:
            return text

    placeholder = _attr(tag, "placeholder")
    if placeholder:
        return placeholder

    return ""


def _required(tag: Tag, context: str = "") -> bool:
    if tag.has_attr("required"):
        return True
    if _attr(tag, "aria-required").lower() == "true":
        return True
    combined = f"{_attr(tag, 'aria-label')} {context} {tag.get_text(' ', strip=True)}"
    return bool(re.search(r"\brequired\b|\*", combined, re.I))


def _select_options(tag: Tag) -> list[str]:
    options: list[str] = []
    for option in tag.find_all("option"):
        text = clean_text(option.get_text(" ", strip=True))
        if text:
            options.append(text)
    return options


def _field_from_tag(
    tag: Tag,
    soup: BeautifulSoup,
    *,
    group_question: str = "",
    group_name: str = "",
) -> FormField | None:
    tag_name = tag.name.lower()
    field_type = (_attr(tag, "type") or tag_name).lower()

    if field_type in {"hidden", "submit", "button", "reset"}:
        return None

    label = _label_for(tag, soup)
    context = _nearest_question_text(tag)

    question = clean_text(
        label
        or group_question
        or context
    )

    # Remove common browser/control words when they are the only label.
    if question.lower() in {"input", "select", "textarea", "radio", "checkbox"}:
        question = ""

    if not question:
        return None

    value = _attr(tag, "value")

    if tag_name in {"input", "textarea", "select"}:
        if tag_name == "textarea":
            value = clean_text(tag.get_text(" ", strip=False))
        elif tag_name == "select":
            selected = tag.find("option", selected=True)
            if isinstance(selected, Tag):
                value = clean_text(selected.get_text(" ", strip=True))

    field = FormField(
        question=question.rstrip("* ").strip(),
        canonical=canonicalize(question),
        field_type=field_type,
        required=_required(tag, context),
        value=value,
        options=_select_options(tag) if tag_name == "select" else [],
        locator=_locator_for(tag, soup),
        group_name=group_name or _attr(tag, "name"),
        placeholder=_attr(tag, "placeholder"),
        aria_label=_attr(tag, "aria-label"),
        name=_attr(tag, "name"),
        element_id=_attr(tag, "id"),
        context=context[:700],
    )

    return field


def extract_form_fields(
    html: str,
) -> list[FormField]:

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    roots = soup.find_all("form")

    if roots:
        root = roots[0]
    else:
        dialogs = soup.find_all(
            ["div", "section"],
            attrs={"role": "dialog"},
        )
        root = dialogs[0] if dialogs else soup

    fields: list[FormField] = []

    # ========================================================
    # Normal inputs / selects / textareas
    # ========================================================

    controls = root.find_all(
        ["input", "textarea", "select"]
    )

    processed_radio_groups: set[str] = set()
    processed_checkbox_groups: set[str] = set()

    for tag in controls:

        field_type = (
            _attr(tag, "type")
            or tag.name
        ).lower()

        if field_type in {
            "hidden",
            "submit",
            "button",
            "reset",
            "image",
            "file",
        }:
            continue

        # ====================================================
        # RADIO GROUP
        # ====================================================

        if field_type == "radio":

            group_name = _attr(
                tag,
                "name",
            )

            group_key = (
                group_name
                or _attr(tag, "id")
                or "radio-group"
            )

            if group_key in processed_radio_groups:
                continue

            processed_radio_groups.add(
                group_key
            )

            radios = root.find_all(
                "input",
                attrs={
                    "type": "radio",
                    "name": group_name,
                },
            ) if group_name else [tag]

            options: list[FormOption] = []
            member_locators: list[LocatorSpec] = []

            group_question = ""

            fieldset = tag.find_parent(
                "fieldset"
            )

            if isinstance(fieldset, Tag):

                legend = fieldset.find(
                    "legend"
                )

                if isinstance(legend, Tag):

                    group_question = clean_text(
                        legend.get_text(
                            " ",
                            strip=True,
                        )
                    )

            if not group_question:

                group_question = _label_for(
                    tag,
                    soup,
                )

            for radio in radios:

                radio_id = _attr(
                    radio,
                    "id",
                )

                label_text = ""

                if radio_id:

                    label = soup.find(
                        "label",
                        attrs={"for": radio_id},
                    )

                    if isinstance(
                        label,
                        Tag,
                    ):
                        label_text = clean_text(
                            label.get_text(
                                " ",
                                strip=True,
                            )
                        )

                if not label_text:

                    label_text = _attr(
                        radio,
                        "value",
                    )

                option_value = _attr(
                    radio,
                    "value",
                )

                options.append(
                    FormOption(
                        value=option_value,
                        label=label_text,
                        selected=(
                            radio.has_attr(
                                "checked"
                            )
                        ),
                    )
                )

                # Create a stable locator for this radio.
                locator = _locator_for(
                    radio,
                    soup,
                )

                if locator:
                    member_locators.append(
                        locator
                    )

            question = clean_text(
                group_question
                or _nearest_question_text(tag)
            )

            if question:

                selected = next(
                    (
                        option
                        for option in options
                        if option.selected
                    ),
                    None,
                )

                fields.append(
                    FormField(
                        question=question,
                        canonical=canonicalize(
                            question
                        ),
                        field_type="radio",
                        required=_required(
                            tag,
                            question,
                        ),
                        value=(
                            selected.value
                            if selected
                            else ""
                        ),
                        checked=bool(
                            selected
                        ),
                        options=options,
                        locator=(
                            member_locators[0]
                            if member_locators
                            else None
                        ),
                        group_name=group_name,
                        element_id=_attr(
                            tag,
                            "id",
                        ),
                        context=(
                            _nearest_question_text(
                                tag
                            )[:700]
                        ),
                        group_members=(
                            member_locators
                        ),
                    )
                )

            continue

        # ====================================================
        # CHECKBOX GROUP / CHECKBOX
        # ====================================================

        if field_type == "checkbox":

            group_name = _attr(
                tag,
                "name",
            )

            # Individual checkbox with a real label.
            question = _label_for(
                tag,
                soup,
            )

            if not question:

                question = (
                    _nearest_question_text(
                        tag
                    )
                )

            question = clean_text(
                question
            )

            locator = _locator_for(
                tag,
                soup,
            )

            if question and locator:

                checked = tag.has_attr(
                    "checked"
                )

                fields.append(
                    FormField(
                        question=question,
                        canonical=canonicalize(
                            question
                        ),
                        field_type="checkbox",
                        required=_required(
                            tag,
                            question,
                        ),
                        checked=checked,
                        value=(
                            "yes"
                            if checked
                            else ""
                        ),
                        options=[
                            FormOption(
                                value="yes",
                                label="Yes",
                                selected=checked,
                            ),
                            FormOption(
                                value="no",
                                label="No",
                                selected=not checked,
                            ),
                        ],
                        locator=locator,
                        group_name=group_name,
                        element_id=_attr(
                            tag,
                            "id",
                        ),
                        context=(
                            _nearest_question_text(
                                tag
                            )[:700]
                        ),
                    )
                )

            continue

        # ====================================================
        # SELECT / TEXTAREA / NORMAL INPUT
        # ====================================================

        question = clean_text(
            _label_for(
                tag,
                soup,
            )
            or _nearest_question_text(tag)
        )

        if not question:
            continue

        locator = _locator_for(
            tag,
            soup,
        )

        if locator is None:
            continue

        value = _attr(
            tag,
            "value",
        )

        options: list[FormOption] = []

        if tag.name.lower() == "textarea":

            value = clean_text(
                tag.get_text(
                    " ",
                    strip=False,
                )
            )

        elif tag.name.lower() == "select":

            for option in tag.find_all(
                "option"
            ):

                label = clean_text(
                    option.get_text(
                        " ",
                        strip=True,
                    )
                )

                if not label:
                    continue

                options.append(
                    FormOption(
                        value=_attr(
                            option,
                            "value",
                        ),
                        label=label,
                        selected=(
                            option.has_attr(
                                "selected"
                            )
                        ),
                    )
                )

            selected = next(
                (
                    x
                    for x in options
                    if x.selected
                ),
                None,
            )

            if selected:
                value = selected.value

        fields.append(
            FormField(
                question=question.rstrip(
                    "* "
                ).strip(),
                canonical=canonicalize(
                    question
                ),
                field_type=field_type,
                required=_required(
                    tag,
                    question,
                ),
                value=value,
                options=options,
                locator=locator,
                placeholder=_attr(
                    tag,
                    "placeholder",
                ),
                aria_label=_attr(
                    tag,
                    "aria-label",
                ),
                name=_attr(
                    tag,
                    "name",
                ),
                element_id=_attr(
                    tag,
                    "id",
                ),
                context=(
                    _nearest_question_text(
                        tag
                    )[:700]
                ),
            )
        )

    # ========================================================
    # Custom ARIA controls
    # ========================================================

    for tag in root.find_all(
        attrs={
            "role": [
                "combobox",
                "spinbutton",
            ]
        }
    ):

        question = clean_text(
            _label_for(
                tag,
                soup,
            )
            or _nearest_question_text(
                tag
            )
        )

        if not question:
            continue

        locator = _locator_for(
            tag,
            soup,
        )

        if not locator:
            continue

        role = _attr(
            tag,
            "role",
        ).lower()

        fields.append(
            FormField(
                question=question,
                canonical=canonicalize(
                    question
                ),
                field_type=role,
                required=_required(
                    tag,
                    question,
                ),
                value=_attr(
                    tag,
                    "value",
                ),
                locator=locator,
                aria_label=_attr(
                    tag,
                    "aria-label",
                ),
                context=(
                    _nearest_question_text(
                        tag
                    )[:700]
                ),
            )
        )

    return fields


def form_signature(
    fields: list[FormField],
) -> str:

    parts: list[str] = []

    for field in fields:

        options = ",".join(
            (
                f"{option.value}:{option.label}"
                if isinstance(option, FormOption)
                else str(option)
            )
            for option in field.options[:20]
        )

        parts.append(
            "|".join(
                [
                    field.canonical,
                    field.field_type,
                    str(field.required),
                    field.name,
                    field.element_id,
                    field.value,
                    str(field.checked),
                    options,
                ]
            )
        )

    return "||".join(parts)

def wait_for_form_stable(
    page: Page,
    *,
    timeout_ms: int = 8000,
    stable_ms: int = 500,
) -> tuple[list[FormField], str]:
    """
    Take repeated Playwright HTML snapshots until the parsed form
    becomes non-empty and stable.
    """
    import time

    deadline = time.monotonic() + timeout_ms / 1000
    last_signature = ""
    stable_since: float | None = None
    last_fields: list[FormField] = []

    while time.monotonic() < deadline:
        html = page.content()
        fields = extract_form_fields(html)
        signature = form_signature(fields)

        if fields and signature:
            if signature == last_signature:
                if stable_since is None:
                    stable_since = time.monotonic()
                elif (
                    time.monotonic() - stable_since
                    >= stable_ms / 1000
                ):
                    return fields, signature
            else:
                last_signature = signature
                stable_since = time.monotonic()

            last_fields = fields

        page.wait_for_timeout(150)

    return last_fields, form_signature(last_fields)
