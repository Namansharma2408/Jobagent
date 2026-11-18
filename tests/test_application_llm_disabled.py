from types import SimpleNamespace

import pytest

from apps.application_intelligence.context.jd_extractor import JDExporter
from apps.candidate_intelligence.answering.orchestrator import AnswerOrchestrator
from apps.candidate_intelligence.answering.schemas import AnswerStrategy


@pytest.mark.parametrize(
    "category",
    [
        "TECHNICAL_EXPERIENCE",
        "PROJECT_EXPERIENCE",
        "PROFESSIONAL_EXPERIENCE",
        "BEHAVIORAL",
        "MOTIVATION",
    ],
)
def test_narrative_answers_do_not_use_llm_by_default(category):
    orchestrator = AnswerOrchestrator.__new__(AnswerOrchestrator)
    orchestrator.enable_llm = False
    orchestrator.approved_answers = {}
    evidence = SimpleNamespace(
        get_high_relevance=lambda: True,
        retrieved_evidence=[object()],
    )

    strategy = orchestrator._select_strategy(
        question_category=category,
        question_subcategory="",
        answer_type=SimpleNamespace(name="TEXT"),
        required=True,
        evidence_packet=evidence,
        options=[],
    )

    assert strategy is AnswerStrategy.TEMPLATE_GENERATION


def test_narrative_answer_without_evidence_requires_human_review():
    orchestrator = AnswerOrchestrator.__new__(AnswerOrchestrator)
    orchestrator.enable_llm = False
    orchestrator.approved_answers = {}
    evidence = SimpleNamespace(
        get_high_relevance=lambda: False,
        retrieved_evidence=[],
    )

    strategy = orchestrator._select_strategy(
        question_category="MOTIVATION",
        question_subcategory="",
        answer_type=SimpleNamespace(name="TEXT"),
        required=True,
        evidence_packet=evidence,
        options=[],
    )

    assert strategy is AnswerStrategy.HUMAN_REVIEW


def test_job_description_extraction_is_deterministic_by_default():
    assert JDExporter().enable_llm is False
