from __future__ import annotations

import re
from datetime import date
from urllib.parse import urlparse

from apps.applications.form_parser import FormField


YES_VALUES = {
    "yes",
    "true",
    "1",
    "agree",
    "i agree",
    "y",
}

NO_VALUES = {
    "no",
    "false",
    "0",
    "disagree",
    "n",
}


def normalize(
    value: str | None,
) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(value or "").strip().lower(),
    )


def validate_answer(
    field: FormField,
    answer: str,
) -> tuple[bool, str]:

    value = str(
        answer or ""
    ).strip()

    if not value:

        if field.required:
            return (
                False,
                "Required field needs an answer.",
            )

        return True, ""

    kind = field.field_type.lower()

    # ========================================================
    # SELECT / RADIO OPTIONS
    # ========================================================

    if field.options:

        normalized_answer = normalize(
            value
        )

        normalized_options = [
            normalize(
                option.label
            )
            for option in field.options
        ]

        exact = (
            normalized_answer
            in normalized_options
        )

        fuzzy = any(
            normalized_answer in option
            or option in normalized_answer
            for option in normalized_options
        )

        if not exact and not fuzzy:

            # Also allow matching the option's value.
            value_options = [
                normalize(
                    option.value
                )
                for option in field.options
            ]

            if (
                normalized_answer
                not in value_options
            ):
                return (
                    False,
                    "Answer is not one of the available options.",
                )

    # ========================================================
    # EMAIL
    # ========================================================

    if (
        kind == "email"
        or "email" in field.canonical
    ):

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            value,
        ):
            return (
                False,
                "Invalid email format.",
            )

    # ========================================================
    # PHONE
    # ========================================================

    if (
        kind in {"tel", "phone"}
        or any(
            token in field.canonical
            for token in (
                "phone",
                "mobile",
                "telephone",
            )
        )
    ):

        digits = re.sub(
            r"\D",
            "",
            value,
        )

        if len(digits) < 7:
            return (
                False,
                "Phone number is too short.",
            )

    # ========================================================
    # URL
    # ========================================================

    if (
        kind == "url"
        or any(
            token in field.canonical
            for token in (
                "linkedin",
                "github",
                "portfolio",
                "website",
                "url",
            )
        )
    ):

        parsed = urlparse(
            value
        )

        if parsed.scheme not in {
            "http",
            "https",
        }:
            return (
                False,
                "URL must use http or https.",
            )

    # ========================================================
    # NUMERIC
    # ========================================================

    if kind in {
        "number",
        "spinbutton",
    }:

        try:
            float(
                value.replace(
                    ",",
                    "",
                )
            )

        except ValueError:

            return (
                False,
                "Expected a numeric answer.",
            )

    # ========================================================
    # EXPERIENCE / SALARY / NOTICE
    # ========================================================

    if any(
        token in field.canonical
        for token in (
            "years",
            "experience",
            "salary",
            "ctc",
            "notice_period",
        )
    ):

        numeric = re.search(
            r"-?\d+(?:\.\d+)?",
            value.replace(
                ",",
                "",
            ),
        )

        if not numeric:

            return (
                False,
                "Expected a numeric answer.",
            )

    # ========================================================
    # CHECKBOX
    # ========================================================

    if kind == "checkbox":

        if normalize(value) not in (
            YES_VALUES
            | NO_VALUES
        ):
            return (
                False,
                "Checkbox answer must be yes/no.",
            )

    return True, ""


def is_field_satisfied(
    field: FormField,
) -> bool:

    if not field.required:
        return True

    # Checkbox
    if field.field_type == "checkbox":
        return field.checked

    # Radio
    if field.field_type == "radio":
        return field.checked or bool(
            str(field.value).strip()
        )

    # Everything else
    return bool(
        str(
            field.value
            or ""
        ).strip()
    )

