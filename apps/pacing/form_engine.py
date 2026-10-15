"""Generic form engine.

Detects fields, matches them to applicant data, fills, verifies,
and advances. Unknown or ambiguous questions must route to
REQUIRES_HUMAN — never blindly fill.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Protocol


class FieldKind(str, Enum):
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    FILE = "file"
    DATE = "date"
    NUMBER = "number"
    AUTOCOMPLETE = "autocomplete"
    CUSTOM_DROPDOWN = "custom_dropdown"
    UNKNOWN = "unknown"


@dataclass
class FormField:
    key: str
    kind: FieldKind
    label: str = ""
    options: tuple[str, ...] = ()
    required: bool = False
    autocomplete: bool = False


@dataclass
class FillResult:
    field: FormField
    filled: bool
    value: Any = None
    reason: str = ""


class PageLike(Protocol):
    def fill(self, key: str, value: Any) -> None: ...
    def select(self, key: str, value: str) -> None: ...
    def check(self, key: str, value: bool) -> None: ...
    def upload(self, key: str, path: str) -> None: ...
    def read_value(self, key: str) -> Any: ...
    def choose_radio(self, key: str, value: str) -> None: ...


class FormEngine:
    def __init__(self, applicant: Mapping[str, Any]) -> None:
        self.applicant = applicant

    def match_answer(self, field: FormField) -> Any | None:
        """Return a confident answer or None (requires human)."""
        label = (field.label or field.key).lower()
        answer: Any | None = None
        if any(t in label for t in ("email",)):
            answer = self.applicant.get("email")
        elif any(t in label for t in ("phone", "mobile")):
            answer = self.applicant.get("phone")
        elif "first name" in label or label in ("first", "given name"):
            answer = self.applicant.get("first_name")
        elif "last name" in label or "surname" in label:
            answer = self.applicant.get("last_name")
        elif "full name" in label or label == "name":
            answer = self.applicant.get("full_name")
        elif "linkedin" in label:
            answer = self.applicant.get("linkedin_url")
        elif "location" in label or "city" in label:
            answer = self.applicant.get("location")
        elif "resume" in label or "cv" in label:
            answer = self.applicant.get("resume_path")
        elif "salary" in label or "compensation" in label:
            answer = self.applicant.get("expected_salary")
        elif "years of experience" in label:
            answer = self.applicant.get("years_experience")
        elif "website" in label or "portfolio" in label:
            answer = self.applicant.get("website")
        elif "country" in label:
            answer = self.applicant.get("country")
        if answer is None:
            return None
        if isinstance(answer, str) and not answer.strip():
            return None
        if field.kind in (FieldKind.SELECT, FieldKind.RADIO, FieldKind.CUSTOM_DROPDOWN):
            if field.options and str(answer) not in field.options:
                # Do not fabricate a value outside the offered options.
                for opt in field.options:
                    if str(answer).strip().lower() == opt.strip().lower():
                        return opt
                return None
        return answer

    def fill_field(self, page: PageLike, field: FormField) -> FillResult:
        answer = self.match_answer(field)
        if answer is None:
            return FillResult(field, False, reason="requires_human")
        try:
            if field.kind in (FieldKind.TEXT, FieldKind.TEXTAREA, FieldKind.AUTOCOMPLETE, FieldKind.DATE, FieldKind.NUMBER):
                page.fill(field.key, str(answer))
            elif field.kind is FieldKind.SELECT:
                page.select(field.key, str(answer))
            elif field.kind is FieldKind.RADIO:
                page.choose_radio(field.key, str(answer))
            elif field.kind is FieldKind.CHECKBOX:
                page.check(field.key, bool(answer))
            elif field.kind is FieldKind.FILE:
                page.upload(field.key, str(answer))
            elif field.kind is FieldKind.CUSTOM_DROPDOWN:
                page.select(field.key, str(answer))
            else:
                return FillResult(field, False, reason="unknown_kind")
        except Exception as exc:  # verification below catches mismatches
            return FillResult(field, False, reason=f"fill_error: {exc}")
        try:
            actual = page.read_value(field.key)
        except Exception:
            actual = None
        if field.kind is FieldKind.FILE:
            ok = actual is True or (
                isinstance(actual, str) and str(answer).split("/")[-1] in actual
            )
        elif field.kind is FieldKind.CHECKBOX:
            ok = bool(actual) == bool(answer)
        else:
            ok = str(actual).strip().lower() == str(answer).strip().lower()
        return FillResult(field, ok, value=answer, reason="" if ok else "value_not_accepted")

    def process_fields(
        self, page: PageLike, fields: list[FormField]
    ) -> tuple[list[FillResult], bool]:
        results: list[FillResult] = []
        human_required = False
        for field in fields:
            result = self.fill_field(page, field)
            results.append(result)
            if result.reason == "requires_human" or (
                field.required and not result.filled
            ):
                human_required = True
        return results, human_required
