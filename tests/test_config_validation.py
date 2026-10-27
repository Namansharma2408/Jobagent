"""Focused tests for strict environment parsing in apps.core.config."""

import pytest

from apps.core.config import Settings, _env_bool, _env_float, _env_int


def test_env_bool_accepts_explicit_true_and_false(monkeypatch):
    monkeypatch.setenv("TEST_FLAG", "yes")
    assert _env_bool("TEST_FLAG", False) is True
    monkeypatch.setenv("TEST_FLAG", "OFF")
    assert _env_bool("TEST_FLAG", True) is False


def test_env_bool_rejects_typo(monkeypatch):
    monkeypatch.setenv("TEST_FLAG", "treu")
    with pytest.raises(ValueError, match="TEST_FLAG"):
        _env_bool("TEST_FLAG", False)


def test_env_int_has_actionable_error(monkeypatch):
    monkeypatch.setenv("TEST_COUNT", "many")
    with pytest.raises(ValueError, match="TEST_COUNT"):
        _env_int("TEST_COUNT", 2, minimum=1)


def test_env_float_rejects_nan(monkeypatch):
    monkeypatch.setenv("TEST_TIMEOUT", "nan")
    with pytest.raises(ValueError, match="finite"):
        _env_float("TEST_TIMEOUT", 5.0, minimum=0.1)


def test_auto_submit_and_indeed_modes_default_off(monkeypatch):
    for name in (
        "AUTO_SUBMIT_ENABLED",
        "JOBAGENT_INDEED_AUTHORIZED_BROWSER",
        "JOBAGENT_INDEED_AUTHORIZED_APPLY",
    ):
        monkeypatch.delenv(name, raising=False)
    configured = Settings()
    assert configured.auto_submit_enabled is False
    assert configured.indeed_authorized_browser is False
    assert configured.indeed_authorized_apply is False
