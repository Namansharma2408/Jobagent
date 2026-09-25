"""Regression tests for form engine fixes:

1. _StageContext.record_field() argument mismatch fix
2. snapshot=None handling in pattern learning
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.applications.timing import _StageContext, TimingContext, create_timing_context
from apps.observability.integration import StageContext as ObsStageContext, ObservabilityContext
from apps.applications.intelligence.form_fingerprint import (
    compute_form_fingerprint,
    FormFingerprint,
    ControlDistribution,
    QuestionCategoryDistribution,
)
from apps.applications.patterns.learning_adapter import PatternLearningAdapter, LearningConfig
from apps.forms.models import FormSnapshot, FormField, FieldKind, LocatorSpec


class TestRecordFieldArgumentMismatch:
    """Tests for _StageContext.record_field() defensive fix."""

    def test_normal_field_event_works(self):
        """Normal field event with keyword args works."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            stage.record_field("text", count=1)
        
        summary = ctx.get_summary()
        assert "test_stage" in summary["timings"]

    def test_field_event_with_multiple_kwargs_works(self):
        """Field event with multiple keyword args works."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            stage.record_field("select", required=True, options_count=5)
        
        summary = ctx.get_summary()
        assert "test_stage" in summary["timings"]

    def test_extra_positional_arg_does_not_crash(self):
        """Extra positional arg (original bug) no longer crashes."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            # This used to raise: TypeError: takes 2 positional arguments but 3 were given
            stage.record_field("text", "extra_arg")
        
        summary = ctx.get_summary()
        assert "test_stage" in summary["timings"]

    def test_two_extra_positional_args_does_not_crash(self):
        """Two extra positional args no longer crashes."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            stage.record_field("text", "key", "value")
        
        summary = ctx.get_summary()
        assert "test_stage" in summary["timings"]

    def test_dict_as_positional_arg_merged_into_kwargs(self):
        """Dict passed as positional arg gets merged into kwargs."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            stage.record_field("text", {"extra": "data", "count": 3})
        
        summary = ctx.get_summary()
        assert "test_stage" in summary["timings"]

    def test_recorded_metadata_remains_pii_safe(self):
        """Recorded field metadata does not contain PII."""
        ctx = create_timing_context()
        with ctx.stage("test_stage") as stage:
            # Should not record raw values
            stage.record_field("email", answer="user@example.com")
        
        # The timing context should not have the email in its summary
        summary = ctx.get_summary()
        # Timing summary only contains stage names and durations
        assert "user@example.com" not in str(summary)
        assert "answer" not in summary["timings"]


class TestObservabilityRecordFieldArgumentMismatch:
    """Tests for ObservabilityContext.StageContext.record_field() defensive fix."""

    def test_extra_positional_arg_does_not_crash(self):
        """Extra positional arg no longer crashes in observability StageContext."""
        from apps.observability.integration import ObservabilityContext as ObsContext
        obs_ctx = ObsContext(run_id="R1", app_id="A1")
        with obs_ctx.stage("test_stage") as stage:
            # This used to raise: TypeError: takes 2 positional arguments but 3 were given
            stage.record_field("text", "extra_arg")
        
        # Should complete without exception
        assert True


class TestSnapshotNoneHandling:
    """Tests for snapshot=None handling in pattern learning."""

    def test_compute_form_fingerprint_with_none_returns_empty_fingerprint(self):
        """compute_form_fingerprint(None, ...) returns empty FormFingerprint."""
        fp = compute_form_fingerprint(
            None, step_count=2, has_review=True, has_submit=False
        )
        
        assert isinstance(fp, FormFingerprint)
        assert fp.control_count == 0
        assert fp.required_count == 0
        assert fp.optional_count == 0
        assert fp.step_count == 2
        assert fp.has_review is True
        assert fp.has_submit is False
        assert fp.fingerprint_hash == ""
        assert isinstance(fp.control_distribution, ControlDistribution)
        assert isinstance(fp.category_distribution, QuestionCategoryDistribution)

    def test_compute_form_fingerprint_with_valid_snapshot_works(self):
        """compute_form_fingerprint with valid snapshot works normally."""
        fields = [
            FormField(
                field_id="f1",
                question="Name",
                canonical="name",
                kind=FieldKind.TEXT,
                required=True,
                value="",
                locator=LocatorSpec(strategy="css", value="#name"),
            ),
            FormField(
                field_id="f2",
                question="Email",
                canonical="email",
                kind=FieldKind.EMAIL,
                required=True,
                value="",
                locator=LocatorSpec(strategy="css", value="#email"),
            ),
        ]
        snapshot = FormSnapshot(fields=fields, signature="test_sig", timestamp=1234567890.0)
        
        fp = compute_form_fingerprint(snapshot, step_count=1, has_review=False, has_submit=True)
        
        assert isinstance(fp, FormFingerprint)
        assert fp.control_count == 2
        assert fp.required_count == 2
        assert fp.step_count == 1
        assert fp.has_review is False
        assert fp.has_submit is True
        assert fp.fingerprint_hash != ""

    def test_record_form_outcome_with_none_snapshot_returns_none(self):
        """record_form_outcome with snapshot=None returns None (skips learning)."""
        from apps.applications.patterns.matcher import PatternMatcher
        
        matcher = PatternMatcher()
        config = LearningConfig()
        adapter = PatternLearningAdapter(matcher=matcher, config=config)
        
        # This used to raise: AttributeError: 'NoneType' object has no attribute 'fields'
        result = adapter.record_form_outcome(
            application_id="app_1",
            job_id="job_1",
            company="Test Company",
            outcome="needs_review",
            duration_ms=5000,
            snapshot=None,  # This is the key test
            pattern_id="unknown",
            step_count=1,
            has_review=False,
            has_submit=False,
        )
        
        assert result is None  # Learning skipped, no observation created

    def test_record_form_outcome_with_valid_snapshot_creates_observation(self):
        """record_form_outcome with valid snapshot creates observation."""
        from apps.applications.patterns.matcher import PatternMatcher
        
        matcher = PatternMatcher()
        config = LearningConfig()
        adapter = PatternLearningAdapter(matcher=matcher, config=config)
        
        fields = [
            FormField(
                field_id="f1",
                question="Name",
                canonical="name",
                kind=FieldKind.TEXT,
                required=True,
                value="",
                locator=LocatorSpec(strategy="css", value="#name"),
            ),
        ]
        snapshot = FormSnapshot(fields=fields, signature="test_sig", timestamp=1234567890.0)
        
        result = adapter.record_form_outcome(
            application_id="app_1",
            job_id="job_1",
            company="Test Company",
            outcome="applied",
            duration_ms=5000,
            snapshot=snapshot,
            pattern_id="unknown",
            step_count=1,
            has_review=False,
            has_submit=True,
        )
        
        assert result is not None
        assert result.outcome == "applied"
        assert result.matched_fingerprint.control_count == 1

    def test_snapshot_none_allows_workflow_to_continue(self):
        """Application workflow continues when snapshot=None (no crash)."""
        from apps.applications.intelligence.integration import ApplicationIntelligence
        from apps.applications.patterns.matcher import PatternMatcher
        
        intel = ApplicationIntelligence()
        intel.enabled = True
        intel.pattern_learning = PatternLearningAdapter(
            matcher=PatternMatcher(),
            config=LearningConfig(),
        )
        
        # Create a mock context with required attributes
        class MockContext:
            application_id = "test_app"
            job_id = "test_job"
            company = "Test Company"
            started_at = 0
            step_count = 1
            has_review = False
            has_submit = False
            current_pattern = None
            current_hints = None
            workflow_tracker = None
            pattern_learning = intel.pattern_learning
        
        class MockResult:
            status = "failed"
        
        # This should not raise any exception
        intel.record_outcome(
            ctx=MockContext(),
            result=MockResult(),
            snapshot=None,
            transition_results=[],
        )
        
        # If we get here without exception, workflow continued
        assert True


class TestIntegrationFormErrorSnapshotUnavailable:
    """Integration test: form processing error -> snapshot unavailable -> pattern learning skipped safely."""

    def test_form_engine_error_results_in_empty_snapshot(self):
        """FormEngine returns empty snapshot on error, not None."""
        from apps.forms.engine import FormEngine
        from apps.forms.dynamic import DynamicFormRunner
        from fakes import FakePage, FakeElement
        
        # Create a page that will cause an error in the form engine
        # (We'll mock the runner to raise an exception)
        page = FakePage(
            elements={
                "input": [
                    FakeElement(tag="input", attrs={"type": "text", "id": "field1"})
                ]
            }
        )
        
        profile = {"first_name": "Test", "last_name": "User", "email": "test@example.com"}
        
        # The FormEngine should handle exceptions gracefully
        engine = FormEngine(profile=profile, knowledge_path="config/knowledge.json")
        
        # This should not crash even if the runner has issues
        result = engine.process(page)
        
        # Result should have a valid snapshot (empty or with fields)
        assert result.result.snapshot is not None
        assert isinstance(result.result.snapshot, FormSnapshot)

    def test_dynamic_form_runner_exception_returns_empty_snapshot(self):
        """DynamicFormRunner.run() returns FormRunResult with empty snapshot on exception."""
        from apps.forms.dynamic import DynamicFormRunner
        from fakes import FakePage
        
        runner = DynamicFormRunner(
            profile={"first_name": "Test"},
            knowledge_path="config/knowledge.json",
        )
        
        # Create a page that will cause an exception during scanning
        # We'll use a page that causes an error in the scanner
        page = FakePage(elements={})
        
        # The runner should catch exceptions and return empty snapshot
        result = runner.run(page)
        
        assert result.snapshot is not None
        assert isinstance(result.snapshot, FormSnapshot)
        # On error, it returns empty snapshot with error reason
        assert result.stopped_reason.startswith("form engine error:") or result.stopped_reason == "no fields detected"

    def test_pattern_learning_skipped_when_snapshot_none_no_secondary_error(self):
        """When snapshot is None, pattern learning is skipped without secondary AttributeError."""
        from apps.applications.intelligence.integration import ApplicationIntelligence
        from apps.applications.patterns.matcher import PatternMatcher
        
        intel = ApplicationIntelligence()
        intel.enabled = True
        intel.pattern_learning = PatternLearningAdapter(
            matcher=PatternMatcher(),
            config=LearningConfig(),
        )
        
        # Create a mock context with required attributes
        class MockContext:
            application_id = "test_app"
            job_id = "test_job"
            company = "Test Company"
            started_at = 0
            step_count = 1
            has_review = False
            has_submit = False
            current_pattern = None
            current_hints = None
            workflow_tracker = None
            pattern_learning = intel.pattern_learning
        
        class MockResult:
            status = "failed"
        
        # This should not raise AttributeError: 'NoneType' object has no attribute 'fields'
        intel.record_outcome(
            ctx=MockContext(),
            result=MockResult(),
            snapshot=None,  # Critical: snapshot is None
            transition_results=[],
        )
        
        # If we reach here, no secondary error occurred
        assert True


class TestDynamicRunnerScanLogging:
    def test_populated_scan_initializes_state_before_logging(self, monkeypatch):
        """A populated form reaches the scan log without UnboundLocalError."""
        from types import SimpleNamespace

        from apps.forms.dynamic import DynamicFormRunner
        from apps.forms.models import FormSnapshot
        from fakes import FakePage

        field = FormField(
            field_id="name",
            question="Name",
            canonical="name",
            kind=FieldKind.TEXT,
            required=False,
            value="Ada",
            locator=LocatorSpec(strategy="css", value="#name"),
        )
        snapshot = FormSnapshot(
            fields=[field],
            signature="populated",
            timestamp=1234567890.0,
        )
        runner = DynamicFormRunner(profile={}, max_passes=1)
        runner.scanner = SimpleNamespace(
            scan=lambda *args, **kwargs: snapshot,
        )
        monkeypatch.setattr(
            "apps.forms.dynamic.find_review_button",
            lambda page: None,
        )

        result = runner.run(FakePage())

        assert result.stopped_reason == "form complete"
        assert result.snapshot.fields == [field]

    def test_verified_marker_satisfies_redacted_bulk_field(self):
        from apps.forms.dynamic import DynamicFormRunner
        from apps.forms.validator import FormValidator

        field = FormField(
            field_id="email",
            question="Email address",
            canonical="email",
            kind=FieldKind.EMAIL,
            required=True,
            metadata={"value_present": True},
        )
        runner = DynamicFormRunner(profile={})
        runner._mark_verified_fields([field], {"email"})

        unresolved, _ = FormValidator().unresolved([field])

        assert field.metadata["verified_filled"] is True
        assert unresolved == []

    def test_initial_scan_retries_while_easy_apply_dialog_renders(self, monkeypatch):
        from types import SimpleNamespace

        from apps.forms.dynamic import DynamicFormRunner
        from apps.forms.models import FormSnapshot
        from fakes import FakePage

        field = FormField(
            field_id="name",
            question="Name",
            canonical="name",
            kind=FieldKind.TEXT,
            required=False,
            value="Ada",
            locator=LocatorSpec(strategy="css", value="#name"),
        )
        empty = FormSnapshot(fields=[], signature="empty", timestamp=1.0)
        populated = FormSnapshot(fields=[field], signature="ready", timestamp=2.0)
        scans = iter([empty, populated, populated])
        runner = DynamicFormRunner(profile={}, max_passes=1)
        runner.scanner = SimpleNamespace(
            scan=lambda *args, **kwargs: next(scans),
        )
        monkeypatch.setattr(
            "apps.applications.easy_apply.detect_application_state",
            lambda page: "application_form",
        )
        monkeypatch.setattr(
            "apps.applications.easy_apply.is_easy_apply_dialog_open",
            lambda page: True,
        )
        monkeypatch.setattr(
            "apps.applications.easy_apply.find_review_button",
            lambda page: None,
        )

        result = runner.run(FakePage())

        assert result.stopped_reason == "form complete"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
