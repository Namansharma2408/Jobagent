"""Outreach preparation: drafts, placeholders, workflow and opt-out."""

from __future__ import annotations

import json

import pytest

from apps.leadgen.models import (
    OUTREACH_CONTACTED,
    OUTREACH_DRAFTED,
    OUTREACH_NOT_REVIEWED,
    OUTREACH_NOT_RELEVANT,
    OUTREACH_OPTED_OUT,
    OUTREACH_READY,
    OUTREACH_REPLIED,
)
from apps.leadgen.outreach import (
    ApplicantContext,
    OutreachError,
    build_message_draft,
    can_draft,
    draft_outreach_batch,
    set_outreach_status,
)

from leadgen_factories import make_company, make_contact


@pytest.fixture()
def applicant(tmp_path):
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps(
            {
                "name": "Grace Hopper",
                "headline": "Senior Backend Engineer",
                "skills": ["Python", "PostgreSQL"],
                "projects": ["payments platform"],
            }
        ),
        encoding="utf-8",
    )
    return ApplicantContext.load(profile_path=profile, facts_path=tmp_path / "facts.json")


@pytest.mark.django_db
def test_draft_uses_verified_facts_only(applicant):
    company = make_company()
    contact = make_contact(
        company=company,
        full_name="Ada Lovelace",
        city="London",
    )
    draft = build_message_draft(contact, applicant=applicant)
    assert "Grace Hopper" in draft.body
    assert "Python" in draft.body
    # No hiring claim without hiring evidence.
    assert "is hiring in engineering" not in draft.body


@pytest.mark.django_db
def test_draft_uses_placeholders_when_facts_are_missing(applicant):
    company = make_company()
    contact = make_contact(company=company, full_name="Ada Lovelace")
    contact.current_company_name = ""
    contact.current_job_title = ""
    draft = build_message_draft(contact, applicant=applicant)
    assert "[COMPANY]" in draft.body
    assert "[RECIPIENT ROLE]" in draft.subject
    assert "[COMPANY]" in draft.placeholders


@pytest.mark.django_db
def test_draft_does_not_claim_an_unverified_job_opening(applicant):
    company = make_company()
    contact = make_contact(company=company)
    contact.active_job_postings_url = ""
    contact.technical_hiring_evidence = {
        "method": "role_implied_responsibility",
        "strength": 0.35,
        "claims_active_hiring": False,
    }
    draft = build_message_draft(contact, applicant=applicant)
    assert "your open" not in draft.body


@pytest.mark.django_db
def test_draft_mentions_a_verified_opening(applicant):
    company = make_company()
    contact = make_contact(company=company)
    contact.active_job_postings_url = "https://acme.example/careers"
    contact.relevant_job_families = ["backend engineer"]
    contact.technical_hiring_evidence = {
        "method": "public_job_postings",
        "strength": 0.9,
        "claims_active_hiring": True,
    }
    draft = build_message_draft(contact, applicant=applicant)
    assert "backend engineer" in draft.body


@pytest.mark.django_db
def test_opt_out_contacts_are_never_drafted(applicant):
    company = make_company()
    contact = make_contact(company=company, opt_out=True)
    assert can_draft(contact) is False
    assert draft_outreach_batch([contact], applicant=applicant) == []


@pytest.mark.django_db
def test_do_not_contact_contacts_are_never_drafted(applicant):
    company = make_company()
    contact = make_contact(company=company, do_not_contact=True)
    assert can_draft(contact) is False


@pytest.mark.django_db
def test_workflow_transitions():
    company = make_company()
    contact = make_contact(company=company)
    assert contact.outreach_status == OUTREACH_NOT_REVIEWED
    set_outreach_status(contact, OUTREACH_READY)
    assert contact.outreach_status == OUTREACH_READY
    set_outreach_status(contact, OUTREACH_DRAFTED)
    set_outreach_status(contact, OUTREACH_CONTACTED)
    assert contact.last_contacted_at is not None
    assert contact.next_follow_up_at is not None
    set_outreach_status(contact, OUTREACH_REPLIED)
    assert contact.next_follow_up_at is None


@pytest.mark.django_db
def test_invalid_transition_is_refused():
    company = make_company()
    contact = make_contact(company=company)
    with pytest.raises(OutreachError):
        set_outreach_status(contact, OUTREACH_CONTACTED)


@pytest.mark.django_db
def test_opt_out_is_terminal():
    company = make_company()
    contact = make_contact(company=company)
    set_outreach_status(contact, OUTREACH_OPTED_OUT)
    assert contact.opt_out is True
    assert contact.do_not_contact is True
    with pytest.raises(OutreachError):
        set_outreach_status(contact, OUTREACH_READY)


@pytest.mark.django_db
def test_not_relevant_can_go_back_to_review():
    company = make_company()
    contact = make_contact(company=company)
    set_outreach_status(contact, OUTREACH_NOT_RELEVANT)
    set_outreach_status(contact, OUTREACH_NOT_REVIEWED)
    assert contact.outreach_status == OUTREACH_NOT_REVIEWED


@pytest.mark.django_db
def test_draft_batch_moves_contacts_to_the_drafted_state(applicant):
    company = make_company()
    contact = make_contact(company=company)
    drafts = draft_outreach_batch([contact], applicant=applicant)
    assert len(drafts) == 1
    contact.refresh_from_db()
    assert contact.outreach_status == OUTREACH_DRAFTED


@pytest.mark.django_db
def test_unicode_names_are_kept_in_the_draft(applicant):
    company = make_company()
    contact = make_contact(company=company, full_name="José Ángel-García")
    draft = build_message_draft(contact, applicant=applicant)
    assert "José" in draft.body


def test_applicant_context_without_files_is_empty(tmp_path):
    context = ApplicantContext.load(
        profile_path=tmp_path / "none.json", facts_path=tmp_path / "none2.json"
    )
    assert context.name == ""
    assert context.skills == []


# -- the applicant's own facts ------------------------------------------------


def test_the_current_role_is_used_when_no_headline_exists(tmp_path):
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps({"name": "Ada Lovelace", "current_role": "Software Developer"}),
        encoding="utf-8",
    )
    context = ApplicantContext.load(profile_path=profile, facts_path=tmp_path / "none.json")
    assert context.headline == "Software Developer"


def test_a_project_mapping_keeps_its_fact(tmp_path):
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps({"name": "Ada", "projects": {"problems_solved": 600}}),
        encoding="utf-8",
    )
    context = ApplicantContext.load(profile_path=profile, facts_path=tmp_path / "none.json")
    assert context.projects == ["problems_solved (600)"]


@pytest.mark.django_db
def test_a_draft_never_claims_a_job_opening_without_evidence():
    company = make_company()
    contact = make_contact(
        company=company,
        title="Engineering Manager",
        verification_status="verified",
    )
    contact.technical_hiring_evidence = {
        "method": "role_implied_responsibility",
        "strength": 0.35,
        "claims_active_hiring": False,
    }
    draft = build_message_draft(contact, applicant=ApplicantContext(name="Ada"))
    assert "your open" not in draft.body
    assert draft.evidence["hiring_evidence_method"] == "role_implied_responsibility"


@pytest.mark.django_db
def test_a_draft_with_public_postings_mentions_them():
    company = make_company()
    contact = make_contact(
        company=company,
        title="Engineering Manager",
        verification_status="verified",
    )
    contact.active_job_postings_url = "https://example.com/careers"
    contact.relevant_job_families = ["backend engineer"]
    contact.technical_hiring_evidence = {
        "method": "public_job_postings",
        "strength": 0.9,
        "claims_active_hiring": True,
    }
    draft = build_message_draft(contact, applicant=ApplicantContext(name="Ada"))
    assert "backend engineer" in draft.body
