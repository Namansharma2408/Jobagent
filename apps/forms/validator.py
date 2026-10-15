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

    # Phase 1 item 12 / Phase 4 item 28: exact match only, plus
    # boundary-aware prefix (e.g. answer "India" vs label
    # "India (+91)"). Raw bidirectional substring (`answer in label
    # or label in answer`) let `No` match `Notice period` and `India`
    # match `British Indian Ocean Territory` — both now rejected
    # because the shared text does not end on a word boundary.
    if answer_norm and label_norm:
        if label_norm.startswith(answer_norm) and (
            len(label_norm) == len(answer_norm)
            or not label_norm[len(answer_norm)].isalnum()
        ):
            return True
        if answer_norm.startswith(label_norm) and (
            len(answer_norm) == len(label_norm)
            or not answer_norm[len(label_norm)].isalnum()
        ):
            return True
    if answer_norm and value_norm:
        if value_norm.startswith(answer_norm) and (
            len(value_norm) == len(answer_norm)
            or not value_norm[len(answer_norm)].isalnum()
        ):
            return True
        if answer_norm.startswith(value_norm) and (
            len(answer_norm) == len(value_norm)
            or not answer_norm[len(value_norm)].isalnum()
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

    # -------------------------------------------------------------------------
    # Per-field status, never a raw boolean.  Callers use
    # can_proceed() to check whether required fields are all filled.
    # -------------------------------------------------------------------------

    Status = str
    REQUIRED_UNRESOLVED = "REQUIRED_UNRESOLVED"
    OPTIONAL_UNRESOLVED = "OPTIONAL_UNRESOLVED"
    INVALID_VALUE = "INVALID_VALUE"
    FILLED_VALID = "FILLED_VALID"
    ALREADY_FILLED = "ALREADY_FILLED"

    def validate(
        self,
        field: FormField,
        answer: str,
    ) -> tuple[bool, str]:

        value = str(answer or "").strip()

        # ------------------------------------------------------------
        # EMPTY
        # ------------------------------------------------------------
        if not value:
            if field.required:
                return False, "required field empty"

            return True, "optional field empty"

        # ------------------------------------------------------------
        # FILE
        # ------------------------------------------------------------
        if field.kind == FieldKind.FILE:
            path = Path(value).expanduser()

            if not path.is_file():
                return False, f"resolved file path does not exist: {path}"
            import os as _os

            try:
                if not _os.access(str(path), _os.R_OK):
                    return False, f"resolved file not readable: {path}"
            except Exception:
                return False, f"resolved file not readable: {path}"
            ext = path.suffix.lower().lstrip(".")
            if ext not in {"pdf", "doc", "docx", "txt", "rtf"}:
                return False, f"unsupported document extension: .{ext or '(none)'}"
            try:
                size = path.stat().st_size
            except OSError:
                return False, f"resolved file size unreadable: {path}"
            if size == 0:
                return False, f"resolved file is empty: {path}"
            if size > 10 * 1024 * 1024:
                return False, f"resolved file exceeds size limit: {size}"

            return True, "valid file path"

        # ------------------------------------------------------------
        # SELECT / RADIO
        # ------------------------------------------------------------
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
                return False, "answer is not a valid option"

            return True, "valid option"

        # ------------------------------------------------------------
        # EMAIL
        # ------------------------------------------------------------
        if field.kind == FieldKind.EMAIL:
            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                value,
            ):
                return False, "invalid email"

            return True, "valid email"

        # ------------------------------------------------------------
        # PHONE
        # ------------------------------------------------------------
        if field.kind == FieldKind.PHONE:
            digits = re.sub(r"\D", "", value)

            if len(digits) < 7:
                return False, "invalid phone"

            return True, "valid phone"

        # ------------------------------------------------------------
        # URL
        # ------------------------------------------------------------
        if field.kind == FieldKind.URL:
            parsed = urlparse(value)

            if parsed.scheme not in {"http", "https"}:
                return False, "invalid URL"

            return True, "valid URL"

        # ------------------------------------------------------------
        # NUMBER
        # ------------------------------------------------------------
        if field.kind == FieldKind.NUMBER:
            try:
                number = float(value.replace(",", ""))
            except ValueError:
                return False, "expected number"

            if not (-10**12 < number < 10**12):
                return False, "number out of range"

            return True, "valid number"

        # ------------------------------------------------------------
        # CHECKBOX
        # ------------------------------------------------------------
        if field.kind == FieldKind.CHECKBOX:
            if _norm(value) not in (YES | NO):
                return False, "checkbox expects yes/no"

            return True, "valid checkbox"

        # ------------------------------------------------------------
        # RADIO
        # ------------------------------------------------------------
        if field.kind == FieldKind.RADIO:
            if field.options and not any(
                _option_matches(
                    value,
                    option.label,
                    option.value,
                )
                for option in field.options
            ):
                return False, "answer is not a valid radio option"

            return True, "valid radio option"

        # ------------------------------------------------------------
        # TEXT / TEXTAREA / DATE / OTHER
        # ------------------------------------------------------------
        return True, "valid value"

    def satisfied(
        self,
        field: FormField,
    ) -> bool:

        if not field.required:
            return True

        if (
            (field.metadata or {}).get("verified_filled")
            and (field.metadata or {}).get("value_present")
        ):
            return True

        if field.kind == FieldKind.CHECKBOX:
            return bool(field.checked)

        if field.kind == FieldKind.RADIO:
            return bool(
                field.checked
                and str(field.value or "").strip()
            )

        if field.kind == FieldKind.FILE:
            return bool(
                str(field.value or "").strip()
            )

        value = str(field.value or "").strip()

        if not value:
            return False

        # Validate the actual live value too.
        valid, _ = self.validate(
            field,
            value,
        )

        return valid

    def readiness_report(
        self,
        fields: list[FormField],
        filled_ids: set[str] | None = None,
        errors: list[dict] | None = None,
    ) -> dict:
        """Submission-readiness evidence (Phase 7/9).

        A form is NOT validated merely because no visible error was
        found: readiness requires every required field satisfied
        (answered + value-verified where the scanner can observe it),
        zero blocking errors, and zero unsupported required controls.
        Optional unresolved fields are reported but never block.
        """
        filled = filled_ids or set()
        required = [f for f in fields if f.required]
        required_unresolved, breakdown = self.unresolved(fields)
        unsupported_required = [
            f.question for f in required
            if (f.metadata or {}).get("unsupported")
        ]
        verified = sum(
            1 for f in required
            if (f.metadata or {}).get("verified_filled"))
        answered = sum(
            1 for f in required
            if f.field_id in filled
            or str(f.value or "").strip()
            or f.checked)
        blocking_errors = [e for e in (errors or []) if e]
        ready = (
            not required_unresolved
            and not unsupported_required
            and not blocking_errors
        )
        return {
            "required_detected": len(required),
            "required_answered": answered,
            "required_verified": verified,
            "required_unresolved": [f.question for f in required_unresolved],
            "optional_unresolved": int(
                breakdown.get(self.OPTIONAL_UNRESOLVED, 0)),
            "values_verified": verified,
            "validation_errors": blocking_errors,
            "unsupported_required": unsupported_required,
            "breakdown": dict(breakdown),
            "ready": bool(ready),
        }

    def unresolved(
        self,
        fields: list[FormField],
    ) -> tuple[list[FormField], dict[str, int]]:

        """Return required unresolved fields and a per-status breakdown.

        Only REQUIRED fields that are not satisfied count as blocking.
        OPTIONAL unresolved fields are excluded but recorded in the breakdown.
        """
        required_unresolved: list[FormField] = []
        breakdown: dict[str, int] = {
            self.REQUIRED_UNRESOLVED: 0,
            self.OPTIONAL_UNRESOLVED: 0,
            self.INVALID_VALUE: 0,
            self.FILLED_VALID: 0,
            self.ALREADY_FILLED: 0,
        }

        for field in fields:
            if field.required:
                status, _ = self.satisfied_status(field)
                if status == self.REQUIRED_UNRESOLVED:
                    required_unresolved.append(field)
                    breakdown[self.REQUIRED_UNRESOLVED] += 1
                elif status == self.OPTIONAL_UNRESOLVED:
                    breakdown[self.OPTIONAL_UNRESOLVED] += 1
                else:
                    breakdown[status] = breakdown.get(status, 0) + 1
            else:
                status, _ = self.satisfied_status(field)
                breakdown[status] = breakdown.get(status, 0) + 1

        return required_unresolved, breakdown

    def satisfied_status(
        self,
        field: FormField,
    ) -> tuple[Status, bool]:

        if not field.required:
            return (
                self.FILLED_VALID,
                False,
            )

        if (
            (field.metadata or {}).get("verified_filled")
            and (field.metadata or {}).get("value_present")
        ):
            return (
                self.FILLED_VALID,
                False,
            )

        if field.kind == FieldKind.CHECKBOX:
            if field.checked:
                return (
                    self.FILLED_VALID,
                    False,
                )

            return (
                self.REQUIRED_UNRESOLVED,
                True,
            )

        if field.kind == FieldKind.RADIO:
            if (
                field.checked
                and str(field.value or "").strip()
            ):
                return (
                    self.FILLED_VALID,
                    False,
                )

            return (
                self.REQUIRED_UNRESOLVED,
                True,
            )

        if field.kind == FieldKind.FILE:
            value = str(field.value or "").strip()

            if value:
                valid, _ = self.validate(
                    field,
                    value,
                )

                if valid:
                    return (
                        self.FILLED_VALID,
                        False,
                    )

            return (
                self.REQUIRED_UNRESOLVED,
                True,
            )

        value = str(field.value or "").strip()

        if not value:
            return (
                self.REQUIRED_UNRESOLVED,
                True,
            )

        valid, _ = self.validate(
            field,
            value,
        )

        if not valid:
            return (
                self.INVALID_VALUE,
                True,
            )

        return (
            self.FILLED_VALID,
            False,
        )
        
    def can_proceed(
        self,
        fields: list[FormField],
    ) -> bool:

        """Return True when no REQUIRED field is unresolved.

        Optional unresolved fields are logged but do not block progress.
        """
        required_unresolved, breakdown = self.unresolved(fields)
        if required_unresolved:
            if __debug__:
                import logging as _logging
                _logger = _logging.getLogger(__name__)
                _logger.debug(
                    "[form] can_proceed blocked: %s %s",
                    len(required_unresolved),
                    {
                        k: v for k, v in breakdown.items()
                        if v
                    },
                )
            return False
        return True