"""Greenhouse provider tests (mocked HTTP, no network)."""

from __future__ import annotations

import pytest
import requests

from apps.discovery.ats.greenhouse import GreenhouseProvider
from apps.discovery.ats.types import (
    ATSConfigurationError,
    ATSTransientError,
)


class _FakeResponse:
    def __init__(self, payload=None, status=200, headers=None, json_error=False):
        self._payload = payload
        self.status_code = status
        self.headers = headers or {}
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("bad json")
        return self._payload


class _FakeSession:
    """Minimal requests.Session stub: script of responses / exceptions."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.headers = {}

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture(autouse=True)
def _isolate_pacing(monkeypatch):
    """Keep ATS unit tests fast and independent.

    - Stub the token-bucket wait (real buckets would sleep for seconds
      across sequential tests).
    - Reset the global circuit breakers so one test's failures never
      trip the next test's provider.
    """
    from apps.discovery.ats.base import ATSProvider

    monkeypatch.setattr(ATSProvider, "_wait_for_slot", lambda self: None)
    from apps.pacing.circuit_breaker import get_circuit_breaker

    for _name in ("greenhouse", "lever", "ashby"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass
    yield
    for _name in ("greenhouse", "lever", "ashby"):
        try:
            get_circuit_breaker(_name).reset()
        except Exception:
            pass


def _posting(**over):
    base = {
        "id": 123,
        "title": "Backend Engineer",
        "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
        "location": {"name": "Bengaluru, India"},
        "updated_at": "2026-01-02T10:00:00Z",
        "content": "<p>Build APIs</p>",
        "departments": [{"id": 1, "name": "Engineering"}],
        "offices": [
            {"id": 9, "name": "Bengaluru", "location": "Bengaluru, India"}
        ],
    }
    base.update(over)
    return base


def _provider(script, **kw):
    session = _FakeSession(script)
    provider = GreenhouseProvider(session=session, sleep=lambda s: None, **kw)
    return provider, session


def test_normal_posting():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(), company="Acme", identifier="acme"
    )
    assert job is not None
    assert job.provider == "greenhouse"
    assert job.external_job_id == "123"
    assert job.title == "Backend Engineer"
    assert job.company == "Acme"
    assert job.description == "Build APIs"
    assert "Bengaluru" in (job.location or "")
    assert job.job_url == "https://boards.greenhouse.io/acme/jobs/123"
    assert job.apply_url if hasattr(job, "apply_url") else True
    assert job.application_url == "https://boards.greenhouse.io/acme/jobs/123"
    assert job.department == "Engineering"
    assert job.board_token == "acme"
    assert job.source_metadata["provider_job_id"] == "123"


def test_missing_optional_fields():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        {"id": 7, "title": "QA Engineer"},
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert job.location is None
    assert job.description is None
    assert job.salary_min is None
    assert job.department is None
    assert job.job_url.endswith("/7")


def test_multiple_locations_joined():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(
            location={"name": "New York, NY"},
            offices=[
                {"name": "New York", "location": "New York, NY"},
                {"name": "Remote", "location": "Remote"},
            ],
        ),
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert "New York" in (job.location or "")
    assert "Remote" in (job.location or "")
    assert job.remote is True


def test_remote_detection():
    provider, _ = _provider([])
    remote = provider.normalize_posting(
        _posting(location={"name": "Remote - India"}),
        company="Acme",
        identifier="acme",
    )
    assert remote is not None and remote.remote is True
    onsite = provider.normalize_posting(
        _posting(location={"name": "Bengaluru, India"}),
        company="Acme",
        identifier="acme",
    )
    assert onsite is not None and onsite.remote is False


def test_compensation_present_and_absent():
    provider, _ = _provider([])
    paid = provider.normalize_posting(
        _posting(
            pay_input_ranges=[
                {
                    "min_cents": 5_000_000,
                    "max_cents": 7_500_000,
                    "currency_type": "USD",
                }
            ]
        ),
        company="Acme",
        identifier="acme",
    )
    assert paid is not None
    assert paid.salary_min == 50_000.0
    assert paid.salary_max == 75_000.0
    assert paid.currency == "USD"

    unpaid = provider.normalize_posting(
        _posting(), company="Acme", identifier="acme"
    )
    assert unpaid is not None
    assert unpaid.salary_min is None
    assert unpaid.salary_max is None


def test_malformed_postings_skipped_not_crash():
    provider, session = _provider(
        [_FakeResponse({"jobs": [
            _posting(id=1),
            "not-a-dict",
            {"id": None, "title": "No id"},
            {"id": 3, "title": ""},
            _posting(id=4, title="Good"),
        ], "meta": {"total": 5}})]
    )
    jobs = provider.discover_jobs("Acme", "acme")
    ids = sorted(j.external_job_id for j in jobs)
    assert ids == ["1", "4"]


def test_malformed_response_shape():
    provider, _ = _provider([_FakeResponse({"nope": []})])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "acme")


def test_malformed_json_retryable():
    provider, _ = _provider([_FakeResponse(json_error=True)])
    # single scripted response then exhaustion: fetch_with_retry retries
    # transient errors up to max_attempts; with one scripted failure the
    # session runs out -> ConnectionError style exhaustion surfaces.
    # Instead assert the HTTP layer maps bad JSON to transient:
    from apps.discovery.ats.http import get_json

    session = _FakeSession([_FakeResponse(json_error=True)])
    with pytest.raises(ATSTransientError):
        get_json(session, "https://x", provider="greenhouse")


def test_single_page_returns_all_jobs():
    # Greenhouse has no pagination: one response holds every posting.
    provider, session = _provider(
        [_FakeResponse({"jobs": [_posting(id=1), _posting(id=2)], "meta": {"total": 2}})]
    )
    jobs = provider.discover_jobs("Acme", "acme")
    assert len(jobs) == 2
    assert session.calls[0]["params"] == {"content": "true"}


def test_duplicate_posting_stable_identity():
    provider, _ = _provider([])
    a = provider.normalize_posting(_posting(id=9), company="Acme", identifier="acme")
    b = provider.normalize_posting(_posting(id=9), company="Acme", identifier="acme")
    assert a is not None and b is not None
    assert a.external_job_id == b.external_job_id == "9"
    assert a.canonical_url == b.canonical_url


def test_http_404_invalid_board():
    provider, _ = _provider([_FakeResponse({"x": 1}, status=404)])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "no-such-board")


def test_empty_identifier_rejected():
    provider, _ = _provider([])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "  ")


def test_http_500_retried_then_raises():
    provider, _ = _provider(
        [_FakeResponse({}, status=500)] * 5,
    )
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")
    # retried more than once (provider retry policy)
    assert len(provider._session.calls) > 1
    assert provider.metrics_snapshot["retry_count"] >= 1


def test_timeout_is_retryable():
    provider, _ = _provider(
        [requests.Timeout("slow")] * 5,
    )
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")
    assert provider.metrics_snapshot["request_failures"] >= 1


def test_429_eventually_recovers():
    provider, session = _provider(
        [
            _FakeResponse({}, status=429, headers={"Retry-After": "0"}),
            _FakeResponse({"jobs": [_posting(id=1)], "meta": {"total": 1}}),
        ]
    )
    jobs = provider.discover_jobs("Acme", "acme")
    assert len(jobs) == 1
    assert provider.metrics_snapshot["rate_limit_count"] == 1
