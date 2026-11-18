"""Evidence tracking for job intelligence extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class ExtractionMethod(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


class EvidenceQuality(str, Enum):
    EXPLICIT = "explicit"
    INFERRED = "inferred"
    WEAK = "weak"


@dataclass
class ExtractedFact:
    """A single extracted fact with full provenance."""
    field_name: str
    value: Any
    source_text: str
    source_section: Optional[str] = None
    source_url: Optional[str] = None
    extraction_method: ExtractionMethod = ExtractionMethod.HYBRID
    confidence: float = 0.5
    quality: EvidenceQuality = EvidenceQuality.WEAK
    supporting_span: Optional[str] = None
    is_explicit: bool = False
    inferred_from: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "field_name": self.field_name,
            "value": self.value,
            "source_text": self.source_text[:500] if self.source_text else "",
            "source_section": self.source_section,
            "source_url": self.source_url,
            "extraction_method": self.extraction_method.value,
            "confidence": self.confidence,
            "quality": self.quality.value,
            "supporting_span": self.supporting_span[:200] if self.supporting_span else None,
            "is_explicit": self.is_explicit,
            "inferred_from": self.inferred_from,
        }


@dataclass
class EvidenceBundle:
    """Collection of evidence for a compound field."""
    facts: list[ExtractedFact] = field(default_factory=list)
    overall_confidence: float = 0.0
    has_explicit: bool = False
    missing_fields: list[str] = field(default_factory=list)

    def add_fact(self, fact: ExtractedFact) -> None:
        self.facts.append(fact)
        if fact.is_explicit:
            self.has_explicit = True
        if fact.confidence > self.overall_confidence:
            self.overall_confidence = fact.confidence

    def to_dict(self) -> dict:
        return {
            "facts": [f.to_dict() for f in self.facts],
            "overall_confidence": self.overall_confidence,
            "has_explicit": self.has_explicit,
            "missing_fields": self.missing_fields,
        }

    def get_value(self, default: Any = None) -> Any:
        """Get the highest-confidence explicit value, or inferred fallback."""
        explicit_facts = [f for f in self.facts if f.is_explicit]
        if explicit_facts:
            return max(explicit_facts, key=lambda f: f.confidence).value
        if self.facts:
            return max(self.facts, key=lambda f: f.confidence).value
        return default