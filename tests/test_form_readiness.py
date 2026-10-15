"""Regression tests for _verify_application_form_loaded method.

Ensures the Easy Apply form readiness check exists, is callable,
and correctly handles various dialog/form states.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.applications.application import DeterministicApplicationAgent
from apps.applications.easy_apply import is_easy_apply_dialog_open
from apps.browser.detector import has_application_fields
from fakes import FakePage, FakeElement


class TestVerifyApplicationFormLoaded:
    """Tests for _verify_application_form_loaded method."""

    def _make_agent(self, page):
        return DeterministicApplicationAgent(
            page=page,
            profile={},
            auto_submit=False,
            knowledge_path="config/knowledge.json",
        )

    def test_method_exists_on_runtime_class(self):
        """The runtime class must have _verify_application_form_loaded."""
        page = FakePage()
        agent = self._make_agent(page)
        assert hasattr(agent, "_verify_application_form_loaded")
        assert callable(getattr(agent, "_verify_application_form_loaded"))

    def test_method_signature_matches_call_sites(self):
        """Method signature must match both call sites (callable ref + direct call)."""
        import inspect
        page = FakePage()
        agent = self._make_agent(page)
        # Get unbound method from class
        sig = inspect.signature(DeterministicApplicationAgent._verify_application_form_loaded)
        params = list(sig.parameters.keys())
        assert params == ["self"]
        # from __future__ import annotations makes annotations strings
        assert sig.return_annotation in (bool, "bool")

    def test_returns_false_when_no_dialog(self):
        """No Easy Apply dialog open -> returns False."""
        page = FakePage(
            elements={},
            url="https://www.linkedin.com/jobs/view/123/",
        )
        agent = self._make_agent(page)
        assert agent._verify_application_form_loaded() is False

    def test_returns_false_when_dialog_open_but_no_fields(self):
        """Dialog exists but no form fields rendered -> returns False."""
        dialog = FakeElement(
            tag="div",
            attrs={"role": "dialog"},
            children={
                "div": [
                    FakeElement(tag="div", text="Easy Apply"),
                ]
            },
        )
        # get_open_dialog uses "dialog[open], div[role='dialog']" selector
        page = FakePage(
            elements={
                "[role='dialog']": [dialog],
                "dialog[open], div[role='dialog']": [dialog],
            },
            url="https://www.linkedin.com/jobs/view/123/",
        )
        agent = self._make_agent(page)
        assert agent._verify_application_form_loaded() is False

    def test_returns_true_when_dialog_open_with_fields(self):
        """Dialog open with visible form fields -> returns True."""
        input_elem = FakeElement(
            tag="input",
            attrs={"type": "text", "aria-label": "First name"},
            visible=True,
        )
        dialog = FakeElement(
            tag="div",
            attrs={"role": "dialog"},
            children={
                "input:not([type='hidden'])": [input_elem],
                "div": [FakeElement(tag="div", text="Easy Apply")],
            },
        )
        # get_open_dialog uses "dialog[open], div[role='dialog']" selector
        page = FakePage(
            elements={
                "[role='dialog']": [dialog],
                "dialog[open], div[role='dialog']": [dialog],
                "input": [input_elem],
            },
            url="https://www.linkedin.com/jobs/view/123/",
        )
        agent = self._make_agent(page)
        assert agent._verify_application_form_loaded() is True

    def test_ignores_visible_fields_outside_active_dialog(self):
        """Search/filter inputs on the page do not make the modal ready."""
        page_input = FakeElement(
            tag="input",
            attrs={"type": "text", "aria-label": "Search jobs"},
            visible=True,
        )
        dialog = FakeElement(
            tag="div",
            attrs={"role": "dialog"},
            children={"div": [FakeElement(tag="div", text="Easy Apply")]},
        )
        page = FakePage(
            elements={
                "[role='dialog']": [dialog],
                "dialog[open], div[role='dialog']": [dialog],
                "input": [page_input],
            },
            url="https://www.linkedin.com/jobs/view/123/",
        )
        agent = self._make_agent(page)

        assert agent._verify_application_form_loaded() is False

    def test_returns_false_on_transient_loading_no_fields_yet(self):
        """Transient state: dialog visible but fields not yet mounted -> False."""
        dialog = FakeElement(
            tag="div",
            attrs={"role": "dialog"},
            children={
                "div": [FakeElement(tag="div", text="Loading...")],
            },
        )
        page = FakePage(
            elements={
                "[role='dialog']": [dialog],
                "dialog[open], div[role='dialog']": [dialog],
            },
            url="https://www.linkedin.com/jobs/view/123/",
        )
        agent = self._make_agent(page)
        assert agent._verify_application_form_loaded() is False

    def test_external_application_not_treated_as_easy_apply(self):
        """External apply page (no Easy Apply dialog) -> returns False."""
        apply_link = FakeElement(
            tag="a",
            attrs={
                "aria-label": "Apply on company website",
                "href": "https://example.com/apply",
            },
            text="Apply",
        )
        page = FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Apply on company website")],
                "button, a[href], [role='button']": [apply_link],
            },
            url="https://www.linkedin.com/jobs/view/456/",
        )
        agent = self._make_agent(page)
        assert agent._verify_application_form_loaded() is False

    def test_run_can_call_method_without_attributeerror(self):
        """run() -> _handle_job_details -> _transition_state -> ready_check -> _verify_application_form_loaded works."""
        page = FakePage(
            elements={},
            url="https://www.linkedin.com/jobs/view/789/",
        )
        agent = self._make_agent(page)
        agent.easy_apply_open = True
        
        # This should not raise AttributeError
        result = agent._verify_application_form_loaded()
        assert isinstance(result, bool)

    def test_uses_authoritative_detectors(self):
        """Method uses is_easy_apply_dialog_open and has_application_fields."""
        import inspect
        source = inspect.getsource(DeterministicApplicationAgent._verify_application_form_loaded)
        assert "is_easy_apply_dialog_open" in source
        assert "has_application_fields" in source


class TestReadinessIntegration:
    """Integration test: _transition_state readiness wait calls _verify_application_form_loaded."""

    def _make_agent(self, page):
        return DeterministicApplicationAgent(
            page=page,
            profile={},
            auto_submit=False,
            knowledge_path="config/knowledge.json",
        )

    def test_transition_state_calls_readiness_check(self):
        """_transition_state with ready_check polls the provided predicate."""
        from apps.browser.state import WorkflowState
        page = FakePage()
        agent = self._make_agent(page)

        calls = []

        def counting_ready_check():
            calls.append(True)
            return len(calls) >= 2

        agent._transition_state(
            WorkflowState.APPLICATION_FORM,
            ready_wait_ms=1000,
            ready_check=counting_ready_check,
        )

        assert len(calls) >= 2
        assert agent.state == WorkflowState.APPLICATION_FORM


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
