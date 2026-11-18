"""Focused regression tests for resume integrity hardening."""

import pytest

from apps.application_intelligence.resume.intelligence import FactualValidator
from apps.application_intelligence.resume.renderers import ResumeTemplate, TemplateError, PDFValidator
from apps.candidate_intelligence.evidence.schemas import (
    EvidenceRecord, EvidenceRepository, EntityType, EvidenceClaim,
)


class DummyProfile:
    employment = []
    projects = []
    skills = []


def make_repo():
    repo = EvidenceRepository(candidate_id="test")
    repo.add_evidence(EvidenceRecord(
        evidence_id="ev_project_1",
        entity_type=EntityType.PROJECT,
        entity_name="Example Automation Project",
        technologies=["Python", "Django"],
        claims=[EvidenceClaim(claim_text="Implemented a Python and Django automation service")],
        outcomes=["Automated application form processing"],
    ))
    return repo


def test_missing_evidence_ids_never_verify():
    validator = FactualValidator(DummyProfile(), make_repo())
    status, issues = validator.validate_claim("Implemented a Python automation service", [])
    assert status == "UNSUPPORTED"
    assert issues


def test_unknown_evidence_id_never_verifies():
    validator = FactualValidator(DummyProfile(), make_repo())
    status, issues = validator.validate_claim("Implemented a Python automation service", ["missing-id"])
    assert status == "UNSUPPORTED"
    assert any("does not resolve" in issue for issue in issues)


def test_linked_evidence_can_support_claim():
    validator = FactualValidator(DummyProfile(), make_repo())
    status, _ = validator.validate_claim(
        "Implemented a Python and Django automation service for application form processing",
        ["ev_project_1"],
    )
    assert status in {"VERIFIED", "SUPPORTED_BUT_NEEDS_REVIEW"}


def test_unsupported_metric_is_rejected():
    validator = FactualValidator(DummyProfile(), make_repo())
    status, issues = validator.validate_claim(
        "Implemented a Python and Django automation service that improved throughput by 95%",
        ["ev_project_1"],
    )
    assert status == "UNSUPPORTED"
    assert any("Numeric claim" in issue for issue in issues)


def test_template_defaults_to_repository_data_resume_tex(monkeypatch):
    template = ResumeTemplate()
    assert template.template_path.name == "resume.tex"
    assert template.template_path.parent.name == "data"


def test_missing_template_raises_instead_of_falling_back(tmp_path):
    template = ResumeTemplate(template_dir=str(tmp_path))
    with pytest.raises(TemplateError):
        template.load()


def test_exact_page_count_is_configured():
    validator = PDFValidator(exact_pages=2)
    assert validator.exact_pages == 2
