"""Ashby provider tests (mocked HTTP, no network)."""

from __future__ import annotations

import pytest
import requests

from apps.discovery.ats.ashby import AshbyProvider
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
    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture(autouse=True)
def _isolate_pacing(monkeypatch):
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
        "id": "job-1",
        "title": "Backend Engineer",
        "location": "Bengaluru, India",
        "secondaryLocations": [],
        "department": "Engineering",
        "team": "Platform",
        "employmentType": "FullTime",
        "isListed": True,
        "isRemote": False,
        "workplaceType": "Onsite",
        "descriptionPlain": "Build things " * 30,
        "descriptionHtml": "<p>Build things</p>",
        "publishedAt": "2026-02-01T00:00:00Z",
        "jobUrl": "https://jobs.ashbyhq.com/acme/job-1",
        "applyUrl": "https://jobs.ashbyhq.com/acme/job-1/application",
    }
    base.update(over)
    return base


def _provider(script):
    session = _FakeSession(script)
    return AshbyProvider(session=session, sleep=lambda s: None), session


def test_standard_posting():
    provider, _ = _provider([])
    job = provider.normalize_posting(_posting(), company="Acme", identifier="acme")
    assert job is not None
    assert job.provider == "ashby"
    assert job.external_job_id == "job-1"
    assert job.title == "Backend Engineer"
    assert job.location == "Bengaluru, India"
    assert job.employment_type == "FullTime"
    assert job.department == "Engineering"
    assert job.team == "Platform"
    assert job.workplace_type == "Onsite"
    assert job.job_url == "https://jobs.ashbyhq.com/acme/job-1"
    assert job.application_url == "https://jobs.ashbyhq.com/acme/job-1/application"
    assert job.published_at == "2026-02-01T00:00:00Z"
    assert job.remote is False


def test_remote_posting():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(isRemote=True, location="Remote", workplaceType="Remote"),
        company="Acme",
        identifier="acme",
    )
    assert job is not None and job.remote is True
    assert job.workplace_type == "Remote"


def test_secondary_locations():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(
            location="New York",
            secondaryLocations=[{"location": "Remote"}, {"location": "Boston"}],
        ),
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert "New York" in (job.location or "")
    assert "Remote" in (job.location or "")
    assert "Boston" in (job.location or "")


def test_compensation_summary_components():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(
            **{
                "summaryComponents": [
                    {
                        "compensationType": "Salary",
                        "interval": "1 YEAR",
                        "currencyCode": "USD",
                        "minValue": 81000,
                        "maxValue": 87000,
                    },
                    {
                        "compensationType": "EquityPercentage",
                        "minValue": 0.5,
                        "maxValue": 1.75,
                    },
                ]
            }
        ),
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert job.salary_min == 81000
    assert job.salary_max == 87000
    assert job.currency == "USD"


def test_compensation_nested_tiers():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(
            **{
                "compensation": {
                    "compensationTiers": [
                        {
                            "components": [
                                {
                                    "compensationType": "Salary",
                                    "currencyCode": "INR",
                                    "minValue": 2_000_000,
                                    "maxValue": 3_000_000,
                                }
                            ]
                        }
                    ]
                }
            }
        ),
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert job.salary_min == 2_000_000
    assert job.currency == "INR"


def test_compensation_absent():
    provider, _ = _provider([])
    job = provider.normalize_posting(_posting(), company="Acme", identifier="acme")
    assert job is not None
    assert job.salary_min is None and job.salary_max is None


def test_unlisted_jobs_skipped_in_bulk():
    provider, _ = _provider(
        [_FakeResponse({"jobs": [
            _posting(id="listed", isListed=True),
            _posting(id="hidden", isListed=False),
        ]})]
    )
    jobs = provider.discover_jobs("Acme", "acme")
    assert [j.external_job_id for j in jobs] == ["listed"]


def test_missing_optional_fields():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        {"id": "x", "title": "QA Engineer"}, company="Acme", identifier="acme"
    )
    assert job is not None
    assert job.location is None
    assert job.employment_type is None
    assert job.job_url.endswith("/x")


def test_malformed_postings_skipped():
    provider, _ = _provider(
        [_FakeResponse({"jobs": [
            _posting(id="a"),
            "nope",
            {"id": "", "title": "No id"},
            {"id": "b", "title": ""},
            _posting(id="c"),
        ]})]
    )
    jobs = provider.discover_jobs("Acme", "acme")
    assert sorted(j.external_job_id for j in jobs) == ["a", "c"]


def test_malformed_response_shape():
    provider, _ = _provider([_FakeResponse({"nope": 1})])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "acme")


def test_duplicate_stable_identity():
    provider, _ = _provider([])
    a = provider.normalize_posting(_posting(id="dup"), company="A", identifier="acme")
    b = provider.normalize_posting(_posting(id="dup"), company="A", identifier="acme")
    assert a is not None and b is not None
    assert a.external_job_id == b.external_job_id
    assert a.canonical_url == b.canonical_url


def test_http_404_invalid_board():
    provider, _ = _provider([_FakeResponse({}, status=404)])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "no-such-board")


def test_http_500_retried():
    provider, _ = _provider([_FakeResponse({}, status=500)] * 4)
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")
    assert provider.metrics_snapshot["retry_count"] >= 1


def test_timeout_retryable():
    provider, _ = _provider([requests.Timeout("slow")] * 4)
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")


def test_429_recovers():
    provider, _ = _provider([
        _FakeResponse({}, status=429, headers={"Retry-After": "0"}),
        _FakeResponse({"jobs": [_posting(id="a")]}),
    ])
    jobs = provider.discover_jobs("Acme", "acme")
    assert len(jobs) == 1
    assert provider.metrics_snapshot["rate_limit_count"] == 1
