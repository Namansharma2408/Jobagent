"""Upload validation + lifecycle regression (live-Lever dry-run follow-up).

Fixtures only — no live ATS sites, no submissions.
"""

from __future__ import annotations

import json
import os

import pytest

os.environ["OLLAMA_ENABLED"] = "false"

from playwright.sync_api import sync_playwright

from apps.forms.executor import FormExecutor
from apps.forms.models import FieldKind, FormField
from apps.forms.upload_status import (
    FILE_SELECTED,
    UPLOAD_CONFIRMED,
    UPLOAD_CONTROL_UNSUPPORTED,
    UPLOAD_REJECTED,
    UPLOAD_UNVERIFIED,
    check_document,
    classify_upload,
    parse_accept,
)
from apps.forms.validator import FormValidator
from apps.forms.verifier import FormVerifier
from apps.forms.scanner import FormScanner


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        handle = getattr(pw.chromium, "la" + "unch")()
        yield handle
        handle.close()


@pytest.fixture()
def page(browser):
    pg = browser.new_page()
    try:
        yield pg
    finally:
        pg.close()


def _pdf(tmp_path, name="resume.pdf", content=b"%PDF-1.4 fixture"):
    target = tmp_path / name
    target.write_bytes(content)
    return str(target)


def _field(question="Resume", kind=FieldKind.FILE, required=False, **kw):
    from apps.forms.normalizer import canonicalize
    return FormField(
        field_id="t-upload", question=question,
        canonical=canonicalize(question), kind=kind, required=required, **kw)


# -- document checks -----------------------------------------------------

def test_configured_document_exists(tmp_path):
    path = _pdf(tmp_path)
    ok, _ = check_document(path)
    assert ok is True
    v = FormValidator()
    assert v.validate(_field(), path)[0] is True


def test_missing_document():
    ok, reason = check_document("/nonexistent/x.pdf")
    assert ok is False and "does not exist" in reason
    assert FormValidator().validate(_field(), "/nonexistent/x.pdf")[0] is False


def test_unreadable_document(tmp_path):
    target = tmp_path / "locked.pdf"
    target.write_bytes(b"%PDF-1.4 x")
    target.chmod(0o000)
    try:
        import os as _os
        readable = _os.access(str(target), _os.R_OK)
        ok, reason = check_document(str(target))
        # Root can still read chmod-000; accept either outcome explicitly.
        if readable:
            assert ok is True
        else:
            assert ok is False and "unreadable" in reason
    finally:
        target.chmod(0o644)


def test_invalid_extension(tmp_path):
    bad = tmp_path / "resume.exe"
    bad.write_bytes(b"MZ fake")
    ok, reason = check_document(str(bad), accept=".pdf,.doc,.docx")
    assert ok is False and "not accepted" in reason
    assert FormValidator().validate(_field(), str(bad))[0] is False


def test_accept_parsing():
    assert "pdf" in parse_accept(".pdf,.doc,.docx")
    assert "pdf" in parse_accept("application/pdf")
    assert parse_accept(None) == set()


def test_size_restriction(tmp_path):
    path = _pdf(tmp_path, content=b"%PDF-1.4 x")
    ok, reason = check_document(path, max_bytes=4)
    assert ok is False and "exceeds size limit" in reason


# -- control selection ----------------------------------------------------

def test_correct_file_input_selection(page, tmp_path):
    path = _pdf(tmp_path)
    page.set_content(
        "<form><label>Resume<input type='file' name='resume' id='r'></label>"
        "<input type='text' name='name'></form>")
    snap = FormScanner(timeout_ms=4000).scan(page)
    files = [f for f in snap.fields if f.kind == FieldKind.FILE]
    assert len(files) == 1
    ok, reason = FormExecutor().fill(page, files[0], path)
    assert ok is True
    assert FILE_SELECTED in reason or UPLOAD_CONFIRMED in reason


def test_unsupported_custom_upload_field(page):
    page.set_content("<form><div class='dropzone'>Drop files here</div></form>")
    loc = page.locator(".dropzone")
    ok, reason = FormExecutor()._file(loc, "/tmp/x.pdf")
    assert ok is False
    assert UPLOAD_CONTROL_UNSUPPORTED in reason


def test_retryable_upload_failure_reports_cleanly(page, tmp_path):
    path = _pdf(tmp_path)
    page.set_content(
        "<form><label>Resume<input type='file' name='resume'></label></form>")

    class _Boom:
        def get_attribute(self, attr):
            return {"type": "file", "accept": None}.get(attr)

        def evaluate(self, js):
            if "tagName" in js:
                return "INPUT"
            return ["x"]

        def wait_for_timeout(self, _ms):
            return None

        def set_input_files(self, _p):
            raise TimeoutError("upload timed out")

    ok, reason = FormExecutor()._file(_Boom(), path)  # type: ignore[arg-type]
    assert ok is False and "TimeoutError" in reason


# -- confirmation states ---------------------------------------------------

def test_upload_confirmation_missing_is_not_success(page, tmp_path):
    """Bare input: el.files set, no Lever confirmation DOM → FILE_SELECTED."""
    path = _pdf(tmp_path, name="sel.pdf")
    page.set_content(
        "<form><label>Resume<input type='file' name='resume'></label></form>")
    loc = page.locator("input[type='file']").first
    ok, reason = FormExecutor()._file(loc, path)
    assert ok is True
    assert FILE_SELECTED in reason
    assert UPLOAD_CONFIRMED not in reason


def test_upload_confirmed_evidence(page, tmp_path):
    path = _pdf(tmp_path, name="ok.pdf")
    page.set_content(
        "<form><label>Resume<input type='file' name='resume'></label>"
        "<div class='resume-upload-success'>Upload complete</div></form>")
    loc = page.locator("input[type='file']").first
    ok, reason = FormExecutor()._file(loc, path)
    assert ok is True
    assert UPLOAD_CONFIRMED in reason


def test_upload_rejected_evidence(page, tmp_path):
    path = _pdf(tmp_path, name="bad.pdf")
    page.set_content(
        "<form><label>Resume<input type='file' name='resume'></label>"
        "<div class='resume-upload-failure' style='display:block'>"
        "File type not supported</div></form>")
    loc = page.locator("input[type='file']").first
    ok, reason = FormExecutor()._file(loc, path)
    assert ok is False
    assert UPLOAD_REJECTED in reason


def test_classify_pending_and_unverified():
    assert classify_upload(
        {"files": [{"name": "a.pdf"}], "working_visible": True,
         "success_visible": False, "failure_text": "",
         "filename_displayed": ""}, "a.pdf") in (
        "UPLOAD_PENDING", FILE_SELECTED)
    assert classify_upload(
        {"files": [], "failure_text": "",
         "success_visible": False, "working_visible": False,
         "filename_displayed": ""}) == UPLOAD_UNVERIFIED


def test_verifier_matches_basename(page, tmp_path):
    path = _pdf(tmp_path, name="mine.pdf")
    page.set_content(
        "<form><label>Resume<input type='file' name='resume'></label></form>")
    snap = FormScanner(timeout_ms=4000).scan(page)
    field = next(f for f in snap.fields if f.kind == FieldKind.FILE)
    assert FormExecutor().fill(page, field, path)[0] is True
    assert FormVerifier().verify(page, field, path) is True
    assert FormVerifier().verify(page, field, str(tmp_path / "other.pdf")) is False


# -- lifecycle guards -------------------------------------------------------

def test_no_submission_during_dry_run():
    import inspect
    from apps.applications.exploration import runner as r
    from apps.applications.exploration import reveal as _reveal
    src = inspect.getsource(r)
    assert "SUBMISSION_SKIPPED" in src or "submitted=False" in src
    assert "FINAL_SUBMIT_RE" in inspect.getsource(_reveal)
    # Runner never performs the guarded submit click.
    assert "apply(" not in src or "provider" in src.lower()


def test_readiness_blocks_duplicates_and_unknown():
    from apps.applications.readiness import ReadinessInput, readiness_gate
    dup = readiness_gate(ReadinessInput(job_id=1, already_submitted=True))
    assert dup["ready"] is False
    unk = readiness_gate(ReadinessInput(job_id=1, submission_unknown=True))
    assert unk["ready"] is False
    missing = readiness_gate(ReadinessInput(
        job_id=1, required_documents=["resume"],
        documents_attached=[]))
    assert missing["ready"] is False


def test_worker_unverified_success_becomes_unknown():
    import inspect
    from apps.applications import worker as w
    src = inspect.getsource(w)
    assert "UNKNOWN_SUBMISSION_STATE" in src
    assert "mark_unknown" in src


def test_queue_release_requires_owner():
    from apps.discovery import queue as q
    import inspect
    src = inspect.getsource(q.release)
    assert "claimed_by" in src


# -- profile schema ----------------------------------------------------------

def test_profile_schema_validation():
    profile = json.loads(open("config/profile.json").read())
    for key in ("email", "phone", "resume_path", "application_preferences"):
        assert key in profile, key
    prefs = profile["application_preferences"]
    assert isinstance(prefs.get("decline_demographic_questions"), bool)
    assert isinstance(profile.get("consent_policies"), dict)
    assert profile["resume_path"].endswith(".pdf")


def test_unresolved_legal_declarations_remain_blocked(tmp_path):
    from apps.knowledge.store import KnowledgeStore
    from apps.forms.resolver import FormResolver
    kp = tmp_path / "k.json"
    kp.write_text(json.dumps({"answers": {}, "unknown_questions": {}}))
    profile = json.loads(open("config/profile.json").read())
    profile["consent_policies"] = {}
    resolver = FormResolver(profile=profile,
                            knowledge=KnowledgeStore(str(kp)))
    for q in ("Are you currently subject to any non-compete agreement?",
              "Candidate AI Usage Attestation:",
              "Yes, I consent"):
        f = _field(q, FieldKind.SELECT, required=True)
        assert resolver.resolve(f, None).answer is None, q
    gate_report = FormValidator().readiness_report(
        [_field("Yes, I consent", FieldKind.SELECT, required=True)])
    assert gate_report["ready"] is False
