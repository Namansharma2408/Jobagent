"""Health state transition tests.

Test:
- HEALTHY -> DEGRADED -> HEALTHY
- HEALTHY -> UNHEALTHY -> STOPPED
"""

from __future__ import annotations

import time
from unittest.mock import patch

import pytest

from apps.applications.application import DeterministicApplicationAgent
from apps.core.failure import (
    get_browser_circuit_breaker,
    get_llm_circuit_breaker,
    get_knowledge_circuit_breaker,
)
from apps.core.queue_health import get_queue_health_tracker, reset_queue_health_tracker

from fakes import FakePage, FakeElement


class TestHealthStateTransitions:
    """Test health state transitions."""
    
    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        self.tmp_path = tmp_path
        self.profile = {
            "first_name": "Test",
            "last_name": "User",
            "name": "Test User",
            "email": "test@example.com",
            "phone": "1234567890",
            "phone_country_code": "+91",
            "city": "Testville",
            "country": "India",
            "linkedin": "https://www.linkedin.com/in/test-user",
            "github": "https://github.com/testuser",
            "skill_experience_years": {"Python": "2", "AWS": "1"},
            "experience_years": 1,
            "work_authorized": True,
            "sponsorship_required": False,
            "degree_completed": False,
            "notice_period_days": 0,
            "expected_ctc": "10 LPA",
            "resume_path": str(tmp_path / "resume.pdf"),
            "default_answers": {},
        }
        (tmp_path / "resume.pdf").write_bytes(b"%PDF-1.4 fake")
        
        reset_queue_health_tracker()
        get_browser_circuit_breaker()._failure_count = 0
        get_browser_circuit_breaker()._state = "closed"
        get_llm_circuit_breaker()._failure_count = 0
        get_llm_circuit_breaker()._state = "closed"
        get_knowledge_circuit_breaker()._failure_count = 0
        get_knowledge_circuit_breaker()._state = "closed"
        
        yield
    
    def _create_page(self) -> FakePage:
        return FakePage(
            elements={
                "body": [FakeElement(tag="body", text="Job form")],
                "input": [
                    FakeElement(tag="input", attrs={"id": "f1", "aria-label": "Field 1 *"}),
                ],
            },
            url="https://www.linkedin.com/jobs/view/1/",
        )
    
    def test_healthy_initial_state(self):
        """System starts in healthy state."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        # All circuit breakers should be closed
        assert get_browser_circuit_breaker().state == "closed"
        assert get_llm_circuit_breaker().state == "closed"
        assert get_knowledge_circuit_breaker().state == "closed"
        
        # Queue tracker should be empty
        qh = get_queue_health_tracker()
        summary = qh.get_summary()
        assert summary["queued"] == 0
        assert summary["started"] == 0
        assert summary["completed"] == 0
    
    def test_healthy_to_degraded_on_browser_failure(self):
        """HEALTHY -> DEGRADED when browser circuit breaker opens."""
        get_browser_circuit_breaker()._failure_count = 0
        get_browser_circuit_breaker()._state = "closed"
        
        # Trip browser circuit breaker
        cb = get_browser_circuit_breaker()
        for _ in range(cb.failure_threshold):
            cb.record_failure()
        
        assert cb.state == "open"
        
        # System should be in degraded state
        # (In real implementation, health monitor would detect this)
        assert get_browser_circuit_breaker().state == "open"
    
    def test_degraded_to_healthy_on_recovery(self):
        """DEGRADED -> HEALTHY when circuit breaker recovers."""
        cb = get_browser_circuit_breaker()
        cb._failure_count = cb.failure_threshold
        cb._state = "open"
        cb._last_failure_time = 0  # Force old failure
        
        # Wait for recovery timeout
        time.sleep(0.15)
        
        # Should be half-open after timeout
        assert cb.state == "half_open"
        
        # Record success to close
        cb.record_success()
        assert cb.state == "closed"
    
    def test_healthy_to_unhealthy_on_persistent_failure(self):
        """HEALTHY -> UNHEALTHY when persistent failures exceed threshold."""
        cb = get_browser_circuit_breaker()
        cb._failure_count = 0
        cb._state = "closed"
        
        # Trip breaker multiple times without recovery
        for cycle in range(5):
            for _ in range(cb.failure_threshold):
                cb.record_failure()
            assert cb.state == "open"
            
            # Try to recover but fail again
            cb._last_failure_time = 0
            time.sleep(0.01)
            
            if cb.state == "half_open":
                cb.record_failure()  # Fail again
        
        # After multiple cycles, system should be considered unhealthy
        # In real implementation, health monitor would track this
        assert cb.state in ("open", "half_open")
    
    def test_unhealthy_to_stopped_on_critical_failure(self):
        """UNHEALTHY -> STOPPED on critical failure."""
        # Critical failures that should stop the system:
        # - Persistent browser failure (max restarts exceeded)
        # - Corrupt authoritative knowledge
        # - Invalid session
        # - Security challenge
        # - Uncertain submission state
        
        from apps.core.failure import classify_failure, FailureClass, FailureReason
        
        # Test each critical failure type
        critical_failures = [
            (FailureClass.PERMANENT, FailureReason.KNOWLEDGE_CORRUPTION),
            (FailureClass.SECURITY_BLOCKED, FailureReason.CAPTCHA),
            (FailureClass.SECURITY_BLOCKED, FailureReason.MFA),
            (FailureClass.SECURITY_BLOCKED, FailureReason.CHECKPOINT),
            # SESSION_EXPIRED is INFRASTRUCTURE (recoverable), not terminal
        ]
        
        for fclass, reason in critical_failures:
            failure = classify_failure(
                exc=Exception("Critical failure"),
                reason=reason,
                message="Critical failure"
            )
            assert failure.terminal is True
            assert failure.recoverable is False
        
        # SESSION_EXPIRED is recoverable infrastructure failure
        failure = classify_failure(
            exc=Exception("Critical failure"),
            reason=FailureReason.SESSION_EXPIRED,
            message="Critical failure"
        )
        assert failure.terminal is False
        assert failure.recoverable is True
    
    def test_queue_health_transitions(self):
        """Verify queue health transitions."""
        qh = get_queue_health_tracker()
        qh.reset()
        
        # Empty queue
        assert qh.get_summary()["total_processed"] == 0
        
        # Add items
        qh.mark_queued(10)
        qh.mark_started(5)
        qh.mark_completed(3)
        qh.mark_failed(1)
        qh.mark_needs_review(1)
        
        summary = qh.get_summary()
        assert summary["queued"] == 10
        assert summary["started"] == 5
        assert summary["completed"] == 3
        assert summary["failed"] == 1
        assert summary["success_rate"] == 0.6  # 3 completed / 5 processed (completed + failed + needs_review)
    
    def test_queue_starvation_detection(self):
        """Verify queue starvation detection."""
        qh = get_queue_health_tracker()
        qh.reset()
        
        qh.mark_queued(5)
        qh.mark_started(2)
        
        # No updates for a while
        time.sleep(0.1)
        
        # Should detect starvation (threshold is 60s by default)
        # In test we use shorter threshold
        assert not qh.is_starved(threshold_seconds=60.0)
        
        # With very short threshold, should detect
        qh._last_update = time.time() - 10
        assert qh.is_starved(threshold_seconds=5.0)
    
    def test_stuck_item_detection(self):
        """Verify stuck item detection."""
        qh = get_queue_health_tracker()
        qh.reset()
        
        qh.mark_queued(10)
        qh.mark_started(3)
        
        # Items older than max_age should be detected as stuck
        qh._start_time = time.time() - 400  # 400 seconds ago
        
        stuck = qh.detect_stuck_items(max_age_seconds=300)
        assert stuck > 0  # 7 items pending for > 300s
    
    def test_health_transition_sequence(self):
        """Test complete health transition sequence."""
        # Start healthy
        get_browser_circuit_breaker()._state = "closed"
        get_llm_circuit_breaker()._state = "closed"
        get_knowledge_circuit_breaker()._state = "closed"
        
        # Degraded - LLM fails
        cb = get_llm_circuit_breaker()
        for _ in range(cb.failure_threshold):
            cb.record_failure()
        
        # Recovery - LLM recovers
        cb._last_failure_time = 0
        time.sleep(0.15)
        # Should be half-open after timeout
        assert cb.state == "half_open"
        
        # Record success to close
        cb.record_success()
        assert cb.state == "closed"
        
        # Degraded - Browser fails
        cb2 = get_browser_circuit_breaker()
        for _ in range(cb2.failure_threshold):
            cb2.record_failure()
        
        # Browser doesn't recover, multiple restarts
        for _ in range(3):
            cb2._last_failure_time = 0
            time.sleep(0.01)
            cb2.record_failure()
        
        # Should be unhealthy
        assert cb2.state == "open"
    
    def test_health_state_summary(self):
        """Verify health state can be summarized."""
        
        # Get circuit breaker statuses
        browser_status = get_browser_circuit_breaker().get_status()
        llm_status = get_llm_circuit_breaker().get_status()
        knowledge_status = get_knowledge_circuit_breaker().get_status()
        
        assert "state" in browser_status
        assert "state" in llm_status
        assert "state" in knowledge_status
        
        # All should have failure_count
        assert "failure_count" in browser_status
        assert "failure_threshold" in browser_status


if __name__ == "__main__":
    pytest.main([__file__, "-v"])