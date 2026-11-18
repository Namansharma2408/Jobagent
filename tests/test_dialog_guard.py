from unittest.mock import MagicMock


def test_install_dialog_guard_registers_once():
    from apps.browser import manager

    page = MagicMock()
    page._jobagent_dialog_guard = False
    manager.install_dialog_guard(page)
    assert page.on.called
    assert page._jobagent_dialog_guard is True
    # second call does not register again
    calls_before = page.on.call_count
    manager.install_dialog_guard(page)
    assert page.on.call_count == calls_before


def test_install_dialog_guard_handles_registration_failure():
    from apps.browser import manager

    page = MagicMock()
    page.on.side_effect = RuntimeError("boom")
    # must not raise
    manager.install_dialog_guard(page)
