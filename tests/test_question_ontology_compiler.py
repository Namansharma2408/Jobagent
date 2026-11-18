from __future__ import annotations

import json
from pathlib import Path

import pytest

from apps.knowledge.compilation.compiler import compile_questions
from apps.knowledge.compilation.normalize import normalize_text
from apps.knowledge.compilation.pipeline import build
from apps.knowledge.compilation.rules import CONCEPTS
from apps.knowledge.compilation.validate import validate_compiled

ROOT = Path(__file__).resolve().parents[1]
HARVEST = ROOT / "tests" / "fixtures" / "question_ontology"


@pytest.fixture(scope="module")
def compiled_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("compiled-question-ontology")


@pytest.fixture(scope="module")
def artifacts(compiled_dir):
    result = build(HARVEST, compiled_dir)
    return result["artifacts"]


def _match(norm: str) -> str | None:
    from apps.knowledge.compilation.rules import (
        COMPANY_SPECIFIC_RULES,
        IGNORE_RULES,
        NOISE_RULES,
    )
    import re

    for r in IGNORE_RULES:
        if re.search(r["pattern"], norm):
            return "IGNORE"
    for r in NOISE_RULES:
        if re.search(r["pattern"], norm):
            return "NOISE"
    for r in COMPANY_SPECIFIC_RULES:
        if re.search(r["pattern"], norm):
            return "COMPANY_SPECIFIC"
    for spec in CONCEPTS:
        if any(re.search(m, norm) for m in spec.matchers):
            return spec.canonical_id
    return None


def test_compilation_produces_no_validation_errors(artifacts):
    assert validate_compiled(artifacts) == []


def test_no_unresolved(artifacts):
    assert artifacts["unresolved"] == []


def test_regression_corpus_positives(artifacts):
    for d in artifacts["dispositions"]:
        if d["disposition"] == "CANONICAL":
            assert d["canonical_id"] in {c.canonical_id for c in CONCEPTS}
            assert _match(d["normalized_question"]) == d["canonical_id"]


def test_regression_corpus_negatives(compiled_dir):
    corpus = json.loads((compiled_dir / "regression_corpus.json").read_text())
    for neg in corpus["negatives"]:
        got = _match(normalize_text(neg["question"]))
        assert got not in neg["must_not_resolve_to"], f"{neg['question']} -> {got}"


def test_alias_conflicts_zero(artifacts):
    owner = {}
    for a in artifacts["aliases"]:
        assert a["alias"] not in owner or owner[a["alias"]] == a["canonical_id"]
        owner[a["alias"]] = a["canonical_id"]


def test_every_concept_has_answer_source(artifacts):
    for cid in artifacts["concepts"]:
        assert cid in artifacts["answer_sources"]


def test_deterministic_compilation():
    questions = json.loads((HARVEST / "questions.json").read_text())["questions"]
    a = compile_questions(questions, "run")
    b = compile_questions(questions, "run")
    assert a["mappings"] == b["mappings"]
    assert a["aliases"] == b["aliases"]
    assert {k: {kk: vv for kk, vv in v.items() if kk != "occurrences"} for k, v in a["concepts"].items()} == \
           {k: {kk: vv for kk, vv in v.items() if kk != "occurrences"} for k, v in b["concepts"].items()}


def test_skill_experience_parameterized(artifacts):
    skills = [
        d for d in artifacts["dispositions"]
        if d["canonical_id"] == "skill_experience"
    ]
    assert len(skills) >= 10
    assert all("skill" in d["parameters"] for d in skills)


def test_no_raw_mutation(tmp_path):
    json.loads((HARVEST / "questions.json").read_text())["questions"]
    before = hashlib_text(HARVEST / "questions.jsonl")
    build(HARVEST, tmp_path / "compiled")
    after = hashlib_text(HARVEST / "questions.jsonl")
    assert before == after


def hashlib_text(p: Path) -> str:
    import hashlib

    return hashlib.sha256(p.read_bytes()).hexdigest()
