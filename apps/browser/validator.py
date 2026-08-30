from __future__ import annotations

from .decision import Decision
from .state import PageState, WorkflowState

from .forms.validator import FormValidator


class ActionValidator:
    def validate(self, decision: Decision, state: PageState, auto_submit: bool) -> tuple[bool, str]:
        action = decision.action

        if state.has_security_challenge and action != "ask_user":
            return False, "Security challenge requires ASK_USER."

        if state.workflow == WorkflowState.JOB_DETAILS:
            if action == "click":
                valid_ids = {c.target_id for c in state.application_controls if c.enabled}
                if decision.target_id not in valid_ids:
                    return False, "JOB_DETAILS clicks are restricted to verified application controls."
            elif action not in {"scroll", "skip", "ask_user"}:
                return False, f"{action} is invalid on JOB_DETAILS."

        elif state.workflow == WorkflowState.APPLICATION_FORM:
            if action in {"fill", "select", "upload"}:
                valid_ids = {c.target_id for c in state.form_fields if c.enabled}
                if decision.target_id not in valid_ids:
                    return False, "Form action target is not a verified enabled form field."
            elif action == "click":
                valid_ids = {c.target_id for c in state.navigation_controls if c.enabled and c.kind == "navigation"}
                if decision.target_id not in valid_ids:
                    return False, "Form clicks are restricted to verified navigation controls."
            elif action not in {"scroll", "skip", "ask_user"}:
                return False, f"{action} is invalid on APPLICATION_FORM."

        elif state.workflow == WorkflowState.REVIEW:
            if action == "submit":
                if not auto_submit:
                    return False, "Automatic submission is disabled."
                if decision.target_id != state.final_submit_target_id or not state.final_submit_visible:
                    return False, "Final submit control was not verified in the current DOM."
            elif action != "ask_user":
                return False, f"{action} is invalid on REVIEW."

        if action == "done" and not state.confirmation_detected:
            return False, "DONE requires submission confirmation."

        return True, "Action validated."
