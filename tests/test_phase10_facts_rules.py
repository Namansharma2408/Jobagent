"""Tests for Phase 10: Canonical Fact Store + Deterministic Derived Answer Engine + Self-Learning Resolution Index"""

import pytest
from datetime import date

from apps.knowledge.facts.store import (
    FactStore, Fact, FactSource, FactType, FactProvenance,
    create_fact_from_profile, load_profile_into_fact_store
)
from apps.knowledge.store import KnowledgeStore
from apps.knowledge.facts.entities import (
    EntityRegistry, CanonicalEntity, EntityType, EntityAlias
)
from apps.knowledge.rules.engine import RuleEngine, RuleResult
from apps.knowledge.rules.derived import DerivedAnswerEngine, create_derived_answer_engine
from apps.knowledge.mappings.semantic import (
    SemanticMapper, ParameterExtractor, SemanticMapping, QuestionConcept
)
from apps.knowledge.indexes.resolution_index import ResolutionIndex, create_resolution_index
from apps.knowledge.learning.learning_pipeline import (
    LearningPipeline, CandidateMapping, PromotionPolicy, create_learning_pipeline
)
from apps.knowledge.core import KnowledgeCore
from apps.forms.classifier import QuestionCategory, get_classifier
from apps.forms.models import FieldKind, FormField, FormOption
from apps.forms.country_resolver import CountryCodeResolver


class TestFactStore:
    """Tests for the canonical fact store."""

    def test_create_fact_store(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        assert store.count() == 0

    def test_set_and_get_fact(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        fact = store.set("test.key", "test_value", FactType.STRING, FactSource.USER)
        assert fact.key == "test.key"
        assert fact.get_value() == "test_value"
        assert fact.value_type == FactType.STRING
        assert fact.provenance.source == FactSource.USER

        retrieved = store.get("test.key")
        assert retrieved is not None
        assert retrieved.get_value() == "test_value"

    def test_fact_types(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        
        store.set("int_key", 42, FactType.INTEGER, FactSource.USER)
        assert store.get_value("int_key") == 42
        
        store.set("float_key", 3.14, FactType.FLOAT, FactSource.USER)
        assert store.get_value("float_key") == 3.14
        
        store.set("bool_key", True, FactType.BOOLEAN, FactSource.USER)
        assert store.get_value("bool_key") is True
        
        store.set("date_key", "2024-01-15", FactType.DATE, FactSource.USER)
        assert store.get_value("date_key") == "2024-01-15"

    def test_source_priority(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        
        # Set with USER source (highest priority)
        store.set("key", "user_value", FactType.STRING, FactSource.USER)
        
        # Try to overwrite with LLM_INFERENCE (lower priority)
        store.set("key", "llm_value", FactType.STRING, FactSource.LLM_INFERENCE)
        
        # USER value should remain
        assert store.get_value("key") == "user_value"

    def test_fact_provenance(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        fact = store.set("key", "value", FactType.STRING, FactSource.VERIFIED_PROFILE, confidence=0.95)
        
        assert fact.provenance.source == FactSource.VERIFIED_PROFILE
        assert fact.provenance.confidence == 0.95
        assert fact.provenance.editable is False  # VERIFIED_PROFILE should not be editable by default

    def test_get_by_prefix(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        store.set("skills.python.started_at", "2020-01-01", FactType.DATE, FactSource.USER)
        store.set("skills.javascript.started_at", "2021-01-01", FactType.DATE, FactSource.USER)
        store.set("other.key", "value", FactType.STRING, FactSource.USER)
        
        skills = store.get_by_prefix("skills.")
        assert len(skills) == 2

    def test_delete_fact(self, tmp_path):
        store = FactStore(tmp_path / "facts.json")
        store.set("key", "value", FactType.STRING, FactSource.USER)
        assert store.delete("key") is True
        assert store.get("key") is None
        assert store.delete("nonexistent") is False


class TestEntityRegistry:
    """Tests for the entity registry."""

    def test_default_entities_loaded(self):
        registry = EntityRegistry()
        registry.initialize_defaults()
        
        # Check skills
        python = registry.get("python")
        assert python is not None
        assert python.name == "Python"
        assert python.entity_type == EntityType.SKILL
        assert "py" in [a.alias for a in python.aliases]
        
        # Check countries
        india = registry.get("india")
        assert india is not None
        assert india.name == "India"
        assert india.entity_type == EntityType.COUNTRY

    def test_resolve_entity(self):
        registry = EntityRegistry()
        registry.initialize_defaults()
        
        entity = registry.resolve("Python")
        assert entity is not None
        assert entity.id == "python"
        
        entity = registry.resolve("JS")
        assert entity is not None
        assert entity.id == "javascript"

    def test_find_in_text(self):
        registry = EntityRegistry()
        registry.initialize_defaults()
        
        found = registry.find_in_text("How many years of Python experience?")
        assert len(found) >= 1
        assert any(e.id == "python" for e in found)
        
        # Should not match partial words
        found = registry.find_in_text("What is your phone country code?")
        germany_found = any(e.id == "germany" for e in found)
        assert not germany_found, "Should not match 'de' in 'code'"

    def test_add_alias(self):
        registry = EntityRegistry()
        registry.initialize_defaults()
        
        registry.add_alias("python", "python3", confidence=0.9, source="learned")
        entity = registry.resolve("python3")
        assert entity is not None
        assert entity.id == "python"


class TestRuleEngine:
    """Tests for the rule engine."""

    @pytest.fixture
    def engine(self, tmp_path):
        store = load_profile_into_fact_store("config/profile.json", tmp_path / "facts.json")
        entities = EntityRegistry()
        entities.initialize_defaults()
        return RuleEngine(store, entities)

    def test_experience_years(self, engine):
        result = engine.evaluate("EXPERIENCE_YEARS", {"skill": "Python", "rule_type": "EXPERIENCE_YEARS"})
        assert result.success
        assert result.value == 2
        assert "skills.experience_years" in result.dependencies

    def test_experience_months(self, engine):
        result = engine.evaluate("EXPERIENCE_MONTHS", {"skill": "Python", "rule_type": "EXPERIENCE_MONTHS"})
        assert result.success
        assert result.value == 24  # 2 years * 12

    def test_country_code(self, engine):
        result = engine.evaluate("COUNTRY_CODE", {"country": "India", "rule_type": "COUNTRY_CODE"})
        assert result.success
        assert result.value == "+91"

    def test_work_authorization(self, engine):
        result = engine.evaluate("WORK_AUTHORIZATION", {"rule_type": "WORK_AUTHORIZATION", "target_country": "India"})
        assert result.success
        assert result.value is True

    def test_sponsorship_required(self, engine):
        result = engine.evaluate("SPONSORSHIP_REQUIRED", {"rule_type": "SPONSORSHIP_REQUIRED"})
        assert result.success
        assert result.value is False

    def test_missing_fact_returns_error(self, engine):
        result = engine.evaluate("EXPERIENCE_YEARS", {"skill": "NonExistentSkill", "rule_type": "EXPERIENCE_YEARS"})
        assert not result.success
        assert "No experience data found" in result.error


class TestDerivedAnswerEngine:
    """Tests for the derived answer engine."""

    @pytest.fixture
    def derived_engine(self, tmp_path):
        store = load_profile_into_fact_store("config/profile.json", tmp_path / "facts.json")
        entities = EntityRegistry()
        entities.initialize_defaults()
        rule_engine = RuleEngine(store, entities)
        return DerivedAnswerEngine(store, entities, rule_engine)

    def test_derive_experience_years(self, derived_engine):
        result = derived_engine.derive_experience_years("Python")
        assert result.success
        assert result.value == 2
        assert result.concept == "EXPERIENCE_YEARS"
        assert result.entity == "Python"
        assert result.rule_id == "EXPERIENCE_YEARS"

    def test_derive_country_code(self, derived_engine):
        result = derived_engine.derive_country_code("India")
        assert result.success
        assert result.value == "+91"

    def test_derive_work_authorization(self, derived_engine):
        result = derived_engine.derive_work_authorization("India")
        assert result.success
        assert result.value is True

    def test_derive_sponsorship_required(self, derived_engine):
        result = derived_engine.derive_sponsorship_required()
        assert result.success
        assert result.value is False


class TestSemanticMapper:
    """Tests for the semantic mapper."""

    @pytest.fixture
    def mapper(self):
        entities = EntityRegistry()
        entities.initialize_defaults()
        return SemanticMapper(entities)

    def test_builtin_mappings(self, mapper):
        mapper.initialize()
        assert len(mapper._builtin_mappings) > 0
        
        # Check experience mappings
        exp_mappings = [m for m in mapper._builtin_mappings if m.intent == "EXPERIENCE_YEARS"]
        assert len(exp_mappings) > 0

    def test_map_experience_question(self, mapper):
        mapper.initialize()
        from apps.forms.classifier import get_classifier, ClassificationResult
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.TEXT
                self.context = ""
                self.options = []
        
        field = MockField("How many years of Python experience?")
        classification = classifier.classify(field)
        
        concept = mapper.map_question(field.question, classification, field.kind)
        assert concept.intent == "EXPERIENCE_YEARS"
        assert concept.entity == "python"
        assert concept.parameters.get("skill") == "python"

    def test_map_country_code_question(self, mapper):
        mapper.initialize()
        from apps.forms.classifier import get_classifier
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.SELECT
                self.context = ""
                self.options = []
        
        field = MockField("What is your phone country code?")
        classification = classifier.classify(field)
        
        concept = mapper.map_question(field.question, classification, field.kind)
        assert concept.intent == "COUNTRY_CODE"
        # Entity extraction may not find country in this question


class TestResolutionIndex:
    """Tests for the resolution index."""

    @pytest.fixture
    def index(self, tmp_path):
        store = load_profile_into_fact_store("config/profile.json", tmp_path / "facts.json")
        entities = EntityRegistry()
        entities.initialize_defaults()
        mapper = SemanticMapper(entities)
        mapper.initialize()
        rule_engine = RuleEngine(store, entities)
        derived = DerivedAnswerEngine(store, entities, rule_engine)
        return ResolutionIndex(store, entities, mapper, derived)

    def test_build_index(self, index):
        index.build()
        assert index._built
        assert len(index._exact_index) > 0

    def test_lookup_experience_question(self, index):
        index.build()
        from apps.forms.classifier import get_classifier
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.TEXT
                self.context = ""
                self.options = []
        
        field = MockField("How many years of Python experience?")
        classification = classifier.classify(field)
        
        source, answer, confidence, explanation = index.resolve(
            field.question, classification, field.kind
        )
        assert source is not None
        assert answer == "2"
        assert "EXPERIENCE_YEARS" in source

    def test_lookup_country_code(self, index):
        index.build()
        from apps.forms.classifier import get_classifier
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.SELECT
                self.context = ""
                self.options = []
        
        field = MockField("What is your phone country code?")
        classification = classifier.classify(field)
        
        source, answer, confidence, explanation = index.resolve(
            field.question, classification, field.kind
        )
        assert source is not None
        assert answer == "+91"

    def test_runtime_cache(self, index):
        index.build()
        from apps.forms.classifier import get_classifier
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.TEXT
                self.context = ""
                self.options = []
        
        field = MockField("How many years of Python experience?")
        classification = classifier.classify(field)
        
        # First call
        source1, answer1, conf1, _ = index.resolve(field.question, classification, field.kind)
        assert source1 is not None
        
        # Second call should hit cache
        source2, answer2, conf2, _ = index.resolve(field.question, classification, field.kind)
        assert source2 == "runtime_cache"
        assert answer2 == answer1


class TestLearningPipeline:
    """Tests for the learning pipeline."""

    @pytest.fixture
    def pipeline(self, tmp_path):
        store = load_profile_into_fact_store("config/profile.json", tmp_path / "facts.json")
        entities = EntityRegistry()
        entities.initialize_defaults()
        mapper = SemanticMapper(entities)
        mapper.initialize()
        rule_engine = RuleEngine(store, entities)
        derived = DerivedAnswerEngine(store, entities, rule_engine)
        index = ResolutionIndex(store, entities, mapper, derived)
        index.build()
        return LearningPipeline(store, mapper, derived, index)

    def test_create_candidate_from_llm_mapping(self, pipeline):
        from apps.forms.classifier import get_classifier, ClassificationResult
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.TEXT
                self.context = ""
                self.options = []
        
        field = MockField("How many years of Python experience?")
        classification = classifier.classify(field)
        
        llm_mapping = {
            "intent": "EXPERIENCE_YEARS",
            "entity": "python",
            "parameters": {"skill": "python"},
            "confidence": 0.9
        }
        
        candidate = pipeline.process_unknown_question(
            field.question, classification, field.kind, llm_mapping, None
        )
        
        assert candidate is not None
        assert candidate.intent == "EXPERIENCE_YEARS"
        assert candidate.entity == "python"
        assert candidate.status == "candidate"

    def test_promotion_after_validations(self, pipeline):
        from apps.forms.classifier import get_classifier
        
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q):
                self.question = q
                self.kind = FieldKind.TEXT
                self.context = ""
                self.options = []
        
        field = MockField("How many years of Python experience?")
        classification = classifier.classify(field)
        
        llm_mapping = {
            "intent": "EXPERIENCE_YEARS",
            "entity": "python",
            "parameters": {"skill": "python"},
            "confidence": 0.9
        }
        
        candidate = pipeline.process_unknown_question(
            field.question, classification, field.kind, llm_mapping, None
        )
        
        # Record validations
        for i in range(3):
            pipeline.record_validation(candidate.mapping_id, True, "deterministic")
        
        # Candidate should be promoted (removed from candidates)
        assert candidate.mapping_id not in pipeline._candidates
        
# Mapping should be in semantic mapper as authoritative
        mappings = pipeline.semantic_mapper.all_mappings()
        auth_mappings = [m for m in mappings if m.status == "authoritative" and m.source == "LLM"]
        assert len(auth_mappings) > 0


class TestKnowledgeCore:
    """Tests for the unified knowledge core."""

    @pytest.fixture
    def core(self, tmp_path):
        return KnowledgeCore(
            facts_path=tmp_path / "facts.json",
            knowledge_path=tmp_path / "knowledge.json",
            profile_path="config/profile.json"
        )

    def test_initialize(self, core):
        core.initialize()
        assert core.fact_store.count() > 0
        assert core.resolution_index._built

    def test_resolve_questions(self, core):
        core.initialize()
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q, kind=FieldKind.TEXT):
                self.question = q
                self.kind = kind
                self.context = ""
                self.options = []
        
        questions_and_expected = [
            ("How many years of Python experience?", "2"),
            ("What is your phone country code?", "+91"),
            ("What country do you live in?", "India"),
            ("Are you legally authorized to work in India?", "True"),
            ("Will you require sponsorship?", "False"),
        ]
        
        for question, expected in questions_and_expected:
            field = MockField(question)
            classification = classifier.classify(field)
            source, answer, confidence, explanation = core.resolve_question(
                question, classification, field.kind
            )
            assert source is not None, f"Failed to resolve: {question}"
            assert str(answer) == expected, f"Wrong answer for {question}: got {answer}, expected {expected}"

    def test_migrate_legacy_knowledge(self, core):
        core.initialize()
        # Use real knowledge file for migration test
        core.legacy_knowledge = KnowledgeStore("config/knowledge.json")
        stats = core.migrate_legacy_knowledge()
        assert stats["total"] > 0
        assert stats["migrated"] >= 0


class TestIntegration:
    """Integration tests for the full pipeline."""

    def test_full_pipeline_with_select_field(self):
        """Test resolution with SELECT field kind and options."""
        core = KnowledgeCore(profile_path="config/profile.json")
        core.initialize()
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q, kind=FieldKind.SELECT):
                self.question = q
                self.kind = kind
                self.context = ""
                self.options = [
                    type('Option', (), {'label': 'India', 'value': 'IN'})(),
                    type('Option', (), {'label': 'United States', 'value': 'US'})(),
                ]
        
        field = MockField("What country do you live in?", FieldKind.SELECT)
        classification = classifier.classify(field)
        source, answer, confidence, explanation = core.resolve_question(
            field.question, classification, field.kind, [o.label for o in field.options]
        )
        assert source is not None
        assert answer in ["India", "IN"]

    def test_full_pipeline_with_radio_field(self):
        """Test resolution with RADIO field kind."""
        core = KnowledgeCore(profile_path="config/profile.json")
        core.initialize()
        classifier = get_classifier()
        
        class MockField:
            def __init__(self, q, kind=FieldKind.RADIO):
                self.question = q
                self.kind = kind
                self.context = ""
                self.options = [
                    type('Option', (), {'label': 'Yes', 'value': 'yes'})(),
                    type('Option', (), {'label': 'No', 'value': 'no'})(),
                ]
        
        field = MockField("Are you legally authorized to work in India?", FieldKind.RADIO)
        classification = classifier.classify(field)
        source, answer, confidence, explanation = core.resolve_question(
            field.question, classification, field.kind, [o.label for o in field.options]
        )
        assert source is not None
        assert answer in ["Yes", "yes", "True", "true"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

class TestPhoneCountryCodeOptionRange:
    def test_resolves_code_when_option_is_after_first_fifty(self):
        options = [
            FormOption(value=f"+{code}", label=f"Country {code}")
            for code in range(100, 170)
        ]
        options.append(FormOption(value="+91", label="India (+91)"))
        field = FormField(
            field_id="phone-country-code",
            question="Phone country code",
            canonical="phone_country_code",
            kind=FieldKind.SELECT,
            required=True,
            options=options,
        )

        result = CountryCodeResolver(
            {"phone_country_code": "+91"}
        ).resolve(field)

        assert result.answer == "+91"
        assert result.matched_option == options[-1]
