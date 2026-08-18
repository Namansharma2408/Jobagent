from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FieldKind(str, Enum):
    TEXT = "text"
    EMAIL = "email"
    PHONE = "phone"
    NUMBER = "number"
    DATE = "date"
    URL = "url"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    COMBOBOX = "combobox"
    FILE = "file"
    UNKNOWN = "unknown"


class ResolutionSource(str, Enum):
    USER = "user"
    KNOWLEDGE = "knowledge"
    PROFILE = "profile"
    DETERMINISTIC = "deterministic"
    OLLAMA = "ollama"
    NONE = "none"


@dataclass(frozen=True)
class FormOption:
    value: str
    label: str
    selected: bool = False


@dataclass(frozen=True)
class LocatorSpec:
    strategy: str
    value: str


@dataclass
class FormField:
    field_id: str
    question: str
    canonical: str
    kind: FieldKind
    required: bool
    value: str = ""
    checked: bool = False
    options: list[FormOption] = field(default_factory=list)
    locator: LocatorSpec | None = None
    group_id: str = ""
    placeholder: str = ""
    aria_label: str = ""
    name: str = ""
    element_id: str = ""
    context: str = ""
    visible: bool = True
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def actionable(self) -> bool:
        return self.locator is not None


@dataclass
class PhoneGroup:
    country_code: FormField | None = None
    number: FormField | None = None


@dataclass
class FormSnapshot:
    fields: list[FormField]
    signature: str
    timestamp: float


@dataclass
class Resolution:
    answer: str | None
    source: ResolutionSource
    confidence: float
    reason: str = ""
