from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

from .models import FieldKind, FormField


YES = {
    "yes",
    "true",
    "1",
    "y",
    "agree",
    "i agree",
    "checked",
    "on",
}

NO = {
    "no",
    "false",
    "0",
    "n",
    "disagree",
    "unchecked",
    "off",
}


OPTION_SYNONYMS = {
    "btech": "bachelor of technology",
    "b.tech": "bachelor of technology",
    "b.tech.": "bachelor of technology",
    "mtech": "master of technology",
    "m.tech": "master of technology",
    "m.tech.": "master of technology",
    "be": "bachelor of engineering",
    "b.e.": "bachelor of engineering",
    "me": "master of engineering",
    "m.e.": "master of engineering",
}


def _norm(value: object) -> str:
    return " ".join(
        str(value or "")
        .strip()
        .lower()
        .split()
    )


def _option_matches(
    answer: str,
    label: str,
    value: str,
) -> bool:

    answer_norm = _norm(answer)
    label_norm = _norm(label)
    value_norm = _norm(value)

    if answer_norm in {
        label_norm,
        value_norm,
    }:
        return True

    if answer_norm and (
        answer_norm in label_norm
        or label_norm in answer_norm
        or answer_norm in value_norm
        or value_norm in answer_norm
    ):
        return True

    mapped = OPTION_SYNONYMS.get(
        answer_norm
    )

    if mapped and (
        mapped == label_norm
        or mapped in label_norm
    ):
        return True

    return False


class FormValidator:
    """
    Validate a resolved answer against the CURRENT FormField model.

    This validator never assumes that a field containing the word
    "phone" is necessarily a phone-number field.

    For example:

        Phone country code -> SELECT
        Mobile phone      -> PHONE

    The former must not be subjected to phone-number length validation.
    """

    def validate(
        self,
        field: FormField,
        answer: str,
    ) -> tuple[bool, str]:

        value = str(
            answer or ""
        ).strip()

        if not value:
            return (
                not field.required,
                "empty value",
            )

        # ============================================================
        # FILE
        # ============================================================

        if field.kind == FieldKind.FILE:

            path = Path(
                value
            ).expanduser()

            if not path.is_file():
                return (
                    False,
                    (
                        "resolved file path does not exist: "
                        f"{path}"
                    ),
                )

            return (
                True,
                "valid file path",
            )

        # ============================================================
        # SELECT / RADIO OPTIONS
        # ============================================================

        if field.options:

            valid_option = any(
                _option_matches(
                    value,
                    option.label,
                    option.value,
                )
                for option in field.options
            )

            if not valid_option:
                return (
                    False,
                    "answer is not a valid option",
                )

        # ============================================================
        # EMAIL
        # ============================================================

        if field.kind == FieldKind.EMAIL:

            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                value,
            ):
                return (
                    False,
                    "invalid email",
                )

        # ============================================================
        # PHONE
        # ============================================================

        # IMPORTANT:
        #
        # Do NOT use:
        #
        #     "phone" in field.canonical
        #
        # because "Phone country code" is a SELECT.
        #
        if field.kind == FieldKind.PHONE:

            digits = re.sub(
                r"\D",
                "",
                value,
            )

            if len(digits) < 7:
                return (
                    False,
                    "invalid phone",
                )

        # ============================================================
        # URL
        # ============================================================

        if field.kind == FieldKind.URL:

            parsed = urlparse(
                value
            )

            if parsed.scheme not in {
                "http",
                "https",
            }:
                return (
                    False,
                    "invalid URL",
                )

        # ============================================================
        # NUMBER
        # ============================================================

        if field.kind == FieldKind.NUMBER:

            try:
                number = float(
                    value.replace(
                        ",",
                        "",
                    )
                )

                if not (
                    -10**12
                    < number
                    < 10**12
                ):
                    return (
                        False,
                        "number out of range",
                    )

            except ValueError:
                return (
                    False,
                    "expected number",
                )

        # ============================================================
        # CHECKBOX
        # ============================================================

        if field.kind == FieldKind.CHECKBOX:

            if _norm(value) not in (
                YES | NO
            ):
                return (
                    False,
                    "checkbox expects yes/no",
                )

        # ============================================================
        # RADIO
        # ============================================================

        if field.kind == FieldKind.RADIO:

            if field.options:
                return (
                    True,
                    "valid radio option",
                )

        return True, ""

    def satisfied(
        self,
        field: FormField,
    ) -> bool:

        if not field.required:
            return True

        if field.kind == FieldKind.CHECKBOX:
            return bool(
                field.checked
            )

        if field.kind == FieldKind.RADIO:
            return bool(
                field.checked
                and field.value.strip()
            )

        if field.kind == FieldKind.FILE:
            return bool(
                field.value.strip()
            )

        return bool(
            field.value.strip()
        )

    def unresolved(
        self,
        fields: list[FormField],
    ) -> list[FormField]:

        return [
            field
            for field in fields
            if (
                field.required
                and not self.satisfied(
                    field
                )
            )
        ]