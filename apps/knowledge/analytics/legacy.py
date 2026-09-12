from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.store import KnowledgeStore
from apps.knowledge.mappings.semantic import SemanticMapper, SemanticMapping
from apps.knowledge.mappings.patterns import PatternNormalizer
from apps.forms.classifier import QuestionCategory, get_classifier
from apps.forms.models import FieldKind


@dataclass
class LegacyEntry:
    """A legacy knowledge entry with analysis."""
    canonical_key: str
    question: str
    answer: str
    source: str
    confidence: float
    metadata: dict[str, Any]
    classification: str  # DERIVABLE, MIGRATABLE, REDUNDANT, UNMIGRATABLE, AMBIGUOUS
    derived_concept: str = ""
    derived_entity: str = ""
    migration_candidate: bool = False
    redundancy_reason: str = ""


class LegacyAnalyzer:
    """Analyzes legacy question→answer records for migration potential."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.classifier = get_classifier()
        self.normalizer = PatternNormalizer()
        self.semantic_mapper = core.semantic_mapper
        self.semantic_mapper.initialize()
    
    def classify_all(self) -> dict[str, int]:
        """Classify all legacy entries and return counts by classification."""
        legacy_data = self.core.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})
        
        counts = {
            "DERIVABLE": 0,
            "MIGRATABLE": 0,
            "REDUNDANT": 0,
            "UNMIGRATABLE": 0,
            "AMBIGUOUS": 0,
        }
        
        for canonical, entry in answers.items():
            if not isinstance(entry, dict):
                continue
            
            classification = self._classify_entry(canonical, entry)
            counts[classification] = counts.get(classification, 0) + 1
        
        return counts
    
    def _classify_entry(self, canonical: str, entry: dict[str, Any]) -> str:
        """Classify a single legacy entry."""
        question = entry.get("question", "") or canonical
        answer = entry.get("answer", entry.get("value", ""))
        source = entry.get("source", "unknown")
        confidence = entry.get("confidence", 0.0)
        metadata = entry.get("metadata", {})
        
        if not question or not answer:
            return "UNMIGRATABLE"
        
        # Try to classify the question
        class MockField:
            def __init__(self, q, kind=FieldKind.TEXT):
                self.question = q
                self.kind = kind
                self.context = ""
                self.options = []
        
        # Determine field kind from metadata
        kind_str = metadata.get("kind", "text")
        try:
            field_kind = FieldKind(kind_str)
        except ValueError:
            field_kind = FieldKind.TEXT
        
        mock_field = MockField(question, field_kind)
        classification_result = self.classifier.classify(mock_field)
        
        if classification_result.category == QuestionCategory.UNKNOWN:
            return "AMBIGUOUS"
        
        # Extract concept
        concept = self.semantic_mapper.category_to_concept(classification_result.category)
        entity = ""
        
        # Extract entity based on concept
        if concept in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
            entity = self.semantic_mapper.parameter_extractor._extract_skill(question)
        elif concept in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
            entity = self.semantic_mapper.parameter_extractor._extract_country(question)
        
        # Check if derivable from current rules/facts
        derived = self.core.derived_engine.derive(concept, entity)
        if derived.success and str(derived.value).strip().lower() == str(answer).strip().lower():
            return "DERIVABLE"
        
        # Check if there's an existing semantic mapping that covers this
        normalized = self.normalizer.normalize(question)
        for mapping in self.semantic_mapper.all_mappings():
            if mapping.status != "authoritative":
                continue
            if mapping.normalized_pattern in normalized or normalized in mapping.normalized_pattern:
                # Check if mapping would produce same answer
                if mapping.intent == concept:
                    return "REDUNDANT"
        
        # Check if it's a simple fact that could be migrated
        if source in ("manual", "verified_profile", "verified_knowledge") and confidence >= 0.8:
            # High-confidence trusted answer - could be migrated as authoritative mapping
            return "MIGRATABLE"
        
        # Low confidence or generated - not migratable
        if confidence < 0.5 or source in ("ollama", "llm", "generated"):
            return "UNMIGRATABLE"
        
        return "AMBIGUOUS"
    
    def get_detailed_analysis(self) -> list[LegacyEntry]:
        """Get detailed analysis for all legacy entries."""
        legacy_data = self.core.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})
        
        results = []
        for canonical, entry in answers.items():
            if not isinstance(entry, dict):
                continue
            
            question = entry.get("question", "") or canonical
            answer = entry.get("answer", entry.get("value", ""))
            source = entry.get("source", "unknown")
            confidence = entry.get("confidence", 0.0)
            metadata = entry.get("metadata", {})
            
            classification = self._classify_entry(canonical, entry)
            
            # Get derived concept/entity if possible
            derived_concept = ""
            derived_entity = ""
            if classification in ("DERIVABLE", "MIGRATABLE", "REDUNDANT"):
                class MockField:
                    def __init__(self, q, kind=FieldKind.TEXT):
                        self.question = q
                        self.kind = kind
                        self.context = ""
                        self.options = []
                
                kind_str = metadata.get("kind", "text")
                try:
                    field_kind = FieldKind(kind_str)
                except ValueError:
                    field_kind = FieldKind.TEXT
                
                mock_field = MockField(question, field_kind)
                classification_result = self.classifier.classify(mock_field)
                
                if classification_result.category != QuestionCategory.UNKNOWN:
                    derived_concept = self.semantic_mapper.category_to_concept(classification_result.category)
                    if derived_concept in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
                        derived_entity = self.semantic_mapper.parameter_extractor._extract_skill(question)
                    elif derived_concept in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
                        derived_entity = self.semantic_mapper.parameter_extractor._extract_country(question)
            
            redundancy_reason = ""
            if classification == "REDUNDANT":
                normalized = self.normalizer.normalize(question)
                for mapping in self.semantic_mapper.all_mappings():
                    if mapping.status != "authoritative":
                        continue
                    if mapping.normalized_pattern in normalized or normalized in mapping.normalized_pattern:
                        if mapping.intent == derived_concept:
                            redundancy_reason = f"Covered by mapping {mapping.mapping_id}"
                            break
            
            migration_candidate = classification in ("MIGRATABLE", "DERIVABLE")
            
            results.append(LegacyEntry(
                canonical_key=canonical,
                question=question,
                answer=answer,
                source=source,
                confidence=confidence,
                metadata=metadata,
                classification=classification,
                derived_concept=derived_concept,
                derived_entity=derived_entity,
                migration_candidate=migration_candidate,
                redundancy_reason=redundancy_reason,
            ))
        
        return results
    
    def find_redundancy_candidates(self) -> list[LegacyEntry]:
        """Find legacy entries that are redundant with current knowledge."""
        return [e for e in self.get_detailed_analysis() if e.classification == "REDUNDANT"]
    
    def find_migration_candidates(self) -> list[LegacyEntry]:
        """Find legacy entries that could be migrated to semantic mappings."""
        return [e for e in self.get_detailed_analysis() if e.migration_candidate]


def create_legacy_analyzer(core: KnowledgeCore) -> LegacyAnalyzer:
    """Create a legacy analyzer."""
    return LegacyAnalyzer(core)