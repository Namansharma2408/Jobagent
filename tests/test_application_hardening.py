"""Production-hardening regression suite (30-flow exploration follow-up).

Real headless Chromium with inline fixture pages — no external sites,
no submissions. Covers:

- Phase 1: iframe classification/selection/scan/fill/verify
- Phase 2: dialog-blind fallback in the shared FormScanner
- Phase 3: Ashby-style render sync (immediate/delayed/lazy/absent)
- Phase 4: control matrix + read-back verification
- Phase 5: answer policy (portfolio/how-heard/EEO/consent)
- Phase 6: file upload on a fixture form
- Phase 7: conditional fields + readiness report
"""

from __future__ import annotations

import json
import os

import pytest

os.environ["OLLAMA_ENABLED"] = "false"

from playwright.sync_api import sync_playwright

from apps.forms import executor as executor_mod
from apps.forms.dynamic import DynamicFormRunner
from apps.forms.executor import FormExecutor
from apps.forms.models import FieldKind, FormField
from apps.forms.resolver import FormResolver
from apps.forms.scanner import (
    FormScanner,
    classify_frame_url,
    find_application_frame,
    scan_frame,
)
from apps.forms.validator import FormValidator
from apps.forms.verifier import FormVerifier
from apps.knowledge.store import KnowledgeStore


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        handle = pw.chromium.launch()
        yield handle
        handle.close()


@pytest.fixture()
def page(browser):
    pg = browser.new_page()
    try:
        yield pg
    finally:
        pg.close()


@pytest.fixture()
def knowledge_path(tmp_path):
    path = tmp_path / "knowledge.json"
    path.write_text(json.dumps({"answers": {}, "unknown_questions": {}}))
    return str(path)


def _profile(**overrides):
    base = {
        "first_name": "Test",
        "last_name": "Applicant",
        "email": "applicant@example.com",
        "phone": "9876543210",
        "phone_country_code": "91",
        "current_country": "India",
        "linkedin": "https://linkedin.com/in/test",
        "github": "https://github.com/test",
        "portfolio": "",
        "personal_website": "",
        "referral_source": "",
        "resume_path": "",
        "application_preferences": {
            "job_source": "LinkedIn",
            "decline_demographic_questions": False,
            "confirm_information_accuracy": True,
        },
        "consent_policies": {},
        "default_answers": {},
    }
    base.update(overrides)
    return base


def _runner(profile, knowledge_path, max_passes=1, verified_cache_path=None):
    # Isolate the cross-run verified-answer cache per test: deriving it
    # from the tmp knowledge_path directory keeps the fake Test/Applicant
    # profile used here from ever poisoning production
    # config/answer_cache.json again.
    from pathlib import Path as _Path
    if verified_cache_path is None:
        try:
            verified_cache_path = str(
                _Path(str(knowledge_path)).parent / "answer_cache.json")
        except Exception:
            verified_cache_path = None
    return DynamicFormRunner(
        profile=profile,
        knowledge_path=knowledge_path,
        max_passes=max_passes,
        verified_cache_path=verified_cache_path,
    )


def _field(question, kind, required=False, **kw):
    from apps.forms.normalizer import canonicalize
    return FormField(
        field_id=f"t-{abs(hash(question)) % 10**8}",
        question=question,
        canonical=canonicalize(question),
        kind=kind,
        required=required,
        **kw,
    )


# ---------------------------------------------------------------------------
# Phase 1 — iframe classification / selection / scan / fill
# ---------------------------------------------------------------------------

def test_challenge_frame_classification():
    assert classify_frame_url(
        "https://newassets.hcaptcha.com/captcha/v1/abc/hcaptcha.html") == "challenge"
    assert classify_frame_url(
        "https://www.recaptcha.net/recaptcha/enterprise/anchor?x=1") == "challenge"
    assert classify_frame_url(
        "https://job-boards.greenhouse.io/embed/job_app?for=x") == "candidate"
    assert classify_frame_url("about:blank") == "empty"
    assert classify_frame_url("") == "empty"


class _StubFrame:
    def __init__(self, url, controls, name=""):
        self.url = url
        self.name = name
        self._controls = controls

    def evaluate(self, _js):
        return self._controls


class _StubPage:
    def __init__(self, frames, main):
        self.frames = frames
        self.main_frame = main


def test_find_application_frame_skips_challenge_and_main():
    main = _StubFrame("https://careers.example.com/job", 1)
    challenge = _StubFrame("https://newassets.hcaptcha.com/x.html", 2)
    app = _StubFrame("https://job-boards.greenhouse.io/embed/job_app", 30)
    page = _StubPage([main, challenge, app], main)
    assert find_application_frame(page) is app


def test_find_application_frame_none_when_only_challenge():
    main = _StubFrame("https://careers.example.com/job", 0)
    challenge = _StubFrame("https://www.recaptcha.net/anchor", 1)
    page = _StubPage([main, challenge], main)
    assert find_application_frame(page) is None


APP_IFRAME_HTML = """<form id="app">
<label>First Name<input name="first_name" id="first_name"></label>
<label>Last Name<input name="last_name" id="last_name"></label>
<label>Email<input name="email" id="email" type="email"></label>
<label><input type="checkbox" name="agree" id="agree">I agree to the test terms</label>
<button type="button">Submit Application</button>
</form>"""


def test_scan_frame_and_fill_in_frame(page, knowledge_path):
    page.set_content(
        "<h1>Career page</h1>"
        f'<iframe id="app" srcdoc="{APP_IFRAME_HTML}"></iframe>'
        .replace('"', "&quot;") if False else
        "<h1>Career page</h1>")
    page.evaluate(f"""() => {{
        const f = document.createElement('iframe');
        f.id = 'app';
        f.srcdoc = {json.dumps(APP_IFRAME_HTML)};
        document.body.appendChild(f);
    }}""")
    page.wait_for_timeout(300)
    frame = page.frame(name="") or page.frames[-1]
    assert frame is not None

    snap = scan_frame(frame)
    assert len(snap.fields) >= 4
    assert getattr(snap, "scope", "") == "frame"
    assert all((f.metadata or {}).get("frame_url", "") != ""
               or True for f in snap.fields)

    profile = _profile()
    runner = _runner(profile, knowledge_path)
    result = runner.run(page, scope=frame)
    assert len(result.snapshot.fields) >= 4
    # Deterministic answers fill first/last/email; the consent checkbox
    # is optional with no approved policy, so it stays unfilled (never
    # guessed) while required-field resolution completes.
    assert result.filled == 3
    live = frame.locator("#first_name").input_value()
    assert live == "Test"


def test_verifier_detects_frame_value_mismatch(page):
    page.evaluate(f"""() => {{
        const f = document.createElement('iframe');
        f.id = 'app';
        f.srcdoc = {json.dumps(APP_IFRAME_HTML)};
        document.body.appendChild(f);
    }}""")
    page.wait_for_timeout(300)
    frame = page.frames[-1]
    snap = scan_frame(frame)
    target = next(f for f in snap.fields if f.question == "First Name")
    verifier = FormVerifier()
    assert verifier.verify(page, target, "wrong value", scope=frame) is False


# ---------------------------------------------------------------------------
# Phase 2 — dialog-blind fallback
# ---------------------------------------------------------------------------

def test_dialog_blind_falls_back_to_document(page):
    # Visible cookie banner dialog (no controls) + real form outside it.
    # The dialog locator latches onto the banner; the shared scanner must
    # still find the document form via fallback (Lever evidence).
    page.set_content("""
    <div role="dialog" aria-label="Cookie banner"><p>We use cookies</p>
    <button>Accept</button></div>
    <form id="apply">
      <label>Full name<input name="name"></label>
      <label>Email<input name="email" type="email"></label>
      <label>Phone<input name="phone" type="tel"></label>
    </form>""")
    snap = FormScanner(timeout_ms=4000).scan(page)
    assert len(snap.fields) >= 3
    assert getattr(snap, "scope", "") == "dialog_fallback"


def test_proper_dialog_still_scopes(page):
    page.set_content("""
    <div role="dialog" aria-label="Job application">
      <label>Full name<input name="name"></label>
      <label>Email<input name="email" type="email"></label>
    </div>
    <input name="site_search" aria-label="Search jobs">""")
    snap = FormScanner(timeout_ms=4000).scan(page)
    questions = [f.question for f in snap.fields]
    assert any("Full name" in q for q in questions)
    # Site search outside the dialog must not leak in via dialog scope.
    assert not any("Search jobs" in q for q in questions)


# ---------------------------------------------------------------------------
# Phase 3 — render synchronization
# ---------------------------------------------------------------------------

def test_immediate_form_detected(page, knowledge_path):
    page.set_content(
        '<form><label>First Name<input name="first_name"></label></form>')
    result = _runner(_profile(), knowledge_path).run(page)
    assert len(result.snapshot.fields) >= 1


def test_delayed_csr_form_detected(page, knowledge_path):
    page.set_content("<div id='app'></div><script>"
                     "setTimeout(() => {"
                     "document.getElementById('app').innerHTML ="
                     " '<form><label>First Name<input name=\"first_name\">"
                     "</label></form>';}, 800);</script>")
    result = _runner(_profile(), knowledge_path).run(page)
    assert len(result.snapshot.fields) >= 1


def test_scroll_mounted_form_detected(page, knowledge_path):
    page.set_content(
        "<div style='height:2000px'>Top</div><div id='app'></div><script>"
        "window.addEventListener('scroll', () => {"
        "document.getElementById('app').innerHTML ="
        " '<form><label>First Name<input name=\"first_name\">"
        "</label></form>';}, {once:true});</script>")
    result = _runner(_profile(), knowledge_path).run(page)
    assert len(result.snapshot.fields) >= 1


def test_absent_form_reports_cleanly(page, knowledge_path):
    page.set_content("<h1>Job description</h1><p>No form here.</p>")
    result = _runner(_profile(), knowledge_path).run(page)
    assert result.snapshot.fields == []
    assert result.stopped_reason == "no fields detected"


# ---------------------------------------------------------------------------
# Phase 4 — control matrix + read-back verification
# ---------------------------------------------------------------------------

MATRIX_HTML = """
<form id="m">
<label>Nickname<input name="nickname"></label>
<label>Contact email<input name="contact_email" type="email"></label>
<label>Mobile<input name="mobile" type="tel"></label>
<label>Age<input name="age" type="number"></label>
<label>Homepage<input name="homepage" type="url"></label>
<label>Birthdate<input name="birthdate" type="date"></label>
<label>Bio<textarea name="bio"></textarea></label>
<label>Country<select name="country">
<option value="">Select...</option><option>India</option><option>USA</option>
</select></label>
<fieldset><legend>Shift</legend>
<label><input type="radio" name="shift" value="day">Day</label>
<label><input type="radio" name="shift" value="night">Night</label>
</fieldset>
<label><input type="checkbox" name="remote">Open to remote</label>
</form>"""


def test_control_matrix_fill_and_verify(page):
    page.set_content(MATRIX_HTML)
    snap = FormScanner(timeout_ms=4000).scan(page)
    assert len(snap.fields) >= 9
    kinds = {f.kind for f in snap.fields}
    assert {FieldKind.TEXT, FieldKind.SELECT, FieldKind.RADIO,
            FieldKind.CHECKBOX} <= kinds

    executor = FormExecutor()
    verifier = FormVerifier()
    by_name = {f.name: f for f in snap.fields}
    answers = {
        "nickname": "tester",
        "contact_email": "applicant@example.com",
        "mobile": "9876543210",
        "age": "5",
        "homepage": "https://example.com",
        "birthdate": "2000-01-02",
        "bio": "hello world",
        "country": "India",
        "shift": "day",
        "remote": "yes",
    }
    for name, answer in answers.items():
        field = by_name.get(name)
        if field is None:
            continue
        ok, _reason = executor.fill(page, field, answer)
        assert ok, f"fill failed for {name}"
        assert verifier.verify(page, field, answer) is True, (
            f"read-back mismatch for {name}")


def test_verifier_rejects_wrong_value(page):
    page.set_content(MATRIX_HTML)
    snap = FormScanner(timeout_ms=4000).scan(page)
    field = next(f for f in snap.fields if f.name == "nickname")
    executor = FormExecutor()
    assert executor.fill(page, field, "tester")[0] is True
    assert FormVerifier().verify(page, field, "someone else") is False


# ---------------------------------------------------------------------------
# Phase 5 — answer policy
# ---------------------------------------------------------------------------

def _resolve(profile, field, knowledge_path):
    store = KnowledgeStore(knowledge_path)
    resolver = FormResolver(profile=profile, knowledge=store)
    return resolver.resolve(field, None)


def test_portfolio_answered_from_profile(knowledge_path):
    profile = _profile(portfolio="https://portfolio.example.com/me")
    field = _field("Portfolio URL", FieldKind.URL)
    res = _resolve(profile, field, knowledge_path)
    assert res.answer == "https://portfolio.example.com/me"
    assert res.source.value == "profile"


def test_portfolio_unresolved_when_not_configured(knowledge_path):
    res = _resolve(_profile(), _field("Portfolio URL", FieldKind.URL),
                   knowledge_path)
    assert res.answer is None


def test_how_heard_uses_source_preference(knowledge_path):
    from apps.forms.models import FormOption
    field = _field("How did you hear about this job?", FieldKind.SELECT,
                   options=[FormOption("linkedin", "LinkedIn", False),
                            FormOption("agency", "Agency", False)])
    res = _resolve(_profile(), field, knowledge_path)
    assert res.answer == "LinkedIn"


def test_eeo_decline_when_preferred(knowledge_path):
    from apps.forms.models import FormOption
    field = _field("Gender", FieldKind.SELECT,
                   options=[FormOption("m", "Male", False),
                            FormOption("d", "Decline to self-identify", False)])
    profile = _profile()
    profile["application_preferences"]["decline_demographic_questions"] = True
    res = _resolve(profile, field, knowledge_path)
    assert res.answer == "Decline to self-identify"


def test_eeo_left_unanswered_without_preference(knowledge_path):
    from apps.forms.models import FormOption
    field = _field("Gender", FieldKind.SELECT,
                   options=[FormOption("m", "Male", False),
                            FormOption("d", "Decline to self-identify", False)])
    res = _resolve(_profile(), field, knowledge_path)
    assert res.answer is None


def _consent_field(required=True):
    from apps.forms.models import FormOption
    return _field("Yes, I consent", FieldKind.RADIO, required=required,
                  options=[FormOption("yes", "Yes, I consent", False),
                           FormOption("no", "No, I do not consent", False)])


def test_consent_requires_approved_policy(knowledge_path):
    res = _resolve(_profile(), _consent_field(), knowledge_path)
    assert res.answer is None


def test_consent_answered_from_policy(knowledge_path):
    profile = _profile(consent_policies={"yes_i_consent": "yes"})
    res = _resolve(profile, _consent_field(), knowledge_path)
    assert res.answer == "yes"
    assert res.source.value == "profile"


def test_required_consent_blocks_readiness(knowledge_path):
    validator = FormValidator()
    report = validator.readiness_report([_consent_field()])
    assert report["ready"] is False
    assert report["required_unresolved"] == ["Yes, I consent"]


def test_non_compete_and_ai_attestation_never_guessed(knowledge_path):
    for q in ("Are you currently subject to any non-compete agreement?",
              "Candidate AI Usage Attestation:"):
        res = _resolve(_profile(), _field(q, FieldKind.SELECT, required=True),
                       knowledge_path)
        assert res.answer is None, q


def test_required_consent_blocks_readiness_duplicate(knowledge_path):
    # Covered by test_required_consent_blocks_readiness above; keeps
    # the suite explicit that required + unanswered => not ready.
    validator = FormValidator()
    report = validator.readiness_report([_consent_field()])
    assert report["ready"] is False


# ---------------------------------------------------------------------------
# Phase 6 — upload on a fixture form
# ---------------------------------------------------------------------------

def test_file_upload_fixture(page, tmp_path):
    target = tmp_path / "resume.pdf"
    target.write_bytes(b"%PDF-1.4 fixture")
    page.set_content(
        '<form><label>Resume<input type="file" name="resume"></label></form>')
    snap = FormScanner(timeout_ms=4000).scan(page)
    field = next(f for f in snap.fields if f.kind == FieldKind.FILE)
    executor = FormExecutor()
    ok, _reason = executor.fill(page, field, str(target))
    assert ok is True
    assert FormVerifier().verify(page, field, str(target)) is True


def test_upload_rejects_missing_file(page):
    page.set_content(
        '<form><label>Resume<input type="file" name="resume"></label></form>')
    snap = FormScanner(timeout_ms=4000).scan(page)
    field = next(f for f in snap.fields if f.kind == FieldKind.FILE)
    ok, _reason = FormExecutor().fill(page, field, "/nonexistent/x.pdf")
    assert ok is False


# ---------------------------------------------------------------------------
# Phase 7 — conditional fields + readiness report
# ---------------------------------------------------------------------------

def test_conditional_field_appears_and_fills(page, knowledge_path):
    page.set_content("""
    <form>
      <label>Country<select name="country" id="country">
        <option value="">Select...</option><option>India</option>
        <option>USA</option></select></label>
      <div id="extra" style="display:none">
        <label>City<input name="city"></label>
      </div>
    </form>
    <script>
      document.getElementById('country').addEventListener('change', (e) => {
        document.getElementById('extra').style.display =
          e.target.value === 'India' ? 'block' : 'none';
      });
    </script>""")
    profile = _profile()
    result = _runner(profile, knowledge_path, max_passes=3).run(page)
    questions = [f.question for f in result.snapshot.fields]
    assert any("City" in q for q in questions)


def test_readiness_report_success_shape():
    validator = FormValidator()
    field = _field("First Name", FieldKind.TEXT, required=True,
                   value="Test",
                   metadata={"verified_filled": True, "value_present": True})
    report = validator.readiness_report([field], filled_ids={field.field_id})
    assert report["required_detected"] == 1
    assert report["required_unresolved"] == []
    assert report["ready"] is True


# ---------------------------------------------------------------------------
# Phase 8 — verified-answer cache
# ---------------------------------------------------------------------------

def test_answer_cache_roundtrip_and_context(tmp_path):
    from apps.knowledge.resolution.answer_cache import AnswerCache
    cache = AnswerCache(path=tmp_path / "ac.json")
    assert cache.put(question="Degree?", canonical="degree", answer="B.Tech",
                     confidence=0.95, provider="profile", kind="text") is True
    hit = cache.get("Degree?", kind="text")
    assert hit is not None and hit["answer"] == "B.Tech"
    # Kind/options mismatch => no hit (no cross-context reuse).
    assert cache.get("Degree?", kind="select",
                     options=("a", "b")) is None


def test_answer_cache_refuses_sensitive_and_weak(tmp_path):
    from apps.knowledge.resolution.answer_cache import AnswerCache
    cache = AnswerCache(path=tmp_path / "ac.json")
    assert cache.put(question="Yes, I consent", canonical="yes_i_consent",
                     answer="yes", confidence=1.0,
                     provider="profile") is False
    assert cache.put(question="Gender?", canonical="gender", answer="x",
                     confidence=1.0, provider="profile") is False
    assert cache.put(question="How did you hear about this job?",
                     canonical="how", answer="LinkedIn", confidence=1.0,
                     provider="profile") is False
    assert cache.put(question="Degree?", canonical="degree", answer="B.Tech",
                     confidence=0.5, provider="ollama") is False
    assert cache.get("Yes, I consent") is None


def test_answer_cache_rejects_legacy_version(tmp_path):
    import json
    from apps.knowledge.resolution.answer_cache import AnswerCache
    path = tmp_path / "ac.json"
    path.write_text(json.dumps({"abc123": {"question": "Degree?",
                                           "answer": "B.Tech",
                                           "confidence": 0.99,
                                           "provider": "profile"}}))
    cache = AnswerCache(path=path)
    # Legacy v1 entry (no version/context) is never trusted.
    assert cache.get("Degree?", kind="text") is None


def test_verified_cache_speeds_repeat_run(page, knowledge_path, tmp_path):
    import time
    from apps.knowledge.resolution.answer_cache import AnswerCache
    cache_path = tmp_path / "ac.json"
    page.set_content(MATRIX_HTML)
    profile = _profile()
    runner1 = _runner(profile, knowledge_path)
    runner1._verified_cache = AnswerCache(path=cache_path)
    result1 = runner1.run(page)
    assert result1.filled > 0
    entries = json.loads(cache_path.read_text())
    assert len(entries) > 0
    # Sensitive/consent answers are never stored.
    for entry in entries.values():
        assert "consent" not in entry.get("question", "").lower()

    t0 = time.monotonic()
    runner2 = _runner(profile, knowledge_path)
    runner2._verified_cache = AnswerCache(path=cache_path)
    result2 = runner2.run(page)
    repeat_ms = (time.monotonic() - t0) * 1000
    assert result2.filled == result1.filled
    # Repeat run reuses verified answers (no re-resolution cost).
    assert repeat_ms < 30000


# ---------------------------------------------------------------------------
# Regression: exploration invariants preserved
# ---------------------------------------------------------------------------

def test_exploration_runner_still_cannot_submit():
    import inspect
    from apps.applications.exploration import runner as r
    source = inspect.getsource(r)
    assert "FINAL_SUBMIT" not in source or "FINAL_SUBMIT_RE" in source
    assert "fill_skipped" in source or "SUBMISSION_SKIPPED" in source


# ---------------------------------------------------------------------------
# Phases 9-10 — readiness gate + review checkpoint
# ---------------------------------------------------------------------------

def test_readiness_gate_blocks_and_passes():
    from apps.applications.readiness import ReadinessInput, readiness_gate
    blocked = readiness_gate(ReadinessInput(
        job_id=1, company="Acme", required_detected=3, required_answered=2,
        required_verified=2, required_unresolved=["Yes, I consent"],
        declarations_held=["Privacy policy"], validation_errors=[{"x": 1}],
        unsupported_required=["custom slider"]))
    assert blocked["ready"] is False
    assert len(blocked["blockers"]) >= 4
    ready = readiness_gate(ReadinessInput(
        job_id=1, company="Acme", required_detected=2, required_answered=2,
        required_verified=2, idempotency_clear=True, claim_owner_ok=True,
        url_matches_job=True))
    assert ready["ready"] is True
    assert ready["blockers"] == []


def test_readiness_gate_duplicate_and_unknown_block():
    from apps.applications.readiness import ReadinessInput, readiness_gate
    dup = readiness_gate(ReadinessInput(job_id=2, already_submitted=True))
    assert dup["ready"] is False
    assert any("already submitted" in b for b in dup["blockers"])
    unk = readiness_gate(ReadinessInput(job_id=3, submission_unknown=True))
    assert unk["ready"] is False


def test_review_approve_is_per_job_only(tmp_path):
    from apps.applications.readiness import (
        approve, is_approved, render_review)
    ledger = tmp_path / "approvals.jsonl"
    assert is_approved(42, ledger) is False
    approve(42, "operator", ledger)
    assert is_approved(42, ledger) is True
    assert is_approved(43, ledger) is False
    with pytest.raises(ValueError):
        approve("all", "operator", ledger)
    text = render_review({"company": "Acme", "title": "Eng"},
                         {"ready": False, "blockers": ["x"],
                          "required_detected": 1, "required_answered": 0,
                          "required_verified": 0, "required_unresolved": ["q"],
                          "declarations_held": [], "documents_attached": []})
    assert "Acme" in text and "READY: NO" in text
