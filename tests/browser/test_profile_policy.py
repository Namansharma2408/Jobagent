from __future__ import annotations

import pytest

from apps.browser import profile_policy as policy


@pytest.fixture(autouse=True)
def clear_profile_overrides(monkeypatch):
    for name in policy._FORBIDDEN_OVERRIDE_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("JOBAGENT_BROWSER_PROFILE_DIRECTORY", raising=False)


def test_profile_path_is_absolute_and_fixed(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    assert policy.profile_dir() == (tmp_path / "data" / "browser_profile").resolve()
    assert policy.profile_dir().is_absolute()


def test_default_chrome_directory_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    path = policy.profile_dir()
    path.mkdir(parents=True)
    monkeypatch.setattr(policy, "default_chrome_dirs", lambda: [path])
    with pytest.raises(policy.ForbiddenProfileError, match="default browser"):
        policy.assert_profile_launchable()


def test_missing_profile_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    with pytest.raises(policy.ProfileMissingError):
        policy.assert_profile_launchable()


def test_dangling_singleton_lock_is_treated_as_in_use(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    path = policy.profile_dir()
    path.mkdir(parents=True)
    (path / "SingletonLock").symlink_to("missing-target")
    assert policy.is_locked(path)
    with pytest.raises(policy.ProfileInUseError):
        policy.assert_profile_launchable()


def test_conflicting_profile_environment_override_is_rejected(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    monkeypatch.setenv("BROWSER_USER_DATA_DIR", "/tmp/elsewhere")
    with pytest.raises(policy.ForbiddenProfileError, match="BROWSER_USER_DATA_DIR"):
        policy.assert_no_env_override()


def test_same_path_environment_override_is_allowed(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_REPOSITORY_ROOT", tmp_path)
    monkeypatch.setenv("JOBAGENT_BROWSER_USER_DATA_DIR", str(policy.profile_dir()))
    monkeypatch.setenv("JOBAGENT_APPLICATION_PROFILE", str(policy.profile_dir()))
    monkeypatch.delenv("JOBAGENT_BROWSER_PROFILE_DIRECTORY", raising=False)
    policy.assert_no_env_override()
