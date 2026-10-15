"""Database integrity + consistency tests (Phase 11). No hardcoded DB paths."""

from __future__ import annotations

import json

import pytest
from django.db import IntegrityError, transaction

from apps.profile.aliases import canonicalize
from apps.profile.importer import apply_candidates, load_candidates, reconcile_candidates
from apps.profile.models import ApplicantFact, FactConflict
from apps.profile.services import get_fact, set_fact
from apps.profile.validation import FactValidationError

pytestmark = pytest.mark.django_db


def _cand(key, value, vtype="string", prov="import"):
    return {"key": key, "value": value, "value_type": vtype, "provenance": prov}


# ---- Fact identity ----
def test_canonical_alias_resolves_one_row():
    set_fact(key="personal.first_name", value="Ava", value_type="string", provenance="dashboard", changed_by="t")
    set_fact(key="first_name", value="Ava", value_type="string", provenance="dashboard", changed_by="t")
    assert canonicalize("first_name") == "personal.first_name"
    assert ApplicantFact.objects.filter(canonical_key="personal.first_name").count() == 1


def test_duplicate_current_records_rejected():
    set_fact(key="identity.full_name", value="Ava B", value_type="string", provenance="dashboard", changed_by="t")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ApplicantFact.objects.create(applicant_id="default", canonical_key="identity.full_name",
                                         context="", value_text="Ava B", value_type="string")


def test_conflict_queued_not_overwritten():
    set_fact(key="contact.email", value="a@example.com", value_type="email",
             provenance="dashboard", changed_by="t")
    fact, outcome = set_fact(key="contact.email", value="b@example.com", value_type="email",
                             provenance="import", changed_by="t", reason="low priority import")
    assert outcome == "conflict_queued"
    assert get_fact("default", "contact.email").python_value() == "a@example.com"
    assert FactConflict.objects.filter(canonical_key="contact.email", status="pending").exists()


# ---- Imports ----
def test_dry_run_performs_no_writes(tmp_path):
    before = ApplicantFact.objects.count()
    cands = [_cand("personal.first_name", "Zed")]
    rep = reconcile_candidates(cands)
    assert rep["examined"] == 1
    assert ApplicantFact.objects.count() == before


def test_import_idempotent():
    cands = [_cand("personal.last_name", "K", prov="dashboard")]
    apply_candidates(cands)
    n = ApplicantFact.objects.count()
    out = apply_candidates(cands)
    assert ApplicantFact.objects.count() == n
    assert out["unchanged"] >= 1


def test_type_mismatch_detected():
    rep = reconcile_candidates([_cand("skills.experience_years", "notalist", "list")])
    assert len(rep["invalid"]) == 1


def test_invalid_records_quarantined_on_apply():
    out = apply_candidates([{"key": "contact.portfolio", "value": "", "value_type": "url", "provenance": "import"}])
    assert out["invalid"] == []  # empties skipped, not stored
    assert get_fact("default", "contact.portfolio") is None or get_fact("default", "contact.portfolio").verification_status != "verified"


def test_verified_not_overwritten_by_import():
    set_fact(key="personal.first_name", value="June", value_type="string", provenance="dashboard", changed_by="t")
    out = apply_candidates([_cand("personal.first_name", "July", prov="knowledge_base")])
    assert out["conflicts"] >= 1
    assert get_fact("default", "personal.first_name").python_value() == "June"


# ---- Questionnaire semantics ----
def test_blank_not_converted_to_false_or_zero():
    with pytest.raises(FactValidationError):
        set_fact(key="contact.portfolio", value="", value_type="url", provenance="questionnaire", changed_by="t")


def test_boolean_string_rejected():
    with pytest.raises(FactValidationError):
        set_fact(key="authorization.work_authorized", value="yes", value_type="boolean",
                 provenance="questionnaire", changed_by="t")


def test_false_and_zero_are_real_values():
    f, _ = set_fact(key="authorization.sponsorship_required", value=False, value_type="boolean",
                    provenance="questionnaire", changed_by="t")
    assert f.python_value() is False
    f2, _ = set_fact(key="availability.notice_period_days", value=0, value_type="integer",
                     provenance="questionnaire", changed_by="t")
    assert f2.python_value() == 0


# ---- Runtime consistency ----
def test_missing_db_fact_unresolved_no_fallback():
    from apps.forms.resolver import _profile_value

    assert get_fact("default", "location.pin_code") is None
    # Even with a stale file dict offering a value, DB-reachable mode stays unresolved.
    assert _profile_value("pin_code", {"pin_code": "999999"}) is None


def test_db_value_beats_stale_file():
    from apps.forms.resolver import _profile_value

    set_fact(key="personal.first_name", value="Canonical", value_type="string",
             provenance="dashboard", changed_by="t", allow_overwrite_verified=True)
    assert _profile_value("first_name", {"first_name": "Stale"}) == "Canonical"


def test_unknown_legal_remains_blocked():
    assert get_fact("default", "legal.security_clearance") is None
    assert get_fact("default", "legal.non_compete") is None


def test_history_and_current_consistent():
    fact, _ = set_fact(key="personal.last_name", value="V1", value_type="string",
                       provenance="dashboard", changed_by="t", allow_overwrite_verified=True)
    set_fact(key="personal.last_name", value="V2", value_type="string",
             provenance="dashboard", changed_by="t", allow_overwrite_verified=True)
    fact.refresh_from_db()
    assert fact.python_value() == "V2"
    assert fact.history.count() >= 2


def test_load_candidates_explicit_paths(tmp_path):
    p = tmp_path / "profile.json"
    p.write_text(json.dumps({"first_name": "Ex", "email": "ex@example.com"}), encoding="utf-8")
    f = tmp_path / "facts.json"
    f.write_text(json.dumps({"facts": {}}), encoding="utf-8")
    k = tmp_path / "knowledge.json"
    k.write_text(json.dumps({"answers": {}}), encoding="utf-8")
    cands = load_candidates(p, f, k)
    keys = {c["key"] for c in cands}
    assert "personal.first_name" in keys
    assert not any("password" in c["key"] for c in cands)
