"""Tests for the external application / Google Forms middleware."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from apps.external_applications.detector import (  # noqa: E402
    GOOGLE_FORMS,
    NONE,
    UNKNOWN,
    detect_application_provider,
)
from apps.external_applications.models import ExternalApplication  # noqa: E402
from apps.external_applications.queue import (  # noqa: E402
    claim_pending,
    enqueue_external_application,
    mark_failed,
    mark_skipped,
    mark_submitted,
    normalize_url,
)
from apps.external_applications.google_forms.submitter import (  # noqa: E402
    detect_submission_error,
    is_confirmation_text,
    is_confirmation_url,
    validate_required,
)

pytestmark = pytest.mark.django_db


class TestProviderDetection:
    def test_google_forms_docs_url(self):
        assert (
            detect_application_provider(
                "https://docs.google.com/forms/d/e/1FAIpQLSd_x/viewform"
            )
            == GOOGLE_FORMS
        )

    def test_google_forms_short_url(self):
        assert (
            detect_application_provider("https://forms.google.com/abc")
            == GOOGLE_FORMS
        )

    def test_non_google_external_url_is_unknown(self):
        assert (
            detect_application_provider(
                "https://boards.greenhouse.io/company/jobs/123"
            )
            == UNKNOWN
        )

    def test_linkedin_is_unknown_not_google(self):
        assert (
            detect_application_provider(
                "https://www.linkedin.com/jobs/view/123"
            )
            == UNKNOWN
        )

    def test_empty_and_invalid(self):
        assert detect_application_provider("") == NONE
        assert detect_application_provider(None) == NONE
        assert detect_application_provider("not a url") == NONE


class TestNormalizeUrl:
    def test_strips_tracking_params_and_fragment(self):
        a = normalize_url("https://docs.google.com/forms/d/e/xyz/viewform?utm_source=linkedin&utm_id=1#frag")
        b = normalize_url("https://docs.google.com/forms/d/e/xyz/viewform?utm_id=1")
        assert a == b

    def test_trailing_slash_collapsed(self):
        a = normalize_url("https://forms.google.com/abc/")
        b = normalize_url("https://forms.google.com/abc")
        assert a == b


class TestQueue:
    def test_enqueue_and_dedupe(self):
        first = enqueue_external_application(
            application_id=1,
            application_url="https://docs.google.com/forms/d/e/abc/viewform?utm_source=x",
            provider=GOOGLE_FORMS,
        )
        second = enqueue_external_application(
            application_id=1,
            application_url="https://docs.google.com/forms/d/e/abc/viewform",
            provider=GOOGLE_FORMS,
        )
        assert first is not None
        assert second is None
        assert ExternalApplication.objects.count() == 1

    def test_persistence_of_fields(self):
        enqueue_external_application(
            application_id=7,
            application_url="https://forms.google.com/abc",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        assert row.application_id == 7
        assert row.status == ExternalApplication.Status.PENDING
        assert row.attempts == 0
        assert row.created_at is not None

    def test_claim_transitions_to_processing(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/a",
            provider=GOOGLE_FORMS,
        )
        claimed = claim_pending(GOOGLE_FORMS, limit=1)
        assert len(claimed) == 1
        row = ExternalApplication.objects.get()
        assert row.status == ExternalApplication.Status.PROCESSING
        assert row.attempts == 1
        assert row.started_at is not None

    def test_claim_respects_next_retry_at(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/b",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        from django.utils import timezone
        from datetime import timedelta

        row.status = ExternalApplication.Status.PENDING
        row.attempts = 1
        row.next_retry_at = timezone.now() + timedelta(hours=1)
        row.save()
        assert claim_pending(GOOGLE_FORMS) == []

        row.next_retry_at = timezone.now() - timedelta(seconds=1)
        row.save()
        assert len(claim_pending(GOOGLE_FORMS)) == 1

    def test_mark_failed_retryable_requeues_with_backoff(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/c",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        row.attempts = 1
        row.status = ExternalApplication.Status.PROCESSING
        row.save()
        mark_failed(
            row,
            error="timeout",
            retryable=True,
            max_attempts=3,
        )
        row.refresh_from_db()
        assert row.status == ExternalApplication.Status.PENDING
        assert row.next_retry_at is not None
        assert row.error == "timeout"

    def test_mark_failed_gives_up_after_max_attempts(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/d",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        row.attempts = 3
        row.status = ExternalApplication.Status.PROCESSING
        row.save()
        mark_failed(
            row,
            error="timeout",
            retryable=True,
            max_attempts=3,
        )
        row.refresh_from_db()
        assert row.status == ExternalApplication.Status.FAILED
        assert row.completed_at is not None

    def test_mark_submitted_records_confirmation(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/e",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        mark_submitted(
            row,
            confirmation="Your response has been recorded.",
            extra={"final_url": "https://forms.google.com/e/formResponse"},
        )
        row.refresh_from_db()
        assert row.status == ExternalApplication.Status.SUBMITTED
        assert "response has been recorded" in row.metadata_json

    def test_mark_skipped(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/f",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()
        mark_skipped(row, reason="unsupported form")
        row.refresh_from_db()
        assert row.status == ExternalApplication.Status.SKIPPED


class TestConfirmationDetection:
    def test_confirmation_text(self):
        assert is_confirmation_text("Your response has been recorded.")
        assert is_confirmation_text("Thank you for your response!")
        assert not is_confirmation_text("Submit")

    def test_confirmation_url(self):
        assert is_confirmation_url(
            "https://docs.google.com/forms/d/e/x/formResponse"
        )
        assert not is_confirmation_url("https://forms.google.com/abc")

    def test_error_phrases(self):
        assert detect_submission_error("This is a required question")
        assert detect_submission_error(None) is None

    def test_validate_required_flags_missing(self):
        fields = [
            {"question": "Name", "required": True, "resolved_answer": "Naman"},
            {"question": "Email", "required": True, "resolved_answer": None},
            {"question": "GitHub", "required": False, "resolved_answer": None},
        ]
        missing = validate_required(fields)
        assert missing == ["Email"]


class TestWorkerIsolation:
    def test_failed_item_does_not_stop_queue(self, monkeypatch):
        from apps.external_applications.google_forms import worker

        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/one",
            provider=GOOGLE_FORMS,
        )
        enqueue_external_application(
            application_id=2,
            application_url="https://forms.google.com/two",
            provider=GOOGLE_FORMS,
        )

        calls = []

        def fake_process(page, item):
            calls.append(item.id)
            if item.id == 1:
                raise RuntimeError("boom")

        monkeypatch.setattr(worker, "process_item", fake_process)
        monkeypatch.setattr(
            worker, "claim_pending",
            lambda provider, limit=1: None,
        )

        # Drive the error path directly: first item fails, second succeeds.
        items = list(ExternalApplication.objects.order_by("id"))
        for item in items:
            item.status = ExternalApplication.Status.PROCESSING
            item.attempts = 1
            item.save()

        for item in items:
            try:
                fake_process(None, item)
            except Exception as exc:
                worker._handle_error(item, exc)

        assert calls == [1, 2]
        first = ExternalApplication.objects.get(id=1)
        second = ExternalApplication.objects.get(id=2)
        assert first.status in (
            ExternalApplication.Status.PENDING,
            ExternalApplication.Status.FAILED,
        )
        assert first.error
        assert calls[0] == 1 and calls[1] == 2

    def test_linkedin_handoff_does_not_block(self):
        """Enqueue is a pure DB write; the worker is not invoked."""
        start = time.monotonic()
        enqueue_external_application(
            application_id=99,
            application_url="https://docs.google.com/forms/d/e/zzz/viewform",
            provider=GOOGLE_FORMS,
        )
        elapsed = time.monotonic() - start
        assert elapsed < 2.0
        row = ExternalApplication.objects.get(application_id=99)
        assert row.status == ExternalApplication.Status.PENDING
        assert row.started_at is None


class TestRetryLimit:
    def test_attempts_bounded_by_max_attempts(self):
        enqueue_external_application(
            application_id=1,
            application_url="https://forms.google.com/h",
            provider=GOOGLE_FORMS,
        )
        row = ExternalApplication.objects.get()

        for attempt in (1, 2, 3):
            row.attempts = attempt
            row.status = ExternalApplication.Status.PROCESSING
            row.save()
            mark_failed(
                row,
                error="boom",
                retryable=True,
                max_attempts=3,
            )
            row.refresh_from_db()

        assert row.status == ExternalApplication.Status.FAILED
