"""Lever provider tests (mocked HTTP, no network)."""

from __future__ import annotations

import pytest
import requests

from apps.discovery.ats.lever import LeverProvider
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
        "id": "abc-1",
        "text": "Backend Engineer",
        "categories": {
            "location": "Bengaluru",
            "commitment": "Full-time",
            "team": "Engineering",
            "department": "R&D",
            "allLocations": ["Bengaluru", "Remote"],
        },
        "descriptionPlain": "Build APIs " * 30,
        "hostedUrl": "https://jobs.lever.co/acme/abc-1",
        "applyUrl": "https://jobs.lever.co/acme/abc-1/apply",
        "workplaceType": "hybrid",
        "salaryRange": {"currency": "USD", "min": 100000, "max": 150000},
    }
    base.update(over)
    return base


def _provider(script):
    session = _FakeSession(script)
    return LeverProvider(session=session, sleep=lambda s: None), session


def test_normal_posting():
    provider, _ = _provider([])
    job = provider.normalize_posting(_posting(), company="Acme", identifier="acme")
    assert job is not None
    assert job.provider == "lever"
    assert job.external_job_id == "abc-1"
    assert job.title == "Backend Engineer"
    assert job.employment_type == "Full-time"
    assert job.department == "R&D"
    assert job.team == "Engineering"
    assert job.workplace_type == "hybrid"
    assert job.job_url == "https://jobs.lever.co/acme/abc-1"
    assert job.application_url == "https://jobs.lever.co/acme/abc-1/apply"
    assert job.salary_min == 100000
    assert job.salary_max == 150000
    assert job.currency == "USD"
    assert "Bengaluru" in (job.location or "")


def test_categories_mapped():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(categories={"location": "Remote", "commitment": "Contract"}),
        company="Acme",
        identifier="acme",
    )
    assert job is not None
    assert job.location == "Remote"
    assert job.employment_type == "Contract"
    assert job.remote is True


def test_workplace_remote():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(workplaceType="remote", categories={"location": "Bengaluru"}),
        company="Acme",
        identifier="acme",
    )
    assert job is not None and job.remote is True


def test_salary_absent():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(salaryRange=None), company="Acme", identifier="acme"
    )
    assert job is not None
    assert job.salary_min is None and job.salary_max is None


def test_description_html_fallback():
    provider, _ = _provider([])
    job = provider.normalize_posting(
        _posting(descriptionPlain=None, description="<p>Hello</p>"),
        company="Acme",
        identifier="acme",
    )
    assert job is not None and job.description == "Hello"


def test_malformed_postings_skipped():
    provider, _ = _provider([_FakeResponse([
        _posting(id="a"),
        "nope",
        {"id": "", "text": "No id"},
        {"id": "b", "text": ""},
        _posting(id="c"),
    ])])
    jobs = provider.discover_jobs("Acme", "acme")
    assert sorted(j.external_job_id for j in jobs) == ["a", "c"]


def test_pagination():
    page1 = [_posting(id=f"p{i}") for i in range(100)]
    page2 = [_posting(id="last")]
    provider, session = _provider([_FakeResponse(page1), _FakeResponse(page2)])
    jobs = provider.discover_jobs("Acme", "acme")
    assert len(jobs) == 101
    assert session.calls[0]["params"]["skip"] == 0
    assert session.calls[1]["params"]["skip"] == 100


def test_duplicate_posting_stable_identity():
    provider, _ = _provider([])
    a = provider.normalize_posting(_posting(id="dup"), company="A", identifier="acme")
    b = provider.normalize_posting(_posting(id="dup"), company="A", identifier="acme")
    assert a is not None and b is not None
    assert a.external_job_id == b.external_job_id
    assert a.canonical_url == b.canonical_url


def test_http_404_tries_eu_then_raises():
    provider, session = _provider([
        _FakeResponse({}, status=404),
        _FakeResponse({}, status=404),
    ])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", "no-such-site")
    urls = [c["url"] for c in session.calls]
    assert urls[0].startswith("https://api.lever.co/")
    assert urls[1].startswith("https://api.eu.lever.co/")


def test_http_500_retried():
    provider, session = _provider([_FakeResponse({}, status=500)] * 4)
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")
    assert len(session.calls) > 1


def test_timeout_retryable():
    provider, _ = _provider([requests.Timeout("slow")] * 4)
    with pytest.raises(ATSTransientError):
        provider.discover_jobs("Acme", "acme")


def test_429_recovers():
    provider, _ = _provider([
        _FakeResponse({}, status=429, headers={"Retry-After": "0"}),
        _FakeResponse([_posting(id="a")]),
    ])
    jobs = provider.discover_jobs("Acme", "acme")
    assert len(jobs) == 1
    assert provider.metrics_snapshot["rate_limit_count"] == 1


def test_empty_identifier():
    provider, _ = _provider([])
    with pytest.raises(ATSConfigurationError):
        provider.discover_jobs("Acme", " ")
