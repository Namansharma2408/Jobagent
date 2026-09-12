from __future__ import annotations

import hashlib
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ControlDistribution:
    text: int = 0
    email: int = 0
    phone: int = 0
    number: int = 0
    date: int = 0
    url: int = 0
    textarea: int = 0
    select: int = 0
    radio: int = 0
    checkbox: int = 0
    combobox: int = 0
    file: int = 0
    unknown: int = 0

    @classmethod
    def from_fields(cls, fields: list[Any]) -> ControlDistribution:
        dist = cls()
        kind_counts = Counter(f.kind for f in fields)
        for kind, count in kind_counts.items():
            # kind is a string (FieldKind value), not an enum
            kind_str = kind.value if hasattr(kind, 'value') else kind
            if hasattr(dist, kind_str):
                setattr(dist, kind_str, count)
        return dist

    def to_dict(self) -> dict[str, int]:
        return {
            "text": self.text,
            "email": self.email,
            "phone": self.phone,
            "number": self.number,
            "date": self.date,
            "url": self.url,
            "textarea": self.textarea,
            "select": self.select,
            "radio": self.radio,
            "checkbox": self.checkbox,
            "combobox": self.combobox,
            "file": self.file,
            "unknown": self.unknown,
        }

    def total(self) -> int:
        return sum(self.to_dict().values())

    def control_types_present(self) -> list[str]:
        return [k for k, v in self.to_dict().items() if v > 0]


@dataclass
class QuestionCategoryDistribution:
    contact_phone: int = 0
    contact_email: int = 0
    name: int = 0
    location: int = 0
    years_total: int = 0
    years_skill: int = 0
    experience_threshold: int = 0
    experience_months: int = 0
    experience_days: int = 0
    has_skill: int = 0
    skill_proficiency: int = 0
    authorization: int = 0
    sponsorship: int = 0
    salary: int = 0
    notice_period: int = 0
    work_preference: int = 0
    location_preference: int = 0
    remote_hybrid_onsite: int = 0
    education: int = 0
    degree: int = 0
    school: int = 0
    skill: int = 0
    technology: int = 0
    certification: int = 0
    experience_description: int = 0
    job_description_match: int = 0
    legal_declaration: int = 0
    yes_no: int = 0
    country: int = 0
    country_code: int = 0
    state: int = 0
    city: int = 0
    date: int = 0
    select: int = 0
    numeric: int = 0
    free_text: int = 0
    unknown: int = 0

    @classmethod
    def from_fields(cls, fields: list[Any]) -> QuestionCategoryDistribution:
        dist = cls()
        from apps.forms.classifier import get_classifier, QuestionCategory

        classifier = get_classifier()
        for f in fields:
            result = classifier.classify(f)
            cat = result.category
            if hasattr(dist, cat.value.lower()):
                setattr(dist, cat.value.lower(), getattr(dist, cat.value.lower()) + 1)
        return dist

    def to_dict(self) -> dict[str, int]:
        return {
            k: v for k, v in self.__dict__.items() if v > 0
        }

    def categories_present(self) -> list[str]:
        return [k for k, v in self.__dict__.items() if v > 0]


@dataclass
class FormFingerprint:
    control_count: int
    control_distribution: ControlDistribution
    category_distribution: QuestionCategoryDistribution
    required_count: int
    optional_count: int
    radio_group_count: int
    select_count: int
    combobox_count: int
    checkbox_count: int
    step_count: int
    has_review: bool
    has_submit: bool
    fingerprint_hash: str
    timestamp: float = field(default_factory=time.monotonic)

    @property
    def required_ratio(self) -> float:
        total = self.required_count + self.optional_count
        return self.required_count / total if total > 0 else 0.0

    @property
    def complexity_score(self) -> float:
        base = self.control_count * 0.5
        base += self.step_count * 2.0
        base += self.radio_group_count * 1.5
        base += self.select_count * 1.0
        base += self.combobox_count * 1.5
        base += len(self.control_distribution.control_types_present()) * 0.5
        if self.has_review:
            base += 2.0
        return base

    def to_dict(self) -> dict[str, Any]:
        return {
            "control_count": self.control_count,
            "control_distribution": self.control_distribution.to_dict(),
            "category_distribution": self.category_distribution.to_dict(),
            "required_count": self.required_count,
            "optional_count": self.optional_count,
            "required_ratio": self.required_ratio,
            "radio_group_count": self.radio_group_count,
            "select_count": self.select_count,
            "combobox_count": self.combobox_count,
            "checkbox_count": self.checkbox_count,
            "step_count": self.step_count,
            "has_review": self.has_review,
            "has_submit": self.has_submit,
            "fingerprint_hash": self.fingerprint_hash,
            "complexity_score": self.complexity_score,
            "timestamp": self.timestamp,
        }

    def similarity_signature(self) -> tuple:
        return (
            tuple(sorted(self.control_distribution.to_dict().items())),
            tuple(sorted(self.category_distribution.to_dict().items())),
            self.required_count,
            self.radio_group_count,
            self.select_count,
            self.combobox_count,
            self.step_count,
            self.has_review,
        )


def compute_form_fingerprint(
    snapshot,
    step_count: int = 1,
    has_review: bool = False,
    has_submit: bool = False,
) -> FormFingerprint:
    if snapshot is None:
        return FormFingerprint(
            control_count=0,
            control_distribution=ControlDistribution(),
            category_distribution=QuestionCategoryDistribution(),
            required_count=0,
            optional_count=0,
            radio_group_count=0,
            select_count=0,
            combobox_count=0,
            checkbox_count=0,
            step_count=step_count,
            has_review=has_review,
            has_submit=has_submit,
            fingerprint_hash="",
            timestamp=time.monotonic(),
        )

    fields = snapshot.fields

    control_dist = ControlDistribution.from_fields(fields)
    category_dist = QuestionCategoryDistribution.from_fields(fields)

    required_count = sum(1 for f in fields if f.required)
    optional_count = sum(1 for f in fields if not f.required)

    radio_groups = set()
    for f in fields:
        if getattr(f, 'kind', None) == "radio" and f.group_id:
            radio_groups.add(f.group_id)

    select_count = sum(1 for f in fields if getattr(f, 'kind', None) == "select")
    combobox_count = sum(1 for f in fields if getattr(f, 'kind', None) == "combobox")
    checkbox_count = sum(1 for f in fields if getattr(f, 'kind', None) == "checkbox")

    signature_parts = [
        str(control_dist.total()),
        str(required_count),
        str(len(radio_groups)),
        str(select_count),
        str(combobox_count),
        str(checkbox_count),
        str(step_count),
        str(int(has_review)),
        str(int(has_submit)),
        tuple(sorted(control_dist.to_dict().items())),
        tuple(sorted(category_dist.to_dict().items())),
    ]
    signature = "|".join(str(p) for p in signature_parts)
    fingerprint_hash = hashlib.sha256(signature.encode()).hexdigest()[:32]

    return FormFingerprint(
        control_count=control_dist.total(),
        control_distribution=control_dist,
        category_distribution=category_dist,
        required_count=required_count,
        optional_count=optional_count,
        radio_group_count=len(radio_groups),
        select_count=select_count,
        combobox_count=combobox_count,
        checkbox_count=checkbox_count,
        step_count=step_count,
        has_review=has_review,
        has_submit=has_submit,
        fingerprint_hash=fingerprint_hash,
    )