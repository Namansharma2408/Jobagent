"""Answer resolution for Google Forms fields.

Reuses the existing deterministic profile/knowledge resolver
(FormResolver) instead of building a parallel profile system.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from apps.forms.models import FieldKind, FormField, FormOption
from apps.forms.normalizer import canonicalize, normalize
from apps.forms.resolver import FormResolver
from apps.knowledge.store import KnowledgeStore

_KIND_MAP = {
    "text": FieldKind.TEXT,
    "email": FieldKind.EMAIL,
    "url": FieldKind.URL,
    "tel": FieldKind.PHONE,
    "number": FieldKind.NUMBER,
    "date": FieldKind.DATE,
    "textarea": FieldKind.TEXTAREA,
    "radio": FieldKind.RADIO,
    "checkbox": FieldKind.CHECKBOX,
    "select": FieldKind.SELECT,
    "file": FieldKind.FILE,
}


def _build_form_field(raw: dict[str, Any]) -> FormField:
    question = (raw.get("question") or "").strip()
    kind = _KIND_MAP.get(
        (raw.get("type") or "text").lower(), FieldKind.TEXT
    )
    options = [
        FormOption(
            value=str(opt.get("value") or opt.get("label") or ""),
            label=str(opt.get("label") or ""),
        )
        for opt in raw.get("options") or []
    ]
    return FormField(
        field_id=str(raw.get("id") or raw.get("name") or question[:64]),
        question=question,
        canonical=canonicalize(question),
        kind=kind,
        required=bool(raw.get("required")),
        options=options,
        name=str(raw.get("name") or ""),
        element_id=str(raw.get("id") or ""),
        placeholder=str(raw.get("placeholder") or ""),
        aria_label=str(raw.get("aria_label") or ""),
    )


def resolve_answers(
    fields: list[dict[str, Any]],
    *,
    profile: dict[str, Any],
    knowledge_path: str = "config/knowledge.json",
    resume_path: str = "",
) -> tuple[list[dict[str, Any]], list[str]]:
    """Resolve an answer for every field.

    Returns (resolved_fields, unresolved_questions).
    Every resolved field dict gains a "resolved_answer" key.
    """
    profile = dict(profile)
    if resume_path:
        profile["resume_path"] = resume_path

    resolver = FormResolver(
        profile=profile,
        knowledge=KnowledgeStore(knowledge_path),
    )

    resolved: list[dict[str, Any]] = []
    unresolved: list[str] = []

    for raw in fields:
        field = _build_form_field(raw)

        try:
            resolution = resolver.resolve(field)
        except Exception:
            resolution = None

        answer = None
        if resolution is not None and resolution.answer:
            answer = str(resolution.answer).strip()

        item = dict(raw)
        if answer:
            item["resolved_answer"] = answer
            item["answer_source"] = getattr(
                getattr(resolution, "source", None), "value", ""
            )
            resolved.append(item)
        else:
            unresolved.append(item.get("question") or raw.get("type") or "?")

    return resolved, unresolved


def match_option(options: list[dict[str, Any]], answer: str) -> str | None:
    """Match a resolved answer to one of the field's option labels."""
    if not answer:
        return None

    target = normalize(answer)
    for opt in options:
        label = opt.get("label", "")
        if normalize(label) == target:
            return label

    for opt in options:
        label = opt.get("label", "")
        if normalize(label).startswith(target) or target.startswith(
            normalize(label)
        ):
            return label

    for opt in options:
        label = opt.get("label", "")
        if target and target in normalize(label):
            return label

    return None


def resolve_resume_path(
    profile: dict[str, Any],
    configured: str = "",
) -> Path | None:
    """Resume path from env override, then profile; None if missing."""
    candidate = configured or profile.get("resume_path", "")
    if not candidate:
        return None
    path = Path(candidate).expanduser()
    return path if path.is_file() else None
