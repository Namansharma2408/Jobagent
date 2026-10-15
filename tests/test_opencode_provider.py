"""Tests for the OpenCode CLI provider (subprocess mocked; no CLI calls)."""

from __future__ import annotations

import subprocess
from types import SimpleNamespace
from pathlib import Path

from apps.llm.opencode_provider import (
    OpenCodeError,
    OpenCodeProvider,
    _strip_progress,
)
from apps.pacing.circuit_breaker import get_circuit_breaker
import pytest


@pytest.fixture(autouse=True)
def _reset_breaker():
    get_circuit_breaker("opencode").reset()
    yield
    get_circuit_breaker("opencode").reset()


def _provider(**kw):
    kw.setdefault("bin_path", "/bin/true")
    return OpenCodeProvider(**kw)


def test_strip_progress_removes_headers_and_ansi():
    raw = "\x1b[0m\n> build \u00b7 gpt-5.4-mini\nHello world\n"
    assert _strip_progress(raw) == "Hello world"


def test_classify_error_kinds():
    assert OpenCodeProvider.classify_error("Unauthorized - Invalid token") == "auth"
    assert OpenCodeProvider.classify_error("rate-limited upstream") == "rate_limit"
    assert OpenCodeProvider.classify_error("boom exploded") == "provider"


def test_generate_text_ok(monkeypatch):
    monkeypatch.setattr(
        "apps.llm.opencode_provider.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="> hdr\nDraft answer", stderr=""),
    )
    assert _provider().generate_text("Q?") == "Draft answer"


def test_generate_text_auth_no_retry(monkeypatch):
    calls: list = []

    def fake_run(*a, **k):
        calls.append(1)
        return SimpleNamespace(returncode=1, stdout="", stderr="Error: Unauthorized - Invalid token")

    monkeypatch.setattr("apps.llm.opencode_provider.subprocess.run", fake_run)
    try:
        _provider().generate_text("Q?")
        raise AssertionError("expected OpenCodeError")
    except OpenCodeError as exc:
        assert exc.kind == "auth"
    assert len(calls) == 1


def test_generate_text_empty_completion_malformed(monkeypatch):
    monkeypatch.setattr(
        "apps.llm.opencode_provider.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="> hdr\n   \n", stderr=""),
    )
    try:
        _provider().generate_text("Q?")
        raise AssertionError("expected OpenCodeError")
    except OpenCodeError as exc:
        assert exc.kind == "malformed"


def test_generate_text_empty_prompt_rejected():
    try:
        _provider().generate_text("   ")
        raise AssertionError("expected OpenCodeError")
    except OpenCodeError as exc:
        assert exc.kind == "malformed"


def test_generate_text_timeout_kind(monkeypatch):
    def fake_run(*a, **k):
        raise subprocess.TimeoutExpired(cmd="opencode", timeout=1)

    monkeypatch.setattr("apps.llm.opencode_provider.subprocess.run", fake_run)
    try:
        _provider().generate_text("Q?")
        raise AssertionError("expected OpenCodeError")
    except OpenCodeError as exc:
        assert exc.kind == "timeout"


def test_missing_binary_raises():
    try:
        OpenCodeProvider(bin_path="/nonexistent/opencode-xyz")
        raise AssertionError("expected RuntimeError")
    except RuntimeError as exc:
        assert "not found" in str(exc)


def test_runner_mentions_opencode_fallback():
    src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
    assert "check_opencode" in src
    assert "opencode/muse-spark" in src or "OPENCODE_MODEL" in src
    assert '"opencode"' in src  # --llm choice present
