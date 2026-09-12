from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any
from threading import Lock

from apps.core.logging import get_logger


@dataclass
class QueueHealthSnapshot:
    """Snapshot of queue health at a point in time."""
    timestamp: float
    queued: int = 0
    started: int = 0
    completed: int = 0
    failed: int = 0
    skipped: int = 0
    needs_review: int = 0
    submission_uncertain: int = 0
    security_challenge: int = 0
    auth_required: int = 0
    
    @property
    def total_processed(self) -> int:
        return (self.completed + self.failed + self.skipped + 
                self.needs_review + self.submission_uncertain + 
                self.security_challenge + self.auth_required)
    
    @property
    def success_rate(self) -> float:
        total = self.total_processed
        if total == 0:
            return 0.0
        return self.completed / total
    
    @property
    def failure_rate(self) -> float:
        total = self.total_processed
        if total == 0:
            return 0.0
        return (self.failed + self.security_challenge + self.auth_required) / total


@dataclass
class QueueHealthTracker:
    """Tracks queue health metrics across a run."""
    
    _lock: Lock = field(default_factory=Lock, repr=False)
    _queued: int = 0
    _started: int = 0
    _completed: int = 0
    _failed: int = 0
    _skipped: int = 0
    _needs_review: int = 0
    _submission_uncertain: int = 0
    _security_challenge: int = 0
    _auth_required: int = 0
    _start_time: float = field(default_factory=time.time)
    _last_update: float = field(default_factory=time.time)
    _history: list[QueueHealthSnapshot] = field(default_factory=list)
    _max_history: int = 1000
    
    def mark_queued(self, count: int = 1) -> None:
        with self._lock:
            self._queued += count
            self._last_update = time.time()
    
    def mark_started(self, count: int = 1) -> None:
        with self._lock:
            self._started += count
            self._last_update = time.time()
    
    def mark_completed(self, count: int = 1) -> None:
        with self._lock:
            self._completed += count
            self._last_update = time.time()
    
    def mark_failed(self, count: int = 1) -> None:
        with self._lock:
            self._failed += count
            self._last_update = time.time()
    
    def mark_skipped(self, count: int = 1) -> None:
        with self._lock:
            self._skipped += count
            self._last_update = time.time()
    
    def mark_needs_review(self, count: int = 1) -> None:
        with self._lock:
            self._needs_review += count
            self._last_update = time.time()
    
    def mark_submission_uncertain(self, count: int = 1) -> None:
        with self._lock:
            self._submission_uncertain += count
            self._last_update = time.time()
    
    def mark_security_challenge(self, count: int = 1) -> None:
        with self._lock:
            self._security_challenge += count
            self._last_update = time.time()
    
    def mark_auth_required(self, count: int = 1) -> None:
        with self._lock:
            self._auth_required += count
            self._last_update = time.time()
    
    def record_result(self, status: str) -> None:
        """Record a result based on status string."""
        status = status.lower()
        if status in ("applied", "external_application"):
            self.mark_completed()
        elif status in ("failed", "error"):
            self.mark_failed()
        elif status in ("skipped", "skipped_external", "rejected_non_remote", "unavailable"):
            self.mark_skipped()
        elif status in ("needs_review", "ready_to_submit"):
            self.mark_needs_review()
        elif status in ("submission_uncertain",):
            self.mark_submission_uncertain()
        elif status in ("security_challenge",):
            self.mark_security_challenge()
        elif status in ("auth_required",):
            self.mark_auth_required()
        else:
            # Unknown status - count as failed for safety
            self.mark_failed()
    
    def get_snapshot(self) -> QueueHealthSnapshot:
        with self._lock:
            snapshot = QueueHealthSnapshot(
                timestamp=time.time(),
                queued=self._queued,
                started=self._started,
                completed=self._completed,
                failed=self._failed,
                skipped=self._skipped,
                needs_review=self._needs_review,
                submission_uncertain=self._submission_uncertain,
                security_challenge=self._security_challenge,
                auth_required=self._auth_required,
            )
            self._history.append(snapshot)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]
            return snapshot
    
    def get_history(self) -> list[QueueHealthSnapshot]:
        with self._lock:
            return list(self._history)
    
    def get_summary(self) -> dict[str, Any]:
        with self._lock:
            elapsed = time.time() - self._start_time
            snapshot = QueueHealthSnapshot(
                timestamp=time.time(),
                queued=self._queued,
                started=self._started,
                completed=self._completed,
                failed=self._failed,
                skipped=self._skipped,
                needs_review=self._needs_review,
                submission_uncertain=self._submission_uncertain,
                security_challenge=self._security_challenge,
                auth_required=self._auth_required,
            )
            return {
                "elapsed_seconds": elapsed,
                "queued": self._queued,
                "started": self._started,
                "completed": self._completed,
                "failed": self._failed,
                "skipped": self._skipped,
                "needs_review": self._needs_review,
                "submission_uncertain": self._submission_uncertain,
                "security_challenge": self._security_challenge,
                "auth_required": self._auth_required,
                "total_processed": snapshot.total_processed,
                "success_rate": snapshot.success_rate,
                "failure_rate": snapshot.failure_rate,
                "throughput_per_minute": (snapshot.total_processed / elapsed * 60) if elapsed > 0 else 0,
            }
    
    def is_starved(self, threshold_seconds: float = 60.0) -> bool:
        """Check if queue appears starved (no new items processed recently)."""
        with self._lock:
            return (time.time() - self._last_update) > threshold_seconds
    
    def detect_stuck_items(self, max_age_seconds: float = 300.0) -> int:
        """Detect potentially stuck items based on queue age."""
        # This is a simplified check - in practice would track individual item ages
        with self._lock:
            pending = self._queued - self._started
            if pending > 0 and (time.time() - self._start_time) > max_age_seconds:
                return pending
            return 0
    
    def reset(self) -> None:
        with self._lock:
            self._queued = 0
            self._started = 0
            self._completed = 0
            self._failed = 0
            self._skipped = 0
            self._needs_review = 0
            self._submission_uncertain = 0
            self._security_challenge = 0
            self._auth_required = 0
            self._start_time = time.time()
            self._last_update = time.time()
            self._history.clear()


# Global queue health tracker
_global_queue_tracker: QueueHealthTracker | None = None


def get_queue_health_tracker() -> QueueHealthTracker:
    global _global_queue_tracker
    if _global_queue_tracker is None:
        _global_queue_tracker = QueueHealthTracker()
    return _global_queue_tracker


def reset_queue_health_tracker() -> None:
    global _global_queue_tracker
    if _global_queue_tracker is not None:
        _global_queue_tracker.reset()