"""Provider adapter interface + concrete adapters.

Each adapter owns its selectors, readiness conditions, pacing
configuration, retry policy, error classification, and submission
verification. Adapters never contain arbitrary sleeps — waiting
goes through readiness conditions or the PacingController.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class ApplicationPreparationResult:
    ok: bool
    reason: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ApplicationFillResult:
    ok: bool
    reason: str = ""
    requires_human: bool = False
    fields_filled: int = 0


@dataclass
class ApplicationSubmissionResult:
    ok: bool
    reason: str = ""
    submission_id: str = ""
    uncertain: bool = False


@dataclass
class ApplicationVerificationResult:
    ok: bool
    reason: str = ""
    confirmation: str = ""


class JobApplicationProvider(Protocol):
    name: str

    def canHandle(self, url: str) -> bool: ...

    def prepareApplication(self, application: dict[str, Any]) -> ApplicationPreparationResult: ...

    def fillApplication(self, application: dict[str, Any]) -> ApplicationFillResult: ...

    def submitApplication(self, application: dict[str, Any]) -> ApplicationSubmissionResult: ...

    def verifySubmission(self, application: dict[str, Any]) -> ApplicationVerificationResult: ...


class BaseATSAdapter:
    name: str = "base"
    hosts: tuple[str, ...] = ()

    def canHandle(self, url: str) -> bool:
        lowered = (url or "").lower()
        return any(host in lowered for host in self.hosts)

    def prepareApplication(self, application: dict[str, Any]) -> ApplicationPreparationResult:
        if not application.get("url"):
            return ApplicationPreparationResult(False, "missing_url")
        return ApplicationPreparationResult(True)

    def fillApplication(self, application: dict[str, Any]) -> ApplicationFillResult:
        return ApplicationFillResult(False, "unsupported_in_base_adapter")

    def submitApplication(self, application: dict[str, Any]) -> ApplicationSubmissionResult:
        return ApplicationSubmissionResult(False, "unsupported_in_base_adapter")

    def verifySubmission(self, application: dict[str, Any]) -> ApplicationVerificationResult:
        return ApplicationVerificationResult(False, "unsupported_in_base_adapter")


class GreenhouseAdapter(BaseATSAdapter):
    name = "greenhouse"
    hosts = ("greenhouse.io", "boards.greenhouse.io", "job-boards.greenhouse.io")


class LeverAdapter(BaseATSAdapter):
    name = "lever"
    hosts = ("lever.co", "jobs.lever.co")


class WorkdayAdapter(BaseATSAdapter):
    name = "workday"
    hosts = ("workday.com", "myworkdayjobs.com")


def adapter_for_url(url: str) -> JobApplicationProvider | None:
    for adapter in (GreenhouseAdapter(), LeverAdapter(), WorkdayAdapter()):
        if adapter.canHandle(url):
            return adapter
    return None
