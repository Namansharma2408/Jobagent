"""Fixture tests for the application exploration runner (no live websites)."""

from __future__ import annotations

import json
import pathlib

from apps.applications.exploration import reveal as reveal_module
from apps.applications.exploration.artifacts import Timeline, ensure_job_dir
from apps.applications.exploration.failures import (
    ExplorationFailure,
    classify_exception,
)
from apps.applications.exploration.redact import (
    redact_headers,
    redact_url,
)
from apps.applications.exploration.schema import (
    diff_fields,
    field_record,
    question_record,
)
from apps.forms.models import FieldKind, FormField


def _field(**over):
    params = dict(
        field_id="f1", question="What is your full name?",
        canonical="full_name", kind=FieldKind.TEXT, required=True,
        value="", checked=False, options=[],
        locator=None, group_id="", placeholder="",
        aria_label="", name="full_name", element_id="",
        context="", visible=True, enabled=True, metadata={},
    )
    params.update(over)
    return FormField(**params)


def test_exploration_has_no_submit_capability():
    src_dir = pathlib.Path("apps/applications/exploration")
    for path in src_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "auto_submit" not in text, path.name
        assert 'page.click("Submit")' not in text, path.name
    runner = (src_dir / "runner.py").read_text(encoding="utf-8")
    assert "submitted=False" in runner
    assert "submitted = False" in runner
    assert ".submit(" not in runner


def test_final_submit_never_matches_reveal_or_step_helpers():
    for text in ("Submit Application", "Submit", "Send Application",
                 "Complete Application", "Submit Now"):
        assert reveal_module.FINAL_SUBMIT_RE.search(text), text

    class _Loc:
        def __init__(self, text):
            self._text = text

        def is_visible(self):
            return True

        def inner_text(self):
            return self._text

    class _Root:
        def __init__(self, texts):
            self._texts = texts

        def count(self):
            return len(self._texts)

        def nth(self, i):
            return _Loc(self._texts[i])

    class _Page:
        def __init__(self, texts):
            self._texts = texts

        def locator(self, _selector):
            return _Root(self._texts)

    # A page offering only a final Submit must yield no reveal/next target.
    page = _Page(["Submit Application"])
    assert reveal_module.find_apply_trigger(page) is None
    assert reveal_module.find_step_control(page, direction="next") is None
    # Genuine Apply / Next controls are still found.
    assert reveal_module.find_apply_trigger(_Page(["Apply Now"])) is not None
    assert reveal_module.find_step_control(_Page(["Next"])) is not None
    assert reveal_module.find_step_control(_Page(["Back"]), direction="back") is not None


def test_redaction_strips_secrets():
    url = "https://jobs.example.com/apply?token=abc123&job=9&code=xyz"
    clean = redact_url(url)
    assert "abc123" not in clean and "xyz" not in clean
    assert "job=9" in clean
    headers = {"Authorization": "Bearer secret123",
               "Cookie": "sid=1", "Content-Type": "application/json"}
    redacted = redact_headers(headers)
    assert redacted["Authorization"] == "[REDACTED]"
    assert redacted["Cookie"] == "[REDACTED]"
    assert redacted["Content-Type"] == "application/json"


def test_field_and_question_records_carry_no_values():
    field = _field(value="Jane Doe")
    record = field_record(field, index=0)
    assert record["label_text"].startswith("What is your full name")
    assert "Jane Doe" not in json.dumps(record)
    assert record["has_value"] is True and record["value_length"] == 8
    question = question_record(
        field, ontology={"matched": False, "canonical_concept": "",
                         "alias_used": "", "answer_source": "",
                         "answer_mode": "VERIFY", "answer_reason": "r",
                         "unresolved": True})
    assert question["unresolved"] is True
    assert question["answer_mode"] == "VERIFY"


def test_conditional_diff_detects_appeared_fields():
    before = [_field(field_id="a")]
    after = [_field(field_id="a"), _field(field_id="b")]
    delta = diff_fields(before, after)
    assert delta["appeared"] == ["b"] and delta["disappeared"] == []


def test_failure_classification_covers_core_categories():
    assert classify_exception(TimeoutError("timed out")) == ExplorationFailure.TIMEOUT
    assert classify_exception(
        ConnectionResetError("connection reset by peer")) == ExplorationFailure.NETWORK_FAILED
    assert classify_exception(RuntimeError("frame detached")
                              ) == ExplorationFailure.FRAME_ACCESS_FAILED
    assert ExplorationFailure("FORM_NOT_FOUND").value == "FORM_NOT_FOUND"


def test_iframe_helpers_are_scan_only_and_conservative():
    import apps.applications.exploration.iframe_scan as frames

    src = pathlib.Path(
        "apps/applications/exploration/iframe_scan.py").read_text()
    assert ".click(" not in src
    assert "set_input_files" not in src
    assert "auto_submit" not in src
    assert "locator.click" not in src

    class _Frame:
        url = "https://job-boards.greenhouse.io/embed/job_app?for=x"
        name = ""

        def evaluate(self, _js):
            return 3

    _sentinel = object()

    class _Page:
        main_frame = _sentinel
        frames = [_sentinel, _Frame()]

    inventory = frames.frame_inventory(_Page())
    assert len(inventory) == 2
    assert inventory[1]["controls"] == 3
    assert inventory[1]["accessible"] is True


def test_reveal_helpers_support_scroll_and_wait_signals():
    assert callable(reveal_module.scroll_probe)
    assert callable(reveal_module.wait_for_form_signal)


def test_challenge_detection_flags_bot_walls():
    from apps.applications.exploration import recon as recon_module

    assert recon_module.detect_challenge(
        "Just a moment...", "checking your browser") != ""
    assert recon_module.detect_challenge(
        "Senior Software Engineer - Careers", "role overview") == ""


def test_timeline_orders_events_and_artifact_layout(tmp_path):
    timeline = Timeline()
    timeline.log("NAVIGATION_STARTED")
    timeline.log("FORM_RENDERED")
    events = [json.loads(line) for line in timeline.to_jsonl().splitlines()]
    assert [e["event"] for e in events] == ["NAVIGATION_STARTED", "FORM_RENDERED"]
    assert events[0]["t"] <= events[1]["t"]
    job_dir = ensure_job_dir(tmp_path, "greenhouse", 42)
    assert (job_dir / "screenshots").is_dir()
    assert (job_dir / "dom").is_dir()
    assert job_dir.name == "job_42"
