from __future__ import annotations

from .workflow_state import (
    ApplicationWorkflowState,
    StateTransition,
    ApplicationWorkflowHistory,
    WorkflowStateTracker,
    TERMINAL_STATES,
    SUCCESS_STATES,
    REVIEW_REQUIRED_STATES,
    FAILURE_STATES,
    SKIP_STATES,
)

from .form_fingerprint import (
    ControlDistribution,
    QuestionCategoryDistribution,
    FormFingerprint,
    compute_form_fingerprint,
)

from .adaptive_hints import (
    ScannerHints,
    ResolverHints,
    WorkflowHints,
    AdaptiveHints,
    create_adaptive_hints,
    build_scanner_hints,
    build_resolver_hints,
    build_workflow_hints,
)

# ApplicationIntelligence is imported lazily to avoid circular imports
# from .integration import ApplicationIntelligenceContext, ApplicationIntelligence, get_application_intelligence

__all__ = [
    "ApplicationWorkflowState",
    "StateTransition",
    "ApplicationWorkflowHistory",
    "WorkflowStateTracker",
    "TERMINAL_STATES",
    "SUCCESS_STATES",
    "REVIEW_REQUIRED_STATES",
    "FAILURE_STATES",
    "SKIP_STATES",
    "ControlDistribution",
    "QuestionCategoryDistribution",
    "FormFingerprint",
    "compute_form_fingerprint",
    "ScannerHints",
    "ResolverHints",
    "WorkflowHints",
    "AdaptiveHints",
    "create_adaptive_hints",
    "build_scanner_hints",
    "build_resolver_hints",
    "build_workflow_hints",
    # "ApplicationIntelligenceContext",
    # "ApplicationIntelligence",
    # "get_application_intelligence",
]