from dataclasses import replace

from apps.browser import manager
from apps.core.config import settings


def test_proxy_config_disabled_by_default(monkeypatch):
    monkeypatch.setattr(
        manager,
        "settings",
        replace(
            settings,
            discovery_proxy_server="",
            discovery_proxy_username="",
            discovery_proxy_password="",
            application_proxy_server="",
            application_proxy_username="",
            application_proxy_password="",
        ),
    )
    assert manager.discovery_proxy().as_playwright() is None
    assert manager.application_proxy().as_playwright() is None


def test_proxy_config_keeps_roles_separate(monkeypatch):
    monkeypatch.setattr(
        manager,
        "settings",
        replace(
            settings,
            discovery_proxy_server="http://discovery-proxy",
            discovery_proxy_username="discovery-user",
            discovery_proxy_password="discovery-secret",
            application_proxy_server="http://application-proxy",
            application_proxy_username="application-user",
            application_proxy_password="application-secret",
        ),
    )
    assert manager.discovery_proxy().as_playwright() == {
        "server": "http://discovery-proxy",
        "username": "discovery-user",
        "password": "discovery-secret",
    }
    assert manager.application_proxy().as_playwright() == {
        "server": "http://application-proxy",
        "username": "application-user",
        "password": "application-secret",
    }
