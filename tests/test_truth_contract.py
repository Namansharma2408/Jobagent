"""Tests for the Candidate Truth operating contract."""
import sys
sys.path.insert(0, ".")

from apps.knowledge.answering_policy import (
    AnswerMode,
    classify_answer_mode,
    detect_fact_contradiction,
    has_experience,
    may_auto_submit,
    resolve_location_context,
    answer_location_question,
    safety_gate,
)
from apps.knowledge.question_mapping import map_question_to_facts
from apps.knowledge.truth_resolver import resolve_truth
from apps.knowledge.facts.store import FactStore, FactType, FactSource
from apps.knowledge.canonical_seed import seed_canonical_facts


class TestLocationPolicy:
    def test_current_vs_permanent_not_contradiction(self):
        existing = {"current_living_city": "Bhilai"}
        assert detect_fact_contradiction("permanent_home_city", "Kurukshetra", existing) is None

    def test_two_employers_contradiction(self):
        existing = {"current_company": "Ecera Systems"}
        assert detect_fact_contradiction("current_company", "Google", existing) is not None

    def test_generic_city_collapse_blocked(self):
        assert detect_fact_contradiction("city", "Bhilai", {"current_living_city": "Bhilai"}) is not None

    def test_location_contexts(self):
        assert resolve_location_context("Where do you currently live?") == "current_living"
        assert resolve_location_context("What is your permanent address?") == "permanent_home"
        assert resolve_location_context("Where were you born?") == "birthplace"
        assert resolve_location_context("Where is your college?") == "college"

    def test_location_answers(self):
        ans, ctx, conf = answer_location_question("Where are you currently located?")
        assert ans == "Bhilai, Chhattisgarh, India"
        ans, ctx, conf = answer_location_question("What is your permanent/home address?")
        assert ans == "Kurukshetra, Haryana, India"
        ans, ctx, conf = answer_location_question("Where were you born?")
        assert ans == "Kurukshetra, Haryana, India"


class TestAnswerModes:
    def test_contract_examples(self):
        assert classify_answer_mode("Do you know Python?")[0] == AnswerMode.AUTO_FILL
        assert classify_answer_mode("What is your expected salary?")[0] == AnswerMode.ASK_USER
        assert classify_answer_mode("How many years of React experience do you have?")[0] == AnswerMode.VERIFY
        assert classify_answer_mode("Why are you interested in this company?")[0] == AnswerMode.JOB_CONTEXT
        assert classify_answer_mode("Questions that require a future answer")[0] == AnswerMode.DO_NOT_ANSWER

    def test_unsupported_tech_autofill_no(self):
        mode, _ = classify_answer_mode("Do you have hands-on terraform experience?")
        assert mode == AnswerMode.AUTO_FILL
        prov = resolve_truth("Do you have hands-on terraform experience?")
        assert prov.answer == "No"

    def test_portfolio_ask_user(self):
        assert classify_answer_mode("What is your portfolio website URL?")[0] == AnswerMode.ASK_USER


class TestNoExperiencePolicy:
    def test_supported(self):
        assert has_experience("Python") is True
        assert has_experience("Neo4j") is True

    def test_unsupported(self):
        for t in ["AWS", "Terraform", "Go", "Rust", "Scala", "Spark", "Swift", "Spring Boot", "Kubernetes"]:
            assert has_experience(t) is False, t

    def test_unknown_is_none(self):
        assert has_experience("Cobol") is None


class TestSafetyGate:
    def test_ask_user_blocks_submit(self):
        r = safety_gate(question="expected salary?", answer="100", answer_mode=AnswerMode.ASK_USER,
                        confidence=1.0, has_source=True)
        assert not r.ok

    def test_low_confidence_blocks(self):
        r = safety_gate(question="degree?", answer="B.Tech", answer_mode=AnswerMode.AUTO_FILL,
                        confidence=0.5, has_source=True)
        assert not r.ok

    def test_valid_autofill_passes(self):
        r = safety_gate(question="degree?", answer="B.Tech", answer_mode=AnswerMode.AUTO_FILL,
                        confidence=0.98, has_source=True)
        assert r.ok


class TestConfidencePolicy:
    def test_thresholds(self):
        assert may_auto_submit(0.98) is True
        assert may_auto_submit(0.90) is False
        assert may_auto_submit(0.92, derived_or_contextual=True) is True
        assert may_auto_submit(0.98, is_sensitive=True) is False
        assert may_auto_submit(0.98, has_contradiction=True) is False


class TestTruthResolver:
    def test_current_employment(self):
        p = resolve_truth("Are you currently employed?")
        assert p.answer == "Yes"

    def test_current_location(self):
        p = resolve_truth("Where are you currently located?")
        assert p.answer == "Bhilai, Chhattisgarh, India"

    def test_permanent(self):
        p = resolve_truth("What is your permanent/home address?")
        assert "Kurukshetra" in p.answer

    def test_payments(self):
        p = resolve_truth("Have you worked on payment systems?")
        assert p.answer.lower().startswith("yes")

    def test_salary_ask_user(self):
        p = resolve_truth("What is your expected salary?")
        assert p.answer_mode == AnswerMode.ASK_USER
        assert p.answer == ""

    def test_job_context_needs_context(self):
        p = resolve_truth("Why are you interested in this company?")
        assert p.answer_mode == AnswerMode.JOB_CONTEXT
        assert p.answer == ""
        p2 = resolve_truth("Why are you interested in this company?",
                           job_context={"company": "Hightouch", "role": "SWE"})
        assert "Hightouch" in p2.answer


class TestFactModel:
    def test_context_temporal_status(self, tmp_path):
        store = FactStore(tmp_path / "f.json")
        f = store.set("current_living_city", "Bhilai", FactType.STRING,
                      source=FactSource.USER, context="current_residence_for_study",
                      status="active", source_reference="contract §3")
        assert f.context == "current_residence_for_study"
        assert f.status == "active"
        assert f.is_active()
        # Refuse to collapse contexts.
        f2 = store.set("current_living_city", "Kurukshetra", FactType.STRING,
                       source=FactSource.USER, context="family_home_and_birthplace")
        assert store.get("current_living_city").value == "Bhilai"

    def test_seed(self, tmp_path):
        store = FactStore(tmp_path / "f.json")
        stats = seed_canonical_facts(store)
        assert stats["seeded"] > 50
        assert store.get("current_living_city").value == "Bhilai"
        assert store.get("permanent_home_city").value == "Kurukshetra"
        assert store.get("birth_city").value == "Kurukshetra"
        assert store.get("skill.aws").get_typed_value() is False


class TestQuestionMapping:
    def test_mapping(self):
        keys, _ = map_question_to_facts("Where are you currently located?")
        assert "current_living_city" in keys
        keys, _ = map_question_to_facts("What company do you currently work for?")
        assert keys == ["employment.current_company"]
