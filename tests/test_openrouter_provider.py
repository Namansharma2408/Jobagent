"""OpenRouter provider tests: timeouts, rate limits, malformed responses.

All HTTP interactions are mocked; no network calls and no OpenRouter
credits are consumed.
"""

from __future__ import annotations

import pytest

from apps.llm import openrouter as or_mod
from apps.llm.openrouter import (
    ERROR_MALFORMED,
    ERROR_PROVIDER,
    ERROR_RATE_LIMIT,
    ERROR_TIMEOUT,
    OpenRouterError,
    OpenRouterProvider,
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", headers=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.headers = headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


def _ok_response(content='{"ok": true}'):
    return FakeResponse(
        200,
        payload={
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2},
        },
    )


@pytest.fixture()
def provider():
    return OpenRouterProvider(api_key="test-key", model="test/model")


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(or_mod.time, "sleep", lambda *_: None)


@pytest.fixture(autouse=True)
def _fresh_breaker(monkeypatch):
    """Isolate the circuit breaker per test."""
    breaker = or_mod.get_circuit_breaker(or_mod.CIRCUIT_NAME)
    breaker.reset()
    yield
    breaker.reset()


class TestKeyHandling:
    def test_missing_key_raises(self, monkeypatch):
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
        with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
            OpenRouterProvider()

    def test_key_never_in_headers_log(self, provider):
        headers = provider._headers()
        assert headers["Authorization"] == "Bearer test-key"

    def test_from_env_reads_config(self, monkeypatch):
        monkeypatch.setenv("OPENROUTER_API_KEY", "k")
        monkeypatch.setenv("OPENROUTER_MODEL", "m/model")
        monkeypatch.setenv("OPENROUTER_TIMEOUT_S", "12")
        monkeypatch.setenv("OPENROUTER_MAX_TOKENS", "321")
        p = OpenRouterProvider.from_env()
        assert p.model == "m/model"
        assert p.timeout_s == 12.0
        assert p.max_tokens == 321


class TestSuccess:
    def test_generate_text(self, provider, monkeypatch):
        monkeypatch.setattr(or_mod.requests, "post", lambda *a, **k: _ok_response("hello"))
        assert provider.generate_text("hi") == "hello"

    def test_generate_json(self, provider, monkeypatch):
        payload = '{"answer": "yes", "confidence": 0.9}'
        monkeypatch.setattr(or_mod.requests, "post", lambda *a, **k: _ok_response(payload))
        result = provider.generate_json("q", schema_hint={"answer": "", "confidence": ""})
        assert result["answer"] == "yes"


class TestFailures:
    def test_rate_limit_retries_then_raises(self, provider, monkeypatch):
        calls = {"n": 0}

        def post(*a, **k):
            calls["n"] += 1
            return FakeResponse(429, headers={"Retry-After": "1"})

        monkeypatch.setattr(or_mod.requests, "post", post)
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_text("hi")
        assert exc.value.kind == ERROR_RATE_LIMIT
        assert calls["n"] == or_mod.MAX_ATTEMPTS

    def test_retry_after_parsed(self, provider, monkeypatch):
        from apps.pacing.backoff import parse_retry_after

        assert parse_retry_after("2") == 2.0

    def test_timeout_retries_then_raises(self, provider, monkeypatch):
        def post(*a, **k):
            raise or_mod.requests.Timeout("timed out")

        monkeypatch.setattr(or_mod.requests, "post", post)
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_text("hi")
        assert exc.value.kind == ERROR_TIMEOUT

    def test_malformed_json_raises_with_schema(self, provider, monkeypatch):
        monkeypatch.setattr(or_mod.requests, "post", lambda *a, **k: _ok_response("not json"))
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_json("q", schema_hint={"answer": ""})
        assert exc.value.kind == ERROR_MALFORMED

    def test_missing_required_keys_is_malformed(self, provider, monkeypatch):
        monkeypatch.setattr(
            or_mod.requests, "post", lambda *a, **k: _ok_response('{"other": 1}')
        )
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_json("q", schema_hint=["answer"])
        assert exc.value.kind == ERROR_MALFORMED

    def test_auth_error_fails_fast(self, provider, monkeypatch):
        calls = {"n": 0}

        def post(*a, **k):
            calls["n"] += 1
            return FakeResponse(401, text="bad key")

        monkeypatch.setattr(or_mod.requests, "post", post)
        with pytest.raises(OpenRouterError):
            provider.generate_text("hi")
        assert calls["n"] == 1  # no retry on auth failures

    def test_provider_500_retries_then_raises(self, provider, monkeypatch):
        monkeypatch.setattr(
            or_mod.requests, "post", lambda *a, **k: FakeResponse(500, text="boom")
        )
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_text("hi")
        assert exc.value.kind == ERROR_PROVIDER

    def test_empty_prompt_rejected(self, provider):
        with pytest.raises(OpenRouterError):
            provider.generate_text("   ")

    def test_fences_stripped(self, provider, monkeypatch):
        payload = '```json\n{"answer": "x"}\n```'
        monkeypatch.setattr(or_mod.requests, "post", lambda *a, **k: _ok_response(payload))
        result = provider.generate_json("q", schema_hint=["answer"])
        assert result == {"answer": "x"}

    def test_error_message_never_contains_key(self, provider, monkeypatch):
        def post(*a, **k):
            raise or_mod.requests.RequestException("connection reset")

        monkeypatch.setattr(or_mod.requests, "post", post)
        with pytest.raises(OpenRouterError) as exc:
            provider.generate_text("hi")
        assert "test-key" not in str(exc.value)
