from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from apps.forms.classifier import QuestionCategory, ClassificationResult
from apps.forms.models import FieldKind
from apps.knowledge.facts.entities import EntityRegistry, EntityType, get_entity_registry
from apps.knowledge.mappings.patterns import PatternNormalizer, get_pattern_normalizer


@dataclass
class QuestionConcept:
    """Represents a classified question concept with extracted parameters."""
    intent: str
    entity: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    field_kind: FieldKind | None = None
    original_question: str = ""
    category: QuestionCategory | None = None
    threshold: int | None = None
    comparison: str | None = None  # at_least, greater_than, less_than, at_most, equal
    unit: str | None = None  # years, months, days
    negated: bool = False
    option_semantics: dict[str, str] = field(default_factory=dict)  # option_text -> semantic_value


@dataclass
class SemanticMapping:
    """A learned or built-in mapping from question pattern to concept."""
    mapping_id: str
    pattern: str
    normalized_pattern: str
    intent: str
    entity_extractor: str = ""  # e.g., "skill", "country", "static"
    parameters: dict[str, Any] = field(default_factory=dict)
    field_kind: str = ""
    confidence: float = 1.0
    status: str = "authoritative"  # candidate, authoritative, suspended
    source: str = "builtin"  # builtin, learned, migrated
    created_at: str = ""
    promoted_at: str | None = None
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    last_used: str = ""
    version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "mapping_id": self.mapping_id,
            "pattern": self.pattern,
            "normalized_pattern": self.normalized_pattern,
            "intent": self.intent,
            "entity_extractor": self.entity_extractor,
            "parameters": self.parameters,
            "field_kind": self.field_kind,
            "confidence": self.confidence,
            "status": self.status,
            "source": self.source,
            "created_at": self.created_at,
            "promoted_at": self.promoted_at,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "last_used": self.last_used,
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SemanticMapping:
        return cls(**data)


class ParameterExtractor:
    """Extracts entities and parameters from classified questions."""

    def __init__(self, entity_registry: EntityRegistry | None = None) -> None:
        self.entity_registry = entity_registry or get_entity_registry()
        self.normalizer = get_pattern_normalizer()

    def extract(
        self,
        question: str,
        category: QuestionCategory,
        classification: ClassificationResult,
    ) -> QuestionConcept:
        """Extract concept, entity, and parameters from a classified question."""
        concept = self._category_to_concept(category)
        entity = ""
        parameters = {}
        
        # Extract threshold, comparison, unit, negation
        threshold = None
        comparison = None
        unit = None
        negated = self.normalizer.has_negation(question)
        
        if concept in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
            entity = self._extract_skill(question)
            if entity:
                parameters["skill"] = entity
            
            # Extract threshold and comparison for experience questions
            threshold, comparison = self.normalizer.extract_threshold(question)
            if threshold is not None:
                parameters["threshold"] = threshold
                parameters["comparison"] = comparison
            # Extract unit
            question_lower = question.lower()
            if "month" in question_lower:
                unit = "months"
            elif "day" in question_lower:
                unit = "days"
            else:
                unit = "years"

        elif concept == "COUNTRY_CODE":
            entity = self._extract_country(question)
            if entity:
                parameters["country"] = entity

        elif concept == "WORK_AUTHORIZATION":
            entity = self._extract_country(question)
            if entity:
                parameters["target_country"] = entity
            # Check for negation in authorization questions
            if negated:
                parameters["negated"] = True

        elif concept == "SPONSORSHIP_REQUIRED":
            if negated:
                parameters["negated"] = True

        elif concept == "RELOCATION_WILLINGNESS":
            if negated:
                parameters["negated"] = True

        elif concept == "CURRENT_COUNTRY":
            entity = "current"  # will use profile current_country

        elif concept in ("AGE", "YEARS_SINCE_GRADUATION", "TENURE_YEARS"):
            pass  # No entity needed, uses profile facts

        return QuestionConcept(
            intent=concept,
            entity=entity,
            parameters=parameters,
            confidence=classification.confidence,
            field_kind=classification.category if hasattr(classification, 'category') else None,
            original_question=question,
            category=category,
            threshold=threshold,
            comparison=comparison,
            unit=unit,
            negated=negated,
        )

    def _category_to_concept(self, category: QuestionCategory) -> str:
        mapping = {
            QuestionCategory.YEARS_TOTAL: "EXPERIENCE_YEARS",
            QuestionCategory.YEARS_SKILL: "EXPERIENCE_YEARS",
            QuestionCategory.EXPERIENCE_THRESHOLD: "HAS_EXPERIENCE_AT_LEAST",
            QuestionCategory.EXPERIENCE_MONTHS: "EXPERIENCE_MONTHS",
            QuestionCategory.EXPERIENCE_DAYS: "EXPERIENCE_DAYS",
            QuestionCategory.AUTHORIZATION: "WORK_AUTHORIZATION",
            QuestionCategory.SPONSORSHIP: "SPONSORSHIP_REQUIRED",
            QuestionCategory.COUNTRY_CODE: "COUNTRY_CODE",
            QuestionCategory.COUNTRY: "CURRENT_COUNTRY",
            QuestionCategory.STATE: "CURRENT_STATE",
            QuestionCategory.CITY: "CURRENT_CITY",
            QuestionCategory.LOCATION: "CURRENT_LOCATION",
            QuestionCategory.NOTICE_PERIOD: "NOTICE_PERIOD",
            QuestionCategory.SALARY: "SALARY",
            QuestionCategory.EDUCATION: "EDUCATION",
            QuestionCategory.DEGREE: "DEGREE",
            QuestionCategory.SCHOOL: "SCHOOL",
            QuestionCategory.SKILL: "SKILL_LIST",
            QuestionCategory.REMOTE_HYBRID_ONSITE: "WORK_PREFERENCE",
            QuestionCategory.WORK_PREFERENCE: "WORK_PREFERENCE",
            QuestionCategory.DATE: "START_DATE",
            QuestionCategory.CONTACT_PHONE: "PHONE",
            QuestionCategory.CONTACT_EMAIL: "EMAIL",
            QuestionCategory.NAME: "FULL_NAME",
        }
        return mapping.get(category, "UNKNOWN")

    def category_to_concept(self, category: QuestionCategory) -> str:
        """Public method to convert question category to canonical concept."""
        return self._category_to_concept(category)

    def _extract_skill(self, question: str) -> str:
        """Extract skill entity from question text."""
        import re
        question_lower = question.lower()
        entities = self.entity_registry.get_by_type(EntityType.SKILL)
        entities.extend(self.entity_registry.get_by_type(EntityType.FRAMEWORK))
        entities.extend(self.entity_registry.get_by_type(EntityType.TECHNOLOGY))
        entities.extend(self.entity_registry.get_by_type(EntityType.DATABASE))
        entities.extend(self.entity_registry.get_by_type(EntityType.CLOUD))
        entities.extend(self.entity_registry.get_by_type(EntityType.TOOL))

        found = []
        for entity in entities:
            for name in entity.get_authoritative_names():
                # Use word boundary matching
                pattern = r'(?<![a-z0-9])' + re.escape(name) + r'(?![a-z0-9])'
                if re.search(pattern, question_lower):
                    found.append((entity.id, len(name)))

        if found:
            found.sort(key=lambda x: -x[1])
            return found[0][0]
        return ""

    def _extract_country(self, question: str) -> str:
        """Extract country entity from question text."""
        import re
        question_lower = question.lower()
        entities = self.entity_registry.get_by_type(EntityType.COUNTRY)

        found = []
        for entity in entities:
            for name in entity.get_authoritative_names():
                # Use word boundary matching
                pattern = r'(?<![a-z0-9])' + re.escape(name) + r'(?![a-z0-9])'
                if re.search(pattern, question_lower):
                    found.append((entity.id, len(name)))

        if found:
            found.sort(key=lambda x: -x[1])
            return found[0][0]
        return ""

    def _extract_number(self, question: str) -> int | None:
        """Extract a number from question (e.g., '3 years' -> 3)."""
        match = re.search(r"\b(\d+)\s*(?:year|yr)", question.lower())
        if match:
            return int(match.group(1))
        return None


class SemanticMapper:
    """
    Maps questions to semantic concepts using deterministic classification
    and learned mappings.
    """

    def __init__(
        self,
        entity_registry: EntityRegistry | None = None,
        parameter_extractor: ParameterExtractor | None = None,
    ) -> None:
        self.entity_registry = entity_registry or get_entity_registry()
        self.parameter_extractor = parameter_extractor or ParameterExtractor(self.entity_registry)
        self._builtin_mappings: list[SemanticMapping] = []
        self._learned_mappings: dict[str, SemanticMapping] = {}
        
        # New adaptive intelligence components
        from apps.knowledge.mappings.patterns import (
            QuestionPattern, SemanticCluster, OptionSemantic,
            PatternGeneralizer, PatternClusterer,
            get_pattern_generalizer, get_pattern_clusterer
        )
        self._question_patterns: dict[str, QuestionPattern] = {}
        self._semantic_clusters: dict[str, SemanticCluster] = {}
        self._option_semantics: dict[str, OptionSemantic] = {}  # concept:option_text -> semantic
        self._pattern_generalizer = get_pattern_generalizer(self.entity_registry)
        self._pattern_clusterer = get_pattern_clusterer()
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        self._create_builtin_mappings()
        self._initialized = True

    def category_to_concept(self, category: QuestionCategory) -> str:
        """Public method to convert question category to canonical concept."""
        return self.parameter_extractor.category_to_concept(category)

    def _create_builtin_mappings(self) -> None:
        import time
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        builtin_patterns = [
            # Experience patterns
            ("years of experience", "EXPERIENCE_YEARS", "skill", ""),
            ("years experience", "EXPERIENCE_YEARS", "skill", ""),
            ("experience in years", "EXPERIENCE_YEARS", "skill", ""),
            ("total experience", "EXPERIENCE_YEARS", "", ""),
            ("overall experience", "EXPERIENCE_YEARS", "", ""),
            ("professional experience", "EXPERIENCE_YEARS", "", ""),
            ("work experience", "EXPERIENCE_YEARS", "", ""),
            ("how many years of experience", "EXPERIENCE_YEARS", "skill", ""),
            ("years using", "EXPERIENCE_YEARS", "skill", ""),
            ("years of experience with", "EXPERIENCE_YEARS", "skill", ""),
            ("experience with", "EXPERIENCE_YEARS", "skill", ""),
            ("years working with", "EXPERIENCE_YEARS", "skill", ""),
            ("years in", "EXPERIENCE_YEARS", "skill", ""),
            ("experience in", "EXPERIENCE_YEARS", "skill", ""),
            ("how long have you used", "EXPERIENCE_YEARS", "skill", ""),
            ("how long have you worked with", "EXPERIENCE_YEARS", "skill", ""),
            ("how many years", "EXPERIENCE_YEARS", "skill", ""),

            # Country/Code patterns
            ("phone country code", "COUNTRY_CODE", "country", ""),
            ("country code", "COUNTRY_CODE", "country", ""),
            ("phone country", "COUNTRY_CODE", "country", ""),
            ("mobile country code", "COUNTRY_CODE", "country", ""),
            ("telephone code", "COUNTRY_CODE", "country", ""),
            ("calling code", "COUNTRY_CODE", "country", ""),
            ("isd code", "COUNTRY_CODE", "country", ""),
            ("international dialing code", "COUNTRY_CODE", "country", ""),
            ("what country", "CURRENT_COUNTRY", "country", ""),
            ("country of residence", "CURRENT_COUNTRY", "country", ""),
            ("current country", "CURRENT_COUNTRY", "country", ""),
            ("nationality", "CURRENT_COUNTRY", "country", ""),
            ("citizenship", "CURRENT_COUNTRY", "country", ""),

            # Authorization
            ("legally authorized", "WORK_AUTHORIZATION", "country", ""),
            ("authorized to work", "WORK_AUTHORIZATION", "country", ""),
            ("work authorization", "WORK_AUTHORIZATION", "country", ""),
            ("right to work", "WORK_AUTHORIZATION", "country", ""),
            ("eligible to work", "WORK_AUTHORIZATION", "country", ""),
            ("work eligibility", "WORK_AUTHORIZATION", "country", ""),

            # Sponsorship
            ("sponsorship", "SPONSORSHIP_REQUIRED", "", ""),
            ("visa sponsorship", "SPONSORSHIP_REQUIRED", "", ""),
            ("require sponsorship", "SPONSORSHIP_REQUIRED", "", ""),
            ("need sponsorship", "SPONSORSHIP_REQUIRED", "", ""),
            ("will you require sponsorship", "SPONSORSHIP_REQUIRED", "", ""),

            # Notice period
            ("notice period", "NOTICE_PERIOD", "", ""),
            ("days of notice", "NOTICE_PERIOD", "", ""),

            # Salary
            ("current salary", "SALARY", "", ""),
            ("expected salary", "SALARY", "", ""),
            ("desired salary", "SALARY", "", ""),
            ("compensation", "SALARY", "", ""),

            # Education
            ("highest qualification", "EDUCATION", "", ""),
            ("degree", "DEGREE", "", ""),
            ("university", "SCHOOL", "", ""),
            ("college", "SCHOOL", "", ""),

            # Contact
            ("email", "EMAIL", "", ""),
            ("phone number", "PHONE", "", ""),

            # Name
            ("first name", "FIRST_NAME", "", ""),
            ("last name", "LAST_NAME", "", ""),
            ("full name", "FULL_NAME", "", ""),

            # Preferences
            ("willing to relocate", "RELOCATION_WILLINGNESS", "", ""),
            ("remote work", "WORK_PREFERENCE", "", ""),
            ("work from home", "WORK_PREFERENCE", "", ""),
            ("hybrid work", "WORK_PREFERENCE", "", ""),
            ("onsite", "WORK_PREFERENCE", "", ""),
        ]

        for i, (pattern, intent, extractor, field_kind) in enumerate(builtin_patterns):
            mapping = SemanticMapping(
                mapping_id=f"builtin_{i}",
                pattern=pattern,
                normalized_pattern=self._normalize(pattern),
                intent=intent,
                entity_extractor=extractor,
                field_kind=field_kind,
                confidence=0.95,
                status="authoritative",
                source="builtin",
                created_at=now,
                promoted_at=now,
            )
            self._builtin_mappings.append(mapping)

    def _normalize(self, text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "_", text.lower().strip()).strip("_")

    def map_question(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None = None,
    ) -> QuestionConcept:
        """Map a question to a semantic concept."""
        self.initialize()

        # First try exact/normalized match in builtin mappings
        normalized_q = self._normalize(question)

        for mapping in self._builtin_mappings:
            if mapping.normalized_pattern in normalized_q or normalized_q in mapping.normalized_pattern:
                # Check field kind compatibility
                if field_kind and mapping.field_kind and mapping.field_kind != field_kind.value:
                    continue
                return self.parameter_extractor.extract(question, classification.category, classification)

        # Then try learned mappings
        for mapping in self._learned_mappings.values():
            if mapping.status != "authoritative":
                continue
            if mapping.normalized_pattern in normalized_q or normalized_q in mapping.normalized_pattern:
                if field_kind and mapping.field_kind and mapping.field_kind != field_kind.value:
                    continue
                concept = self.parameter_extractor.extract(question, classification.category, classification)
                concept.intent = mapping.intent
                concept.parameters.update(mapping.parameters)
                return concept

        # Fall back to classifier-based extraction
        return self.parameter_extractor.extract(question, classification.category, classification)

    def add_learned_mapping(self, mapping: SemanticMapping) -> None:
        self._learned_mappings[mapping.mapping_id] = mapping

    def get_learned_mapping(self, mapping_id: str) -> SemanticMapping | None:
        return self._learned_mappings.get(mapping_id)

    def promote_mapping(self, mapping_id: str) -> bool:
        mapping = self._learned_mappings.get(mapping_id)
        if mapping and mapping.status == "candidate":
            mapping.status = "authoritative"
            import time
            mapping.promoted_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            return True
        return False

    def suspend_mapping(self, mapping_id: str) -> bool:
        mapping = self._learned_mappings.get(mapping_id)
        if mapping:
            mapping.status = "suspended"
            return True
        return False

    def record_usage(self, mapping_id: str, success: bool) -> None:
        mapping = self._learned_mappings.get(mapping_id)
        if mapping:
            mapping.usage_count += 1
            if success:
                mapping.success_count += 1
            else:
                mapping.failure_count += 1
            import time
            mapping.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def all_mappings(self) -> list[SemanticMapping]:
        return self._builtin_mappings + list(self._learned_mappings.values())

    # ============================================================
    # ADAPTIVE QUESTION MEMORY - Question Patterns
    # ============================================================

    def learn_pattern(
        self,
        question: str,
        concept: QuestionConcept,
        field_kind: FieldKind | None = None,
        source: str = "learned",
        validation_success: bool = False,
    ) -> QuestionPattern | None:
        """Learn or update a question pattern from a resolved question."""
        normalized = self._normalize(question)
        
        # Check for existing pattern (exact or similar)
        existing = self._find_matching_pattern(normalized, concept.intent)
        if existing:
            existing.record_usage(validation_success)
            if validation_success:
                existing.confidence = min(0.99, existing.confidence + 0.02)
            return existing
        
        # Create new pattern
        from apps.knowledge.mappings.patterns import QuestionPattern
        import time
        
        entity_slot = self._infer_entity_slot(concept.intent, concept.entity)
        
        pattern = QuestionPattern(
            pattern_id=f"pattern_{concept.intent.lower()}_{entity_slot}_{int(time.time() * 1000) % 100000}",
            normalized_pattern=normalized,
            intent=concept.intent,
            entity_slot=entity_slot,
            parameters=dict(concept.parameters),
            field_kind=field_kind.value if field_kind else "",
            confidence=0.6 if validation_success else 0.4,
            status="candidate",
            source=source,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        
        if validation_success:
            pattern.record_validation(True, "deterministic")
        
        self._question_patterns[pattern.pattern_id] = pattern
        self._pattern_clusterer.add_pattern(pattern)
        
        # Try to generalize to parameterized pattern
        self._try_generalize_pattern(pattern, question, concept)
        
        return pattern

    def _infer_entity_slot(self, intent: str, entity: str) -> str:
        if not entity:
            return "static"
        skill_intents = {"EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", 
                         "HAS_EXPERIENCE_AT_LEAST", "HAS_SKILL", "SKILL_PROFICIENCY"}
        country_intents = {"WORK_AUTHORIZATION", "COUNTRY_CODE", "CURRENT_COUNTRY", 
                           "SPONSORSHIP_REQUIRED", "VISA_TYPE"}
        if intent in skill_intents:
            return "skill"
        elif intent in country_intents:
            return "country"
        return "generic"

    def _find_matching_pattern(self, normalized: str, intent: str) -> QuestionPattern | None:
        for pattern in self._question_patterns.values():
            if pattern.intent == intent and pattern.matches_question(normalized):
                return pattern
        return None

    def _try_generalize_pattern(self, pattern: QuestionPattern, question: str, concept: QuestionConcept) -> None:
        """Attempt to create a parameterized version of the pattern."""
        if not concept.entity:
            return
        
        generalized = self._pattern_generalizer.generalize(
            question, concept.intent, concept.entity, concept.parameters
        )
        if generalized:
            # Check if we already have this generalized pattern
            for existing in self._question_patterns.values():
                if (existing.normalized_pattern == generalized.normalized_pattern and 
                    existing.intent == generalized.intent):
                    return
            self._question_patterns[generalized.pattern_id] = generalized
            self._pattern_clusterer.add_pattern(generalized)

    def match_pattern(self, question: str, intent: str | None = None) -> QuestionPattern | None:
        """Find a matching question pattern."""
        normalized = self._normalize(question)
        for pattern in self._question_patterns.values():
            if pattern.status != "authoritative":
                continue
            if intent and pattern.intent != intent:
                continue
            if pattern.matches_question(normalized):
                return pattern
        return None

    def get_pattern(self, pattern_id: str) -> QuestionPattern | None:
        return self._question_patterns.get(pattern_id)

    def all_patterns(self) -> list[QuestionPattern]:
        return list(self._question_patterns.values())

    # ============================================================
    # SEMANTIC CLUSTERS
    # ============================================================

    def get_cluster(self, cluster_key: str) -> SemanticCluster | None:
        return self._pattern_clusterer.get_cluster(cluster_key)

    def all_clusters(self) -> list[SemanticCluster]:
        return self._pattern_clusterer.all_clusters()

    def promote_cluster(self, cluster_key: str) -> bool:
        cluster = self._pattern_clusterer.get_cluster(cluster_key)
        if cluster and cluster.status == "candidate":
            if self._pattern_clusterer.should_promote_cluster(cluster):
                cluster.status = "authoritative"
                import time
                cluster.promoted_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                return True
        return False

    # ============================================================
    # OPTION SEMANTIC LEARNING
    # ============================================================

    def learn_option_semantic(
        self,
        concept: str,
        option_text: str,
        semantic_value: str,
        field_kind: FieldKind | None = None,
        source: str = "learned",
    ) -> OptionSemantic:
        """Learn the semantic meaning of a form option in a concept context."""
        from apps.knowledge.mappings.patterns import OptionSemantic
        import time
        
        key = f"{concept}:{option_text.lower()}"
        existing = self._option_semantics.get(key)
        if existing:
            existing.usage_count += 1
            existing.confidence = min(0.99, existing.confidence + 0.02)
            return existing
        
        semantic = OptionSemantic(
            semantic_id=f"opt_{concept.lower()}_{abs(hash(option_text)) % 100000}",
            concept=concept,
            option_text=option_text,
            semantic_value=semantic_value,
            confidence=0.7,
            status="candidate",
            source=source,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            field_kind=field_kind.value if field_kind else "",
        )
        self._option_semantics[key] = semantic
        return semantic

    def resolve_option_semantic(
        self,
        concept: str,
        option_text: str,
    ) -> str | None:
        """Resolve an option text to its semantic value for a concept."""
        key = f"{concept}:{option_text.lower()}"
        semantic = self._option_semantics.get(key)
        if semantic:
            semantic.usage_count += 1
            if semantic.status == "authoritative":
                semantic.success_count += 1
                return semantic.semantic_value
        return None

    def promote_option_semantic(self, concept: str, option_text: str) -> bool:
        key = f"{concept}:{option_text.lower()}"
        semantic = self._option_semantics.get(key)
        if semantic and semantic.status == "candidate" and semantic.usage_count >= 3:
            semantic.status = "authoritative"
            return True
        return False

    # ============================================================
    # HOT MAPPING CACHE
    # ============================================================

    def get_hot_patterns(self, limit: int = 20) -> list[QuestionPattern]:
        """Get most frequently used authoritative patterns."""
        authoritative = [p for p in self._question_patterns.values() if p.status == "authoritative"]
        authoritative.sort(key=lambda p: -p.usage_count)
        return authoritative[:limit]

    # ============================================================
    # STATISTICS
    # ============================================================

    def get_learning_stats(self) -> dict[str, Any]:
        """Get learning statistics."""
        patterns = list(self._question_patterns.values())
        clusters = self._pattern_clusterer.all_clusters()
        
        return {
            "total_patterns": len(patterns),
            "candidate_patterns": sum(1 for p in patterns if p.status == "candidate"),
            "authoritative_patterns": sum(1 for p in patterns if p.status == "authoritative"),
            "suspended_patterns": sum(1 for p in patterns if p.status == "suspended"),
            "total_clusters": len(clusters),
            "authoritative_clusters": sum(1 for c in clusters if c.status == "authoritative"),
            "total_option_semantics": len(self._option_semantics),
            "authoritative_option_semantics": sum(1 for s in self._option_semantics.values() if s.status == "authoritative"),
            "pattern_usage_total": sum(p.usage_count for p in patterns),
            "pattern_success_rate": self._calculate_success_rate(patterns),
        }

    def _calculate_success_rate(self, patterns: list[QuestionPattern]) -> float:
        total_usage = sum(p.usage_count for p in patterns)
        if total_usage == 0:
            return 0.0
        total_success = sum(p.success_count for p in patterns)
        return total_success / total_usage


_global_mapper: SemanticMapper | None = None


def create_semantic_mapper(
    entity_registry: EntityRegistry | None = None,
) -> SemanticMapper:
    global _global_mapper
    if _global_mapper is None:
        _global_mapper = SemanticMapper(entity_registry)
    return _global_mapper


def get_semantic_mapper() -> SemanticMapper:
    global _global_mapper
    if _global_mapper is None:
        _global_mapper = SemanticMapper()
        _global_mapper.initialize()
    return _global_mapper