"""Deterministic application provider for tests and dry runs."""

from __future__ import annotations

from apps.applications.providers.base import (
    ApplicationOutcome,
    ApplicationUnknownOutcome,
)


class FakeApplicationProvider:
    name = "fake"

    def __init__(
        self,
        outcome: ApplicationOutcome | None = None,
        revalidate_result: str = "valid",
        unknown: bool = False,
    ) -> None:
        self.outcome = outcome or ApplicationOutcome(
            status="SUBMITTED", verified=True
        )
        self.revalidate_result = revalidate_result
        self.unknown = unknown
        self.applied: list = []

    def revalidate(self, job) -> str:
        return self.revalidate_result

    def apply(self, job) -> ApplicationOutcome:
        self.applied.append(job.id)
        if self.unknown:
            raise ApplicationUnknownOutcome("submit outcome unclear")
        return self.outcome
