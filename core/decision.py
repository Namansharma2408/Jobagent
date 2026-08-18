from __future__ import annotations

from dataclasses import dataclass

from .state import PageState, WorkflowState


@dataclass
class Decision:
    action: str
    target_id: str | None = None
    value: str | None = None
    reason: str = ""
    confidence: float = 1.0


def deterministic_decision(
    state: PageState,
) -> Decision | None:

    # ---------------------------------------------------------
    # SECURITY
    # ---------------------------------------------------------

    if state.has_security_challenge:
        return Decision(
            action="ask_user",
            reason="Security challenge detected.",
            confidence=1.0,
        )

    # ---------------------------------------------------------
    # SUCCESS
    # ---------------------------------------------------------

    if state.confirmation_detected:
        return Decision(
            action="done",
            reason="Application confirmation detected.",
            confidence=1.0,
        )

    # ---------------------------------------------------------
    # JOB DETAILS
    # ---------------------------------------------------------

    if state.workflow == WorkflowState.JOB_DETAILS:

        easy_apply_controls = [
            c
            for c in state.application_controls
            if c.kind == "easy_apply"
            and c.enabled
        ]

        external_apply_controls = [
            c
            for c in state.application_controls
            if c.kind == "external_apply"
            and c.enabled
        ]

        # Easy Apply always wins.
        if easy_apply_controls:

            control = easy_apply_controls[0]

            return Decision(
                action="click",
                target_id=control.target_id,
                reason=(
                    f"LinkedIn Easy Apply found: "
                    f"{control.text}"
                ),
                confidence=1.0,
            )

        # IMPORTANT:
        # External applications are deliberately disabled
        # for Phase 1.

        if external_apply_controls:

            return Decision(
                action="skip",
                reason=(
                    "External application detected; "
                    "Easy Apply-only mode."
                ),
                confidence=1.0,
            )

        # No application button yet.
        if state.has_more_content:

            return Decision(
                action="scroll",
                value="down",
                reason=(
                    "No Easy Apply control currently visible."
                ),
                confidence=0.95,
            )

        return Decision(
            action="skip",
            reason=(
                "No LinkedIn Easy Apply control found."
            ),
            confidence=1.0,
        )

    # ---------------------------------------------------------
    # APPLICATION FORM
    # ---------------------------------------------------------

    if state.workflow == WorkflowState.APPLICATION_FORM:

        # Deterministic form mapper / LLM handles this.
        return None

    # ---------------------------------------------------------
    # REVIEW
    # ---------------------------------------------------------

    if state.workflow == WorkflowState.REVIEW:

        if state.final_submit_visible:

            submit_control = next(
                (
                    c
                    for c in state.navigation_controls
                    if c.kind == "submit"
                    and c.enabled
                ),
                None,
            )

            if submit_control:

                return Decision(
                    action="submit",
                    target_id=submit_control.target_id,
                    reason=(
                        "Final LinkedIn submission "
                        "control verified."
                    ),
                    confidence=1.0,
                )

        return Decision(
            action="ask_user",
            reason=(
                "Review reached, but final submit "
                "control could not be verified."
            ),
            confidence=1.0,
        )

    # ---------------------------------------------------------
    # SUBMITTED
    # ---------------------------------------------------------

    if state.workflow == WorkflowState.SUBMITTED:

        return Decision(
            action="done",
            reason="Application confirmation detected.",
            confidence=1.0,
        )

    return None