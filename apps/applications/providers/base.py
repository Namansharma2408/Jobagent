"""Application provider contract.

A provider owns the authenticated browser work for one application
surface (LinkedIn Easy Apply, Greenhouse, a career page, ...). It must
never perform broad discovery searches.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class ApplicationUnknownOutcome(RuntimeError):
    """Raised when the submission outcome cannot be verified."""


@dataclass
class ApplicationOutcome:
    status: str  # ApplicationState value
    note: str = ""
    application_url: str = ""
    verified: bool = False


class ApplicationProvider(Protocol):
    name: str

    def revalidate(self, job) -> str:
        """Return 'valid' | 'expired' | 'changed' | 'auth_required' |
        'challenge' | 'unknown'."""
        ...

    def apply(self, job) -> ApplicationOutcome:
        ...
