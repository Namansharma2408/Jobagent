from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .store import FactProvenance, FactSource


@dataclass
class FactChangeRecord:
    fact_key: str
    old_value: Any
    new_value: Any
    old_source: FactSource
    new_source: FactSource
    changed_at: str
    changed_by: str
    reason: str


class ProvenanceTracker:
    """
    Tracks changes to facts for audit trail and debugging.
    """

    def __init__(self) -> None:
        self._changes: list[FactChangeRecord] = []

    def record_change(
        self,
        fact_key: str,
        old_value: Any,
        new_value: Any,
        old_source: FactSource,
        new_source: FactSource,
        changed_by: str = "system",
        reason: str = "",
    ) -> None:
        import time
        record = FactChangeRecord(
            fact_key=fact_key,
            old_value=old_value,
            new_value=new_value,
            old_source=old_source,
            new_source=new_source,
            changed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            changed_by=changed_by,
            reason=reason,
        )
        self._changes.append(record)

    def get_history(self, fact_key: str) -> list[FactChangeRecord]:
        return [c for c in self._changes if c.fact_key == fact_key]

    def get_all_changes(self) -> list[FactChangeRecord]:
        return list(self._changes)


_global_tracker: ProvenanceTracker | None = None


def get_provenance_tracker() -> ProvenanceTracker:
    global _global_tracker
    if _global_tracker is None:
        _global_tracker = ProvenanceTracker()
    return _global_tracker