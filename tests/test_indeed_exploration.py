"""Unit tests for the Indeed application exploration and its safety guard.

Scope of this file (offline, no browser, no network):

* the **no-submission guard** — the click guard, the transport guard and
  the in-page script guard,
* the **field classification** — every observed field lands in exactly
  one category,
* the **read-back comparison** — what counts as "filled and verified",
* the **report writers** — the artefacts the exploration contract asks
  for are produced and are internally consistent.

The real-browser proof that the in-page guard actually neutralises a
form submission lives in ``tests/test_application_exploration.py``
(the e2e profile), because it needs a browser.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from apps.applications.exploration import indeed as indeed_exploration  # noqa: E402
from apps.applications.exploration import safety as safety_module  # noqa: E402
from apps.applications.exploration.indeed import (  # noqa: E402
    AUTO_ANSWER_CONFIDENT,
    AUTO_ANSWER_LOW_CONFIDENCE,
    ANSWER_SOURCE_MISSING,
    BLOCKED_BY_MISSING_ANSWER,
    CONDITIONAL_FIELD_UNRESOLVED,
    DRY_RUN_VALIDATION_FAILED,
    FILE_UPLOAD_REQUIRED,
    FORM_NOT_FOUND,
    FORM_PARTIALLY_EXPLORED,
    MANUAL_REVIEW_REQUIRED,
    OPTIONAL_UNANSWERED,
    QUESTION_UNMAPPED,
    READY_FOR_MANUAL_REVIEW,
    SUBMISSION_NOT_ATTEMPTED,
    UNSUPPORTED_FIELD_TYPE,
    IndeedCandidate,
    IndeedJobResult,
    classify_field,
    remediation_for,
)
from apps.applications.exploration.indeed_report import (  # noqa: E402
    READINESS_COLUMNS,
    build_failure_analysis,
    build_question_mapping_report,
    build_source_coverage,
    collect,
    write_reports,
)
from apps.applications.exploration.safety import NoSubmitGuard  # noqa: E402


# ============================================================
# Fakes
# ============================================================


class _FakeRoute:
    def __init__(self, request):
        self.request = request
        self.action = ""

    def continue_(self):
        self.action = "continue"

    def abort(self):
        self.action = "abort"


class _FakeRequest:
    def __init__(self, method="GET", url="https://example.test/form"):
        self.method = method
        self.url = url


class _FakeContext:
    def __init__(self, *, route_raises=False):
        self.routes = []
        self.unrouted = []
        self.route_raises = route_raises

    def route(self, pattern, handler):
        if self.route_raises:
            raise RuntimeError("routing is unavailable")
        self.routes.append((pattern, handler))

    def unroute(self, pattern, handler):
        self.unrouted.append((pattern, handler))


class _FakeLocator:
    def __init__(self, text="Next", *, visible=True, clickable=True):
        self._text = text
        self._visible = visible
        self._clickable = clickable
        self.clicked = 0
        self.scrolled = 0

    def inner_text(self, timeout=None):
        return self._text

    def get_attribute(self, name, timeout=None):
        return None

    def is_visible(self):
        return self._visible

    def scroll_into_view_if_needed(self, timeout=None):
        self.scrolled += 1

    def click(self, timeout=None):
        if not self._clickable:
            raise RuntimeError("element is not clickable")
        self.clicked += 1


# ============================================================
# The no-submission guard
# ============================================================


class TestNoSubmitGuard:
    """The guard must make submission impossible, not merely unlikely."""

    def test_a_final_submit_control_is_never_clicked(self):
        guard = NoSubmitGuard()
        locator = _FakeLocator("Submit application")

        record = guard.safe_click(locator)

        assert record["clicked"] is False
        assert record["refused"] is True
        assert locator.clicked == 0
        assert guard.blocked_clicks

    @pytest.mark.parametrize(
        "label",
        [
            "Submit",
            "Submit application",
            "Submit my application",
            "Send application",
            "Complete application",
            "Finish application",
            "Apply and submit",
            "Submit now",
        ],
    )
    def test_every_final_submit_label_is_refused(self, label):
        assert NoSubmitGuard.is_final_submit(label) is True

    @pytest.mark.parametrize(
        "label",
        [
            "Next",
            "Continue",
            "Apply now",
            "Save and continue",
            "Back",
        ],
    )
    def test_a_safe_control_is_not_refused(self, label):
        assert NoSubmitGuard.is_final_submit(label) is False

    def test_a_safe_control_is_clicked(self):
        guard = NoSubmitGuard()
        locator = _FakeLocator("Next")

        record = guard.safe_click(locator)

        assert record["clicked"] is True
        assert record["refused"] is False
        assert locator.clicked == 1

    def test_a_non_idempotent_request_is_aborted(self):
        guard = NoSubmitGuard()
        guard.install_context(_FakeContext())
        route = _FakeRoute(_FakeRequest("POST", "https://ats.test/api/apply"))

        guard._route(route)

        assert route.action == "abort"
        assert guard.blocked_requests
        assert guard.blocked_requests[0]["method"] == "POST"

    @pytest.mark.parametrize("method", ["GET", "HEAD", "OPTIONS"])
    def test_an_idempotent_request_is_allowed(self, method):
        guard = NoSubmitGuard()
        guard.install_context(_FakeContext())
        route = _FakeRoute(_FakeRequest(method, "https://ats.test/form"))

        guard._route(route)

        assert route.action == "continue"
        assert guard.blocked_requests == []

    def test_the_challenge_handshake_is_allowed(self):
        """Cloudflare's own handshake carries no applicant data."""
        guard = NoSubmitGuard()
        guard.install_context(_FakeContext())
        route = _FakeRoute(
            _FakeRequest(
                "POST",
                "https://www.indeed.com/cdn-cgi/challenge-platform/h/b",
            )
        )

        guard._route(route)

        assert route.action == "continue"
        assert guard.blocked_requests == []

    def test_a_failed_installation_is_reported_not_swallowed(self):
        guard = NoSubmitGuard()

        installed = guard.install_context(_FakeContext(route_raises=True))

        assert installed is False
        assert guard.transport_guard_installed is False
        assert guard.transport_guard_error

    def test_uninstall_removes_the_route(self):
        context = _FakeContext()
        guard = NoSubmitGuard()
        guard.install_context(context)

        guard.uninstall()

        assert context.unrouted
        assert guard.transport_guard_installed is False

    def test_the_in_page_script_neutralises_every_submission_path(self):
        script = safety_module.GUARD_SCRIPT
        assert "addEventListener('submit'" in script
        assert "stopImmediatePropagation" in script
        assert "proto.submit" in script
        assert "proto.requestSubmit" in script
        assert "preventDefault" in script

    def test_the_guard_never_reports_that_submission_was_possible(self):
        assert NoSubmitGuard().submission_was_possible() is False


# ============================================================
# Field classification
# ============================================================


def _classify(**overrides):
    params = dict(
        kind="text",
        mode="AUTO_FILL",
        concept="full_name",
        fact_keys=["full_name"],
        has_answer=True,
        confidence=1.0,
        resolution_source="profile",
        required=True,
    )
    params.update(overrides)
    return classify_field(**params)


class TestFieldClassification:
    def test_a_file_field_needs_an_upload(self):
        assert _classify(kind="file") == FILE_UPLOAD_REQUIRED

    def test_an_unknown_control_kind_is_unsupported(self):
        assert _classify(kind="unknown") == UNSUPPORTED_FIELD_TYPE

    def test_a_required_field_without_a_concept_is_unmapped(self):
        assert (
            _classify(concept="", fact_keys=[])
            == QUESTION_UNMAPPED
        )

    def test_an_optional_field_without_a_concept_is_optional(self):
        assert (
            _classify(concept="", fact_keys=[], required=False)
            == OPTIONAL_UNANSWERED
        )

    def test_a_do_not_answer_question_needs_a_human(self):
        assert _classify(mode="DO_NOT_ANSWER") == MANUAL_REVIEW_REQUIRED

    def test_a_sensitive_question_needs_a_human(self):
        assert _classify(mode="ASK_USER") == MANUAL_REVIEW_REQUIRED

    def test_a_job_context_question_needs_a_human(self):
        assert _classify(mode="JOB_CONTEXT") == MANUAL_REVIEW_REQUIRED

    def test_a_known_concept_without_a_value_has_no_answer_source(self):
        assert (
            _classify(has_answer=False) == ANSWER_SOURCE_MISSING
        )

    def test_an_optional_known_concept_without_a_value_is_optional(self):
        assert (
            _classify(has_answer=False, required=False)
            == OPTIONAL_UNANSWERED
        )

    def test_a_verify_answer_is_low_confidence(self):
        assert _classify(mode="VERIFY") == AUTO_ANSWER_LOW_CONFIDENCE

    def test_a_confident_verified_answer_is_confident(self):
        assert _classify() == AUTO_ANSWER_CONFIDENT

    def test_an_unverified_source_is_never_confident(self):
        """A local-model answer is never treated as verified data."""
        assert (
            _classify(resolution_source="ollama", confidence=1.0)
            == AUTO_ANSWER_LOW_CONFIDENCE
        )

    def test_a_low_confidence_answer_is_low_confidence(self):
        assert _classify(confidence=0.4) == AUTO_ANSWER_LOW_CONFIDENCE

    def test_a_conditional_field_is_reported_as_such(self):
        assert (
            _classify(confidence=0.3, is_conditional=True)
            == CONDITIONAL_FIELD_UNRESOLVED
        )

    def test_every_classification_has_a_remediation(self):
        for classification in indeed_exploration.FIELD_CLASSIFICATIONS:
            assert remediation_for(classification), classification


# ============================================================
# Read-back comparison
# ============================================================


class TestValueMatching:
    def test_an_exact_text_match_verifies(self):
        assert indeed_exploration._values_match(
            "Naman Sharma", "Naman Sharma", "text", []
        )

    def test_a_text_mismatch_does_not_verify(self):
        assert not indeed_exploration._values_match(
            "Naman", "Naman Sharma", "text", []
        )

    def test_a_select_matches_on_the_option_value(self):
        options = [{"label": "India", "value": "in", "selected": True}]
        assert indeed_exploration._values_match(
            "in", "India", "select", options
        )

    def test_an_unchecked_radio_does_not_verify(self):
        assert not indeed_exploration._values_match(
            "unchecked", "Yes", "radio", []
        )

    def test_a_checked_radio_verifies(self):
        options = [
            {"label": "Yes", "value": "1", "selected": True},
        ]
        assert indeed_exploration._values_match(
            "checked", "Yes", "radio", options
        )
    def test_a_checked_radio_with_a_different_selected_option_does_not_verify(self):
        options = [
            {"label": "No", "value": "0", "selected": True},
            {"label": "Yes", "value": "1", "selected": False},
        ]

        assert not indeed_exploration._values_match(
            "checked", "Yes", "radio", options
        )
    def test_a_checked_checkbox_with_no_matching_selected_option_does_not_verify(self):
        options = [
            {"label": "Python", "value": "python", "selected": True},
            {"label": "Java", "value": "java", "selected": False},
        ]

        assert not indeed_exploration._values_match(
            "checked", "Java", "checkbox", options
        )

# ============================================================
# The readiness score
# ============================================================


class TestReadinessScoring:
    def _explorer(self):
        return indeed_exploration.IndeedExplorer(profile={})

    def test_a_fully_resolved_form_is_ready_for_manual_review(self):
        explorer = self._explorer()
        result = IndeedJobResult(
            run_id="r", job_id="1", provider="greenhouse",
            application_url="https://ats.test/apply", steps_explored=2,
            fields_detected=2, required_detected=1,
            fields_mapped=1, fields_filled=1, fields_verified=1,
            steps=[{"step": 1}],
        )
        result.findings = [
            {
                "required": True,
                "classification": AUTO_ANSWER_CONFIDENT,
                "filled": True,
                "verified": True,
            }
        ]

        explorer._score_readiness(result)

        assert result.status == READY_FOR_MANUAL_REVIEW
        assert result.readiness_score > 0.8

    def test_a_missing_answer_blocks_the_flow(self):
        explorer = self._explorer()
        result = IndeedJobResult(
            run_id="r", job_id="1", provider="greenhouse",
            application_url="https://ats.test/apply", steps_explored=1,
            fields_detected=1, required_detected=1,
            unresolved_required=1, steps=[{"step": 1}],
        )
        result.findings = [
            {"required": True, "classification": QUESTION_UNMAPPED}
        ]

        explorer._score_readiness(result)

        assert result.status == BLOCKED_BY_MISSING_ANSWER

    def test_a_validation_error_fails_the_dry_run(self):
        explorer = self._explorer()
        result = IndeedJobResult(
            run_id="r", job_id="1", provider="greenhouse",
            application_url="https://ats.test/apply", steps_explored=1,
            fields_detected=1, required_detected=1, fields_mapped=1,
            fields_filled=1, fields_verified=1, validation_errors=2,
            steps=[{"step": 1}],
        )
        result.findings = [
            {
                "required": True,
                "classification": AUTO_ANSWER_CONFIDENT,
                "filled": True,
                "verified": True,
            }
        ]

        explorer._score_readiness(result)

        assert result.status == DRY_RUN_VALIDATION_FAILED

    def test_a_form_that_was_never_found_is_reported_as_such(self):
        explorer = self._explorer()
        result = IndeedJobResult(
            run_id="r", job_id="1", provider="greenhouse",
            application_url="https://ats.test/apply", steps_explored=0,
        )

        explorer._score_readiness(result)

        assert result.status == FORM_NOT_FOUND

    def test_a_partial_exploration_is_reported_as_such(self):
        explorer = self._explorer()
        result = IndeedJobResult(
            run_id="r", job_id="1", provider="greenhouse",
            application_url="https://ats.test/apply", steps_explored=1,
            fields_detected=1, required_detected=1, steps=[{"step": 1}],
        )
        result.findings = [
            {"required": True, "classification": QUESTION_UNMAPPED}
        ]

        explorer._score_readiness(result)

        assert result.status == FORM_PARTIALLY_EXPLORED


# ============================================================
# The report writers
# ============================================================


def _sample_result(job_id="1", **overrides):
    result = {
        "run_id": "run-1",
        "job_id": job_id,
        "title": "Software Engineer",
        "company": "ACME",
        "listing_url": "https://www.indeed.com/viewjob?jk=1",
        "application_url": "https://boards.greenhouse.io/acme/jobs/1",
        "provider": "greenhouse",
        "apply_surface": "external_ats",
        "status": READY_FOR_MANUAL_REVIEW,
        "failure_class": "OK",
        "failure_detail": "",
        "steps_explored": 2,
        "fields_detected": 3,
        "required_detected": 1,
        "fields_mapped": 1,
        "fields_filled": 1,
        "fields_verified": 1,
        "unresolved_required": 0,
        "validation_errors": 0,
        "uploads_required": 0,
        "uploads_available": 0,
        "readiness_score": 0.9,
        "readiness_conditions": {},
        "timings_ms": {},
        "browser_errors": [],
        "guard_evidence": {},
        "redirect_chain": [],
        "iframes": [],
        "steps": [
            {
                "step": 1,
                "url": "https://boards.greenhouse.io/acme/jobs/1",
                "provider": "greenhouse",
                "fields_detected": 3,
                "required_count": 1,
                "unresolved_questions": [],
                "validation_errors": ["Enter your email"],
                "action_attempted": "Next",
                "next_step_loaded": True,
                "note": "",
            }
        ],
        "findings": [
            {
                "job_id": job_id,
                "step": 1,
                "index": 0,
                "field_id": "f1",
                "original_label": "What is your full name?",
                "normalized_label": "full_name",
                "control_type": "text",
                "required": True,
                "visible": True,
                "enabled": True,
                "placeholder": "",
                "help_text": "",
                "options": [],
                "has_value": False,
                "value_length": 0,
                "ontology_concept": "full_name",
                "answer_source": ["full_name"],
                "answer_mode": "AUTO_FILL",
                "answer_present": True,
                "answer_length": 11,
                "confidence": 1.0,
                "resolution_source": "profile",
                "classification": AUTO_ANSWER_CONFIDENT,
                "reason": "deterministic profile mapping",
                "remediation": "",
                "filled": True,
                "verified": True,
                "validation_error": "",
            }
        ],
        "artifact_dir": "",
        "submitted": False,
        "submission_note": "no application submission was attempted",
    }
    result.update(overrides)
    return result


class TestReports:
    def test_every_artefact_is_written(self, tmp_path):
        results = [_sample_result()]

        summary = write_reports(
            results=results,
            run_meta={"run_id": "run-1"},
            out_dir=tmp_path,
        )

        for name in (
            "run_summary.json",
            "job_results.jsonl",
            "field_inventory.jsonl",
            "question_mapping_report.json",
            "browser_errors.jsonl",
            "validation_errors.jsonl",
            "readiness_report.csv",
            "readiness_report.xlsx",
            "failure_analysis.md",
            "source_coverage.json",
        ):
            assert (tmp_path / name).exists(), name

        assert summary["jobs_explored"] == 1
        assert summary["forms_detected"] == 3
        assert summary["fields_verified"] == 1
        assert summary["submissions_performed"] == 0
        assert summary["submission_attempted"] is False

    def test_the_answer_value_is_never_written(self, tmp_path):
        finding = indeed_exploration.FieldFinding(
            job_id="1",
            step=1,
            index=0,
            field_id="f1",
            original_label="What is your full name?",
            normalized_label="full_name",
            control_type="text",
            required=True,
            visible=True,
            enabled=True,
            answer="Naman Sharma",
            confidence=1.0,
            resolution_source="profile",
            classification=AUTO_ANSWER_CONFIDENT,
        )

        payload = finding.to_dict()

        assert "answer" not in payload
        assert payload["answer_present"] is True
        assert payload["answer_length"] == len("Naman Sharma")
        assert "Naman Sharma" not in json.dumps(payload)

    def test_the_csv_has_the_expected_columns(self, tmp_path):
        import csv

        write_reports(
            results=[_sample_result()],
            run_meta={"run_id": "r"},
            out_dir=tmp_path,
        )

        with (tmp_path / "readiness_report.csv").open() as handle:
            rows = list(csv.DictReader(handle))

        assert list(rows[0].keys()) == READINESS_COLUMNS
        assert rows[0]["submitted"] == "false"

    def test_the_failure_analysis_states_that_nothing_was_submitted(self, tmp_path):
        write_reports(
            results=[_sample_result()],
            run_meta={"run_id": "r"},
            out_dir=tmp_path,
        )

        text = (tmp_path / "failure_analysis.md").read_text()

        assert "No application was submitted" in text
        assert "never bypassed" in text

    def test_the_question_mapping_report_counts_the_gaps(self):
        results = [_sample_result()]
        results[0]["findings"].append(
            dict(
                results[0]["findings"][0],
                classification=QUESTION_UNMAPPED,
                ontology_concept="",
                answer_source=[],
                required=True,
            )
        )
        collections = collect(results)

        report = build_question_mapping_report(collections["findings"])

        assert report["fields_observed"] == 2
        assert report["required_fields"] == 2
        assert report["required_fields_mapped"] == 1
        assert report["unresolved_questions"]

    def test_the_source_coverage_reports_what_was_not_observed(self):
        coverage = build_source_coverage([_sample_result()])

        assert coverage["jobs_explored"] == 1
        assert "greenhouse" in coverage["by_provider"]
        assert coverage["not_observed"]

    def test_the_failure_analysis_groups_the_failures(self):
        results = [
            _sample_result(
                job_id="2",
                status=FORM_NOT_FOUND,
                failure_class="FORM_NOT_FOUND",
                failure_detail="no apply control found",
            )
        ]
        collections = collect(results)

        text = build_failure_analysis(results, collections)

        assert "Form not found" in text
        assert "FORM_NOT_FOUND" in text


# ============================================================
# The exploration result contract
# ============================================================


class TestResultContract:
    def test_a_result_never_claims_a_submission(self):
        candidate = IndeedCandidate(job_id="abc", title="x")
        assert candidate.to_dict()["job_id"] == "abc"

        result = IndeedJobResult(run_id="r", job_id="abc")
        payload = result.to_dict()

        assert payload["submitted"] is False
        assert "no application submission was attempted" in (
            payload["submission_note"]
        )

    def test_the_submission_not_attempted_status_exists(self):
        assert SUBMISSION_NOT_ATTEMPTED in indeed_exploration.READINESS_STATUSES

    def test_every_readiness_status_is_documented(self):
        assert set(indeed_exploration.READINESS_STATUSES) == {
            "DISCOVERY_FAILED",
            "APPLICATION_INACCESSIBLE",
            "FORM_NOT_FOUND",
            "FORM_PARTIALLY_EXPLORED",
            "BLOCKED_BY_ACCESS_CHALLENGE",
            "BLOCKED_BY_UNSUPPORTED_FIELD",
            "BLOCKED_BY_MISSING_ANSWER",
            "DRY_RUN_VALIDATION_FAILED",
            "READY_FOR_MANUAL_REVIEW",
            "READY_FOR_SEPARATE_AUTHORIZED_EXECUTION",
            "SUBMISSION_NOT_ATTEMPTED",
            "SKIPPED_NON_NATIVE_APPLY",
        }

# ============================================================
# The command
# ============================================================


class TestCommand:
    def test_the_command_is_registered(self):
        from django.core.management import get_commands

        assert get_commands().get("explore_indeed_applications") == (
            "apps.applications"
        )

    def test_the_command_module_never_enables_submission(self):
        source = (
            REPO
            / "apps/applications/management/commands"
            / "explore_indeed_applications.py"
        ).read_text(encoding="utf-8")
        # The board context is built with submission explicitly disabled,
        # and the command never touches the approval ledger.
        assert "auto_submit=False" in source
        assert "auto_submit=True" not in source
        assert "approve(" not in source
        assert "is_approved" not in source
        assert "JOBAGENT_ALLOW_SUBMIT" not in source

    def test_the_sandbox_keeps_the_operator_knowledge_file_intact(self, tmp_path):
        from apps.applications.management.commands import (
            explore_indeed_applications as command_module,
        )

        source = tmp_path / "knowledge.json"
        source.write_text(json.dumps({"answers": {}}), encoding="utf-8")
        original = source.read_text(encoding="utf-8")

        command = command_module.Command()
        sandboxed = command._sandbox_knowledge(str(source), tmp_path / "out")

        assert sandboxed != str(source)
        assert Path(sandboxed).read_text(encoding="utf-8") == original
        assert source.read_text(encoding="utf-8") == original
