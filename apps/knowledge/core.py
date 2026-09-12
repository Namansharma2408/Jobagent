from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from apps.knowledge.facts.store import (
    FactStore,
    Fact,
    FactSource,
    FactType,
    create_fact_store,
    create_fact_from_profile,
    load_profile_into_fact_store,
)
from apps.knowledge.facts.entities import (
    EntityRegistry,
    CanonicalEntity,
    EntityType,
    get_entity_registry,
)
from apps.knowledge.rules.engine import RuleEngine, get_rule_registry
from apps.knowledge.rules.derived import DerivedAnswerEngine, create_derived_answer_engine
from apps.knowledge.mappings.semantic import (
    SemanticMapper,
    SemanticMapping,
    QuestionConcept,
    ParameterExtractor,
    create_semantic_mapper,
    get_semantic_mapper,
)
from apps.knowledge.mappings.patterns import (
    QuestionPattern,
    SemanticCluster,
    OptionSemantic,
    RuleCandidate,
    EntityCandidate,
    FactRequirement,
)
from apps.knowledge.indexes.resolution_index import (
    ResolutionIndex,
    create_resolution_index,
)
from apps.knowledge.learning.learning_pipeline import (
    LearningPipeline,
    CandidateMapping,
    PromotionPolicy,
    create_learning_pipeline,
)
from apps.knowledge.store import KnowledgeStore
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.knowledge.analytics import (
        KnowledgeInventory,
        KnowledgeHealthReport,
        DuplicateDetector,
        ConflictDetector,
        LegacyAnalyzer,
        UsageAnalyzer,
        QualityScorer,
        CurationEngine,
        CurationMode,
        CurationPlan,
        SchemaVersionManager,
        IndexHealthChecker,
        OrphanDetector,
        SnapshotManager,
        DriftAnalyzer,
        GapAnalyzer,
        MaintenanceRunner,
        MaintenanceMode,
        KnowledgeAnalyticsCLI,
    )
from apps.forms.classifier import QuestionCategory, ClassificationResult
from apps.forms.models import FieldKind


class KnowledgeCore:
    """
    Unified knowledge core integrating:
    - Canonical Fact Store
    - Entity Registry
    - Rule Engine
    - Derived Answer Engine
    - Semantic Mapper
    - Resolution Index
    - Learning Pipeline
    - Legacy KnowledgeStore compatibility
    """

    def __init__(
        self,
        facts_path: str | Path = "config/facts.json",
        knowledge_path: str | Path = "config/knowledge.json",
        profile_path: str | Path = "config/profile.json",
    ) -> None:
        self.facts_path = Path(facts_path)
        self.knowledge_path = Path(knowledge_path)
        self.profile_path = Path(profile_path)

        # Core components
        self.fact_store = FactStore(facts_path)
        self.entity_registry = EntityRegistry()
        self.rule_engine = RuleEngine(self.fact_store, self.entity_registry)
        self.derived_engine = DerivedAnswerEngine(self.fact_store, self.entity_registry, self.rule_engine)
        self.semantic_mapper = SemanticMapper(self.entity_registry)
        self.resolution_index = ResolutionIndex(
            self.fact_store,
            self.entity_registry,
            self.semantic_mapper,
            self.derived_engine,
        )
        self.learning_pipeline = LearningPipeline(
            self.fact_store,
            self.semantic_mapper,
            self.derived_engine,
            self.resolution_index,
        )

        # Legacy compatibility
        self.legacy_knowledge = KnowledgeStore(knowledge_path)

        self._initialized = False

    def initialize(self, force_reload_profile: bool = False) -> None:
        """Initialize all components."""
        if self._initialized and not force_reload_profile:
            return

        # Initialize entity registry with defaults
        self.entity_registry.initialize_defaults()

        # Initialize semantic mapper
        self.semantic_mapper.initialize()

        # Load profile into fact store if empty or forced
        if force_reload_profile or self.fact_store.count() == 0:
            if self.profile_path.exists():
                # Use the same fact_store instance
                profile = json.loads(self.profile_path.read_text(encoding="utf-8"))
                facts = create_fact_from_profile(profile)
                for key, fact in facts.items():
                    self.fact_store._facts[key] = fact
                self.fact_store._loaded = True
                self.fact_store._save()

        # Build resolution index
        self.resolution_index.build()

        self._initialized = True

    def resolve_question(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None = None,
        options: list[str] | None = None,
    ) -> tuple[str | None, Any, float, str]:
        """
        Resolve a question through the full pipeline.
        
        Returns: (source, answer, confidence, explanation)
        """
        self.initialize()

        # Fast path through resolution index
        source, answer, confidence, explanation = self.resolution_index.resolve(
            question, classification, field_kind, options
        )

        # Record learning statistics
        used_llm = False
        if answer is not None:
            self.record_resolution_outcome(question, source, True, used_llm)
            return source, answer, confidence, explanation

        # Legacy knowledge fallback
        legacy_answer = self.legacy_knowledge.get_answer(question)
        if legacy_answer:
            self.record_resolution_outcome(question, "legacy_knowledge", True, used_llm)
            return "legacy_knowledge", legacy_answer, 0.9, "legacy_knowledge_match"

        self.record_resolution_outcome(question, "unresolved", False, used_llm)
        return None, None, 0.0, "unresolved"

    def learn_from_resolution(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None,
        llm_mapping: dict[str, Any] | None,
        options: list[str] | None = None,
    ) -> CandidateMapping | None:
        """Process a resolution result for learning."""
        self.initialize()

        derived_result = None
        if llm_mapping:
            intent = llm_mapping.get("intent")
            entity = llm_mapping.get("entity", "")
            parameters = llm_mapping.get("parameters", {})
            if intent:
                derived_result = self.derived_engine.derive(intent, entity, parameters)

        return self.learning_pipeline.process_unknown_question(
            question, classification, field_kind, llm_mapping, derived_result, options
        )

    def record_learning_validation(
        self,
        mapping_id: str,
        success: bool,
        validation_type: str = "deterministic",
        details: dict[str, Any] | None = None,
    ) -> bool:
        """Record a validation for a candidate mapping."""
        return self.learning_pipeline.record_validation(mapping_id, success, validation_type, details)

    def get_fact(self, key: str) -> Any:
        """Get a canonical fact value."""
        return self.fact_store.get_value(key)

    def set_fact(
        self,
        key: str,
        value: Any,
        fact_type: FactType,
        source: FactSource = FactSource.USER,
    ) -> Fact:
        """Set a canonical fact."""
        return self.fact_store.set(key, value, fact_type, source)

    def add_entity_alias(self, entity_id: str, alias: str) -> bool:
        """Add an alias to an entity."""
        return self.entity_registry.add_alias(entity_id, alias)

    def migrate_legacy_knowledge(self) -> dict[str, int]:
        """Migrate legacy knowledge entries to new architecture."""
        stats = {
            "total": 0,
            "migrated": 0,
            "candidates": 0,
            "skipped": 0,
        }

        legacy_data = self.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})

        for canonical, entry in answers.items():
            stats["total"] += 1
            if not isinstance(entry, dict):
                stats["skipped"] += 1
                continue

            question = entry.get("question", "")
            answer = entry.get("answer", entry.get("value", ""))

            if not question or not answer:
                stats["skipped"] += 1
                continue

            # Try to classify and create candidate mapping
            from apps.forms.classifier import get_classifier
            classifier = get_classifier()

            # Create a mock field for classification
            class MockField:
                def __init__(self, q, kind=FieldKind.TEXT):
                    self.question = q
                    self.kind = kind
                    self.context = ""
                    self.options = []

            mock_field = MockField(question)
            classification = classifier.classify(mock_field)

            if classification.category == QuestionCategory.UNKNOWN:
                stats["skipped"] += 1
                continue

            # Extract concept
            concept = self.semantic_mapper.category_to_concept(classification.category)
            entity = ""

            if concept in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS"):
                entity = self.semantic_mapper.parameter_extractor._extract_skill(question)
            elif concept in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
                entity = self.semantic_mapper.parameter_extractor._extract_country(question)

            # Try to validate with derived engine
            derived = self.derived_engine.derive(concept, entity)
            if derived.success and str(derived.value).strip().lower() == str(answer).strip().lower():
                # This is derivable - create authoritative mapping directly
                mapping = SemanticMapping(
                    mapping_id=f"migrated_{canonical}",
                    pattern=question,
                    normalized_pattern=self.semantic_mapper._normalize(question),
                    intent=concept,
                    entity_extractor="skill" if entity else "country" if entity else "",
                    parameters={"skill": entity} if entity else {"country": entity} if entity else {},
                    field_kind="text",
                    confidence=0.9,
                    status="authoritative",
                    source="migrated",
                    created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    promoted_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                )
                self.semantic_mapper.add_learned_mapping(mapping)
                self.resolution_index.add_mapping(mapping)
                stats["migrated"] += 1
            else:
                # Create candidate for review
                self._candidate_counter = getattr(self, '_candidate_counter', 0) + 1
                mapping_id = f"candidate_migrated_{self._candidate_counter}"
                candidate = CandidateMapping(
                    mapping_id=mapping_id,
                    question=question,
                    normalized_question=self.semantic_mapper._normalize(question),
                    intent=concept,
                    entity=entity,
                    parameters={"skill": entity} if entity else {"country": entity} if entity else {},
                    field_kind="text",
                    source="migrated",
                    confidence=0.7,
                    created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                )
                self.learning_pipeline._candidates[mapping_id] = candidate
                stats["candidates"] += 1

        return stats

    # ============================================================
    # ADAPTIVE INTELLIGENCE METHODS
    # ============================================================

    def learn_question_pattern(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None,
        concept: QuestionConcept,
        source: str = "learned",
        validation_success: bool = False,
    ) -> QuestionPattern | None:
        """Learn a question pattern from a successful resolution."""
        self.initialize()
        return self.semantic_mapper.learn_pattern(
            question, concept, field_kind, source, validation_success
        )

    def get_learning_stats(self) -> dict[str, Any]:
        """Get comprehensive learning statistics."""
        self.initialize()
        stats = self.learning_pipeline.get_stats()
        stats.update(self.semantic_mapper.get_learning_stats())
        stats.update(self.resolution_index.get_stats())
        return stats

    def promote_semantic_cluster(self, cluster_key: str) -> bool:
        """Promote a semantic cluster to authoritative."""
        self.initialize()
        return self.semantic_mapper.promote_cluster(cluster_key)

    def learn_option_semantic(
        self,
        concept: str,
        option_text: str,
        semantic_value: str,
        field_kind: FieldKind | None = None,
        source: str = "learned",
    ) -> OptionSemantic:
        """Learn the semantic meaning of a form option."""
        self.initialize()
        return self.semantic_mapper.learn_option_semantic(concept, option_text, semantic_value, field_kind, source)

    def resolve_option_semantic(self, concept: str, option_text: str) -> str | None:
        """Resolve an option to its semantic value."""
        self.initialize()
        return self.semantic_mapper.resolve_option_semantic(concept, option_text)

    def promote_option_semantic(self, concept: str, option_text: str) -> bool:
        """Promote an option semantic to authoritative."""
        self.initialize()
        return self.semantic_mapper.promote_option_semantic(concept, option_text)

    def get_hot_patterns(self, limit: int = 20) -> list[QuestionPattern]:
        """Get most frequently used question patterns."""
        self.initialize()
        return self.semantic_mapper.get_hot_patterns(limit)

    def get_hot_mappings(self, limit: int = 20) -> list[Any]:
        """Get most frequently used mappings from resolution index."""
        self.initialize()
        return self.resolution_index.get_hot_mappings(limit)

    def cleanup_stale_candidates(self) -> int:
        """Remove stale learning candidates."""
        self.initialize()
        return self.learning_pipeline.cleanup_stale_candidates()

    def get_missing_rule_candidates(self) -> list[RuleCandidate]:
        """Get discovered missing rule candidates."""
        self.initialize()
        return self.learning_pipeline.get_rule_candidates()

    def get_missing_entity_candidates(self) -> list[EntityCandidate]:
        """Get discovered missing entity candidates."""
        self.initialize()
        return self.learning_pipeline.get_entity_candidates()

    def get_missing_fact_requirements(self) -> list[FactRequirement]:
        """Get identified missing fact requirements."""
        self.initialize()
        return self.learning_pipeline.get_fact_requirements()

    def promote_entity_candidate(self, candidate_id: str) -> bool:
        """Promote an entity candidate to the registry."""
        self.initialize()
        return self.learning_pipeline.promote_entity_candidate(candidate_id)

    def record_resolution_outcome(
        self,
        question: str,
        source: str,
        success: bool,
        used_llm: bool = False,
    ) -> None:
        """Record resolution outcome for learning statistics."""
        self.initialize()
        self.learning_pipeline.record_resolution_outcome(question, source, success, used_llm)
        if source in ("runtime_cache", "hot_cache", "exact_index", "question_pattern"):
            self.resolution_index.record_learning_event("pattern_promoted")

    def invalidate_caches_for_mapping(self, mapping_id: str) -> None:
        """Invalidate caches when a mapping changes."""
        self.initialize()
        self.resolution_index.invalidate_cache_for_mapping(mapping_id)

    def invalidate_caches_for_entity(self, entity: str) -> None:
        """Invalidate caches when an entity changes."""
        self.initialize()
        self.resolution_index.invalidate_cache_for_entity(entity)

    def get_all_question_patterns(self) -> list[QuestionPattern]:
        """Get all learned question patterns."""
        self.initialize()
        return self.semantic_mapper.all_patterns()

    def get_all_semantic_clusters(self) -> list[SemanticCluster]:
        """Get all semantic clusters."""
        self.initialize()
        return self.semantic_mapper.all_clusters()

    def get_all_option_semantics(self) -> list[OptionSemantic]:
        """Get all learned option semantics."""
        self.initialize()
        return list(self.semantic_mapper._option_semantics.values())

    def get_all_candidates(self) -> list[CandidateMapping]:
        """Get all candidate mappings."""
        self.initialize()
        return self.learning_pipeline.get_all_candidates()

    def discover_missing_entity(self, question: str, entity_text: str, entity_type) -> EntityCandidate:
        """Discover a missing entity candidate."""
        self.initialize()
        from apps.knowledge.facts.entities import EntityType
        if isinstance(entity_type, str):
            entity_type = EntityType(entity_type)
        return self.learning_pipeline.discover_missing_entity(question, entity_text, entity_type)

    # ============================================================
    # KNOWLEDGE ANALYTICS METHODS
    # ============================================================

    def get_knowledge_inventory(self):
        """Get unified knowledge inventory."""
        self.initialize()
        from apps.knowledge.analytics.inventory import create_knowledge_inventory
        return create_knowledge_inventory(self)

    def get_health_report(self):
        """Get comprehensive knowledge health report."""
        self.initialize()
        from apps.knowledge.analytics.health import create_health_report
        return create_health_report(self)

    def find_duplicates(self) -> list:
        """Find all duplicate groups."""
        self.initialize()
        from apps.knowledge.analytics.deduplication import DuplicateDetector
        detector = DuplicateDetector(self)
        return detector.find_all_duplicates()

    def find_conflicts(self) -> list:
        """Find all conflicts."""
        self.initialize()
        from apps.knowledge.analytics.conflicts import ConflictDetector
        detector = ConflictDetector(self)
        return detector.find_all_conflicts()

    def analyze_legacy(self) -> dict:
        """Analyze legacy knowledge."""
        self.initialize()
        from apps.knowledge.analytics.legacy import LegacyAnalyzer
        analyzer = LegacyAnalyzer(self)
        return analyzer.classify_all()

    def get_usage_analysis(self) -> dict:
        """Get usage analytics."""
        self.initialize()
        from apps.knowledge.analytics.usage import UsageAnalyzer
        analyzer = UsageAnalyzer(self)
        return analyzer.get_usage_summary()

    def get_quality_scores(self) -> dict:
        """Get quality scores for all knowledge items."""
        self.initialize()
        from apps.knowledge.analytics.quality import QualityScorer
        scorer = QualityScorer(self)
        return scorer.get_quality_distribution()

    def create_curation_plan(self, mode = None) -> Any:
        """Create a curation plan."""
        self.initialize()
        from apps.knowledge.analytics.curation import CurationEngine, CurationMode
        if mode is None:
            mode = CurationMode.ANALYZE_ONLY
        engine = CurationEngine(self)
        return engine.create_plan(mode)

    def execute_curation_plan(self, plan, dry_run: bool = True):
        """Execute a curation plan."""
        self.initialize()
        from apps.knowledge.analytics.curation import CurationEngine
        engine = CurationEngine(self)
        return engine.execute_plan(plan, dry_run)

    def check_schema(self) -> dict:
        """Check schema compatibility."""
        self.initialize()
        from apps.knowledge.analytics.schema import SchemaVersionManager
        manager = SchemaVersionManager(self)
        return manager.verify_compatibility()

    def run_migrations(self, store_names: list[str] | None = None) -> dict:
        """Run schema migrations."""
        self.initialize()
        from apps.knowledge.analytics.schema import SchemaVersionManager
        manager = SchemaVersionManager(self)
        return manager.run_migrations(store_names)

    def check_indexes(self):
        """Check index health."""
        self.initialize()
        from apps.knowledge.analytics.indexes import IndexHealthChecker
        checker = IndexHealthChecker(self)
        return checker.check_index_health()

    def rebuild_indexes(self) -> dict:
        """Rebuild resolution indexes."""
        self.initialize()
        from apps.knowledge.analytics.indexes import IndexHealthChecker
        checker = IndexHealthChecker(self)
        return checker.rebuild_indexes()

    def find_orphans(self) -> list:
        """Find orphaned references."""
        self.initialize()
        from apps.knowledge.analytics.orphans import OrphanDetector
        detector = OrphanDetector(self)
        return detector.find_all_orphans()

    def create_snapshot(self, tags: list[str] | None = None):
        """Create a knowledge snapshot."""
        self.initialize()
        from apps.knowledge.analytics.snapshots import SnapshotManager
        manager = SnapshotManager(self)
        return manager.create_snapshot(tags)

    def list_snapshots(self) -> list:
        """List available snapshots."""
        self.initialize()
        from apps.knowledge.analytics.snapshots import SnapshotManager
        manager = SnapshotManager(self)
        return manager.list_snapshots()

    def diff_snapshots(self, from_id: str, to_id: str):
        """Diff two snapshots."""
        self.initialize()
        from apps.knowledge.analytics.snapshots import SnapshotManager
        manager = SnapshotManager(self)
        return manager.diff_snapshots(from_id, to_id)

    def rollback_snapshot(self, snapshot_id: str) -> dict:
        """Rollback to a snapshot."""
        self.initialize()
        from apps.knowledge.analytics.snapshots import SnapshotManager
        manager = SnapshotManager(self)
        return manager.rollback_to_snapshot(snapshot_id)

    def analyze_drift(self, days: int = 7):
        """Analyze knowledge drift."""
        self.initialize()
        from apps.knowledge.analytics.drift import DriftAnalyzer
        analyzer = DriftAnalyzer(self)
        return analyzer.analyze_drift(days)

    def check_drift_alerts(self, days: int = 7) -> list:
        """Check for drift alerts."""
        self.initialize()
        from apps.knowledge.analytics.drift import DriftAnalyzer
        analyzer = DriftAnalyzer(self)
        return analyzer.check_drift_alerts(days)

    def get_resolution_distribution(self):
        """Get resolution path distribution."""
        self.initialize()
        from apps.knowledge.analytics.drift import DriftAnalyzer
        analyzer = DriftAnalyzer(self)
        return analyzer.get_resolution_distribution()

    def analyze_gaps(self) -> dict:
        """Analyze knowledge gaps."""
        self.initialize()
        from apps.knowledge.analytics.gaps import GapAnalyzer
        analyzer = GapAnalyzer(self)
        return analyzer.analyze_gaps()

    def get_roi_report(self) -> dict:
        """Get ROI report for knowledge gaps."""
        self.initialize()
        from apps.knowledge.analytics.gaps import GapAnalyzer
        analyzer = GapAnalyzer(self)
        return analyzer.generate_roi_report()

    def run_maintenance(self, mode = None, **kwargs):
        """Run maintenance cycle."""
        self.initialize()
        from apps.knowledge.analytics.maintenance import MaintenanceRunner, MaintenanceMode
        if mode is None:
            mode = MaintenanceMode.ANALYZE_ONLY
        runner = MaintenanceRunner(self)
        return runner.run_maintenance(mode, **kwargs)

    def get_analytics_cli(self):
        """Get CLI interface for analytics."""
        self.initialize()
        from apps.knowledge.analytics.cli import KnowledgeAnalyticsCLI
        return KnowledgeAnalyticsCLI(self)


_global_core: KnowledgeCore | None = None


def get_knowledge_core(
    facts_path: str | Path = "config/facts.json",
    knowledge_path: str | Path = "config/knowledge.json",
    profile_path: str | Path = "config/profile.json",
) -> KnowledgeCore:
    global _global_core
    if _global_core is None:
        _global_core = KnowledgeCore(facts_path, knowledge_path, profile_path)
    return _global_core