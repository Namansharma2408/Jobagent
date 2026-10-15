"""Machine-readable form/question schema builders over FormField snapshots.

Never stores applicant-entered values: only presence/length metadata and
the question/option text needed for ontology analysis.
"""

from __future__ import annotations

from typing import Any

from apps.forms.models import FormField


def field_record(field: FormField, *, index: int) -> dict[str, Any]:
    kind = getattr(field.kind, "value", str(field.kind))
    return {
        "index": index,
        "field_id": field.field_id,
        "tag_kind": kind,
        "control_type": kind,
        "name": field.name or "",
        "element_id": field.element_id or "",
        "aria_label": (field.aria_label or "")[:300],
        "label_text": (field.question or "")[:500],
        "question_text": (field.question or "")[:500],
        "canonical": field.canonical or "",
        "placeholder": (field.placeholder or "")[:200],
        "required": bool(field.required),
        "visible": bool(field.visible),
        "enabled": bool(field.enabled),
        "has_value": bool(field.value),
        "value_length": len(field.value or ""),
        "checked": bool(field.checked),
        "locator": (
            {"strategy": field.locator.strategy, "value": field.locator.value[:300]}
            if field.locator else None
        ),
        "options": [
            {"value": (o.value or "")[:200], "label": (o.label or "")[:200],
             "selected": bool(o.selected)}
            for o in (field.options or [])[:100]
        ],
        "group_id": field.group_id or "",
        "context": (field.context or "")[:200],
    }


def question_record(field: FormField, *, ontology: dict[str, Any]) -> dict[str, Any]:
    """One question row: raw/normalized text + ontology match verdict."""
    return {
        "question": (field.question or "")[:500],
        "normalized": (field.canonical or "")[:200],
        "field_id": field.field_id,
        "kind": getattr(field.kind, "value", str(field.kind)),
        "required": bool(field.required),
        "options": [(o.label or "")[:200] for o in (field.options or [])[:50]],
        "ontology_match": bool(ontology.get("matched")),
        "canonical_concept": ontology.get("canonical_concept") or "",
        "alias_used": ontology.get("alias_used") or "",
        "answer_source": ontology.get("answer_source") or "",
        "answer_mode": ontology.get("answer_mode") or "",
        "answer_reason": (ontology.get("answer_reason") or "")[:300],
        "unresolved": bool(ontology.get("unresolved")),
    }


def diff_fields(before: list[FormField], after: list[FormField]) -> dict[str, Any]:
    before_ids = {f.field_id for f in before}
    after_ids = {f.field_id for f in after}
    return {
        "before_count": len(before),
        "after_count": len(after),
        "appeared": sorted(after_ids - before_ids),
        "disappeared": sorted(before_ids - after_ids),
    }
