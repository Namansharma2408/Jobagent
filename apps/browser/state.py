from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class WorkflowState(str, Enum):
    SEARCH = "search"
    JOB_DETAILS = "job_details"
    APPLICATION_FORM = "application_form"
    REVIEW = "review"
    SUBMITTED = "submitted"
    EXTERNAL_APPLICATION = "external_application"
    SECURITY_CHALLENGE = "security_challenge"
    UNKNOWN = "unknown"
    OTHER = "other"

@dataclass
class Candidate:
    target_id: str
    text: str
    role: str
    kind: str
    visible: bool
    enabled: bool
    required: bool = False

@dataclass
class Control:
    kind: str
    enabled: bool
    target_id: str
    text: str = ""

@dataclass
class NavigationControl:
    target_id: str
    text: str
    role: str
    kind: str
    visible: bool
    enabled: bool

@dataclass
class PageState:
    workflow: WorkflowState
    url: str = ""
    title: str = ""
    application_controls: list[Candidate] = field(default_factory=list)
    form_fields: list[Any] = field(default_factory=list)
    navigation_controls: list[Candidate] = field(default_factory=list)
    has_security_challenge: bool = False
    has_more_content: bool = False
    final_submit_visible: bool = False
    confirmation_detected: bool = False
    final_submit_target_id: str = ""
    has_easy_apply: bool = False
    has_external_apply: bool = False

# For tests that expect FormField in apps.browser.state
from apps.forms.models import FormField