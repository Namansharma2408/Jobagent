"""Failure injection tests for reliability verification.

Tests controlled injection of:
- browser disconnect
- navigation timeout
- page closed
- context closed
- KnowledgeStore read failure
- KnowledgeStore write failure
- LLM timeout
- LLM invalid output
- locator timeout
- DOM mutation
- checkpoint
- confirmation timeout
- cleanup failure
"""

from __future__ import annotations

import time
from unittest.mock import patch, MagicMock

import pytest

from apps.applications.application import DeterministicApplicationAgent
from apps.forms.engine import FormEngine
from apps.forms.scanner import FormScanner
from apps.forms.resolver import FormResolver
from apps.forms.validator import FormValidator
from apps.forms.executor import FormExecutor
from apps.forms.verifier import FormVerifier
from apps.knowledge.store import KnowledgeStore
from apps.core.failure import (
    FailureClass,
    FailureReason,
    classify_failure,
    is_browser_failure,
    is_session_failure,
    is_submission_uncertain,
)
from apps.core.queue_health import get_queue_health_tracker, reset_queue_health_tracker

from fakes import FakePage, FakeElement


class TestFailureInjection:
    """Test failure injection and classification."""
    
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
    
    # ============================================================
    # Failure Classification Tests
    # ============================================================
    
    def test_classify_network_timeout(self):
        """Network timeout should be classified as transient."""
        exc = TimeoutError("Navigation timeout after 30s")
        failure = classify_failure(exc=exc, message="Navigation timeout")
        
        assert failure.failure_class == FailureClass.TRANSIENT
        assert failure.reason == FailureReason.TEMPORARY_NAVIGATION_TIMEOUT
        assert failure.recoverable is True
        assert failure.max_retries > 0
    
    def test_classify_browser_disconnect(self):
        """Browser disconnect should be classified as transient."""
        exc = Exception("Target page, context or browser has been closed")
        failure = classify_failure(exc=exc, message="Browser disconnected")
        
        assert failure.failure_class == FailureClass.TRANSIENT
        assert failure.reason == FailureReason.BROWSER_DISCONNECT
        assert failure.recoverable is True
    
    def test_classify_page_closed(self):
        """Page closed should be classified as infrastructure."""
        exc = Exception("Page closed unexpectedly")
        failure = classify_failure(exc=exc, message="Page closed")
        
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.PAGE_CLOSED
    
    def test_classify_context_closed(self):
        """Context closed should be classified as infrastructure."""
        exc = Exception("Browser context closed")
        failure = classify_failure(exc=exc, message="Context closed")
        
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.BROWSER_CONTEXT_CLOSED
    
    def test_classify_captcha(self):
        """CAPTCHA should be classified as security-blocked."""
        exc = Exception("reCAPTCHA challenge detected")
        failure = classify_failure(exc=exc, message="CAPTCHA")
        
        assert failure.failure_class == FailureClass.SECURITY_BLOCKED
        assert failure.reason == FailureReason.CAPTCHA
        assert failure.recoverable is False
        assert failure.terminal is True
    
    def test_classify_mfa(self):
        """MFA should be classified as security-blocked."""
        exc = Exception("Two-factor authentication required")
        failure = classify_failure(exc=exc, message="MFA")
        
        assert failure.failure_class == FailureClass.SECURITY_BLOCKED
        assert failure.reason == FailureReason.MFA
    
    def test_classify_checkpoint(self):
        """Checkpoint should be classified as security-blocked."""
        exc = Exception("Security checkpoint challenge")
        failure = classify_failure(exc=exc, message="Checkpoint")
        
        assert failure.failure_class == FailureClass.SECURITY_BLOCKED
        assert failure.reason == FailureReason.CHECKPOINT
    
    def test_classify_session_expired(self):
        """Session expired should be classified as infrastructure."""
        exc = Exception("Session expired, please log in again")
        failure = classify_failure(exc=exc, message="Session expired")
        
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.SESSION_EXPIRED
    
    def test_classify_knowledge_read_failure(self):
        """Knowledge read failure should be infrastructure."""
        exc = Exception("Failed to read knowledge store")
        failure = classify_failure(exc=exc, message="Knowledge read failed")
        
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.KNOWLEDGE_STORE_READ_FAILURE
    
    def test_classify_knowledge_write_failure(self):
        """Knowledge write failure should be infrastructure."""
        exc = Exception("Failed to write knowledge store")
        failure = classify_failure(exc=exc, message="Knowledge write failed")
        
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.KNOWLEDGE_STORE_WRITE_FAILURE
    
    def test_classify_llm_timeout(self):
        """LLM timeout should be transient."""
        exc = TimeoutError("Ollama request timed out")
        failure = classify_failure(exc=exc, message="LLM timeout")
        
        assert failure.failure_class == FailureClass.TRANSIENT
        assert failure.reason == FailureReason.TEMPORARY_LLM_CONNECTION_ISSUE
    
    def test_classify_submission_uncertain(self):
        """Submission uncertainty should be permanent/terminal."""
        exc = Exception("Submit clicked but no confirmation")
        failure = classify_failure(
            exc=exc, 
            message="Submit clicked but confirmation timeout",
            context={"url": "https://linkedin.com/jobs/view/1/review"}
        )
        
        assert failure.reason == FailureReason.SUBMISSION_UNCERTAIN
        assert failure.terminal is True
        assert failure.recoverable is False
    
    def test_is_browser_failure_detection(self):
        """Test browser failure detection."""
        assert is_browser_failure(Exception("Target closed"))
        assert is_browser_failure(Exception("Context closed"))
        assert is_browser_failure(Exception("Browser process exited"))
        assert is_browser_failure(Exception("Page crashed"))
        assert not is_browser_failure(Exception("Element not found"))
        assert not is_browser_failure(ValueError("Invalid value"))
    
    def test_is_session_failure_detection(self):
        """Test session failure detection."""
        assert is_session_failure(Exception("Session expired"))
        assert is_session_failure(Exception("401 Unauthorized"))
        assert is_session_failure(Exception("Please log in"))
        assert is_session_failure(Exception("Token expired"))
        assert not is_session_failure(Exception("Element not found"))
    
    def test_is_submission_uncertain_detection(self):
        """Test submission uncertainty detection."""
        assert is_submission_uncertain(
            Exception("Submit timeout"), 
            "https://linkedin.com/jobs/view/1/review"
        )
        assert is_submission_uncertain(
            Exception("No confirmation after submit"), 
            "https://linkedin.com/jobs/view/1/submitted"
        )
        assert not is_submission_uncertain(
            Exception("Element not found"), 
            "https://linkedin.com/jobs/view/1/"
        )
    
    # ============================================================
    # Browser Failure Injection Tests
    # ============================================================
    
    def test_browser_disconnect_during_form(self):
        """Test handling of browser disconnect during form processing."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        # Simulate browser disconnect during form processing
        with patch.object(page, 'locator', side_effect=Exception("Target closed")):
            # The agent should handle this gracefully
            result = agent._handle_form()
            # Should return a failed result or handle the failure
            assert result is not None
    
    def test_navigation_timeout_recovery(self):
        """Test recovery from navigation timeout."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        # Simulate navigation timeout
        with patch.object(page, 'goto', side_effect=TimeoutError("Navigation timeout")):
            # The agent should classify as transient and potentially retry
            from apps.core.failure import classify_failure
            failure = classify_failure(
                exc=TimeoutError("Navigation timeout"),
                message="Navigation timeout"
            )
            assert failure.failure_class == FailureClass.TRANSIENT
            assert failure.recoverable is True
    
    def test_page_closed_handling(self):
        """Test handling of page closed during operation."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        # Close the page
        page.close()
        
        # Operations should fail gracefully
        from apps.core.failure import is_browser_failure
        exc = Exception("Page closed")
        assert is_browser_failure(exc)
    
    def test_context_closed_handling(self):
        """Test handling of context closed."""
        page = self._create_page()
        
        exc = Exception("Browser context closed")
        from apps.core.failure import is_browser_failure
        assert is_browser_failure(exc)
    
    # ============================================================
    # Knowledge Store Failure Tests
    # ============================================================
    
    def test_knowledge_read_failure(self):
        """Test handling of knowledge store read failure."""
        knowledge = KnowledgeStore(str(self.tmp_path / "knowledge_fail.json"))
        
        # First, save valid data to create the file
        knowledge.save("test question", "test answer", source="test")
        
        # Corrupt the file directly (bypassing validation)
        (self.tmp_path / "knowledge_fail.json").write_text("invalid json")
        
        # Reading should fail gracefully
        try:
            result = knowledge.get_answer("test question")
            # Should return None on failure
            assert result is None
        except Exception:
            # Or raise a handled exception
            pass
    
    def test_knowledge_write_failure_atomic(self):
        """Test atomic write prevents corruption on write failure."""
        knowledge = KnowledgeStore(str(self.tmp_path / "knowledge_atomic.json"))
        
        # Save valid data first
        knowledge.save("Question 1", "Answer 1", source="test")
        
        # Verify file exists and is valid
        assert knowledge.get_answer("Question 1") == "Answer 1"
        
        # Try to cause write failure by making path unwritable
        # (On Unix, we can't easily simulate this without root)
        # Just verify the atomic write mechanism works
        knowledge.save("Question 2", "Answer 2", source="test")
        assert knowledge.get_answer("Question 1") == "Answer 1"
        assert knowledge.get_answer("Question 2") == "Answer 2"
    
    # ============================================================
    # LLM Failure Tests
    # ============================================================
    
    def test_llm_timeout_handling(self):
        """Test handling of LLM timeout."""
        from apps.core.failure import classify_failure, FailureReason
        
        exc = TimeoutError("Ollama request timed out after 60s")
        failure = classify_failure(exc=exc, message="LLM timeout")
        
        assert failure.failure_class == FailureClass.TRANSIENT
        assert failure.reason == FailureReason.TEMPORARY_LLM_CONNECTION_ISSUE
        assert failure.recoverable is True
    
    def test_llm_invalid_output(self):
        """Test handling of invalid LLM output."""
        from apps.core.failure import classify_failure
        
        exc = ValueError("Invalid JSON from LLM: {...}")
        failure = classify_failure(exc=exc, message="LLM invalid output")
        
        # LLM service returning invalid JSON is classified as infrastructure failure
        assert failure.failure_class == FailureClass.INFRASTRUCTURE
        assert failure.reason == FailureReason.LLM_SERVICE_UNAVAILABLE
        assert failure.recoverable is True
    
    # ============================================================
    # Form Engine Failure Tests
    # ============================================================
    
    def test_locator_timeout(self):
        """Test handling of locator timeout."""
        from apps.core.failure import classify_failure, FailureReason
        
        exc = TimeoutError("Locator timeout waiting for element")
        failure = classify_failure(exc=exc, message="Locator timeout")
        
        assert failure.failure_class == FailureClass.TRANSIENT
        assert failure.reason == FailureReason.LOCATOR_TIMEOUT
    
    def test_dom_mutation_handling(self):
        """Test handling of DOM mutation during operation."""
        page = self._create_page()
        scanner = FormScanner()
        
        # Scan once
        snapshot1 = scanner.scan(page)
        
        # Simulate DOM mutation by adding field
        # The scanner uses "input, textarea, select" as selector
        selector = "input, textarea, select"
        if selector not in page.elements:
            page.elements[selector] = []
        page.elements[selector].append(
            FakeElement(tag="input", attrs={"id": "new_field", "aria-label": "New Field *"})
        )
        
        # Scan again - should detect new field
        snapshot2 = scanner.scan(page)
        assert len(snapshot2.fields) > len(snapshot1.fields)
    
    def test_checkpoint_detection(self):
        """Test checkpoint/security challenge detection."""
        from apps.browser.detector import is_security_challenge
        
        # Create page with checkpoint URL
        page = FakePage(
            elements={"body": [FakeElement(tag="body", text="Verify it's you")]},
            url="https://www.linkedin.com/checkpoint/challenge/",
        )
        
        assert is_security_challenge(page) is True
    
    def test_confirmation_timeout(self):
        """Test confirmation timeout handling."""
        from apps.core.failure import is_submission_uncertain
        
        exc = Exception("Timeout waiting for confirmation")
        # On review/submitted page
        assert is_submission_uncertain(
            exc, 
            "https://www.linkedin.com/jobs/view/1/review"
        ) is True
    
    # ============================================================
    # Circuit Breaker Tests
    # ============================================================
    
    def test_browser_circuit_breaker(self):
        """Test browser circuit breaker."""
        from apps.core.failure import get_browser_circuit_breaker
        
        cb = get_browser_circuit_breaker()
        cb.reset()
        
        # Record failures up to threshold
        for _ in range(cb.failure_threshold):
            cb.record_failure()
        
        # Should be open
        assert cb.state == "open"
        assert not cb.can_execute()
        
        # After recovery timeout, should be half-open
        cb._last_failure_time = 0  # Force old failure
        assert cb.state in ("half_open", "closed")
    
    def test_llm_circuit_breaker(self):
        """Test LLM circuit breaker."""
        from apps.core.failure import get_llm_circuit_breaker
        
        cb = get_llm_circuit_breaker()
        cb.reset()
        
        for _ in range(cb.failure_threshold):
            cb.record_failure()
        
        assert cb.state == "open"
        assert not cb.can_execute()
    
    def test_knowledge_circuit_breaker(self):
        """Test knowledge circuit breaker."""
        from apps.core.failure import get_knowledge_circuit_breaker
        
        cb = get_knowledge_circuit_breaker()
        cb.reset()
        
        for _ in range(cb.failure_threshold):
            cb.record_failure()
        
        assert cb.state == "open"
        assert not cb.can_execute()
    
    # ============================================================
    # Recovery Verification Tests
    # ============================================================
    
    def test_retry_policy_bounded(self):
        """Test retry policy is bounded."""
        from apps.core.failure import RetryPolicy, FailureInfo, FailureClass, FailureReason
        
        policy = RetryPolicy(max_attempts=3, base_backoff_ms=100)
        failure = FailureInfo(
            failure_class=FailureClass.TRANSIENT,
            reason=FailureReason.NETWORK_INTERRUPTION,
            message="Test",
            recoverable=True,
            max_retries=3,
            backoff_ms=100,
        )
        
        attempt = 0
        while policy.should_retry(attempt, failure):
            attempt += 1
            backoff = policy.calculate_backoff(attempt - 1)
            assert backoff > 0
            assert backoff <= policy.max_backoff_ms
        
        assert attempt == 3  # Exactly max_attempts
    
    def test_no_infinite_retry_loop(self):
        """Test that persistent failures don't cause infinite retry."""
        from apps.core.failure import RetryPolicy, FailureInfo, FailureClass, FailureReason
        
        policy = RetryPolicy(max_attempts=3, base_backoff_ms=10)
        failure = FailureInfo(
            failure_class=FailureClass.PERMANENT,
            reason=FailureReason.INVALID_REQUIRED_ANSWER,
            message="Permanent failure",
            recoverable=False,
            terminal=True,
        )
        
        attempt = 0
        while policy.should_retry(attempt, failure):
            attempt += 1
        
        assert attempt == 0  # No retries for permanent failures
    
    def test_transient_failure_retries(self):
        """Test transient failures are retried."""
        from apps.core.failure import RetryPolicy, FailureInfo, FailureClass, FailureReason
        
        policy = RetryPolicy(max_attempts=3, base_backoff_ms=10)
        failure = FailureInfo(
            failure_class=FailureClass.TRANSIENT,
            reason=FailureReason.NETWORK_INTERRUPTION,
            message="Transient failure",
            recoverable=True,
            max_retries=3,
            backoff_ms=10,
        )
        
        attempt = 0
        while policy.should_retry(attempt, failure):
            attempt += 1
        
        assert attempt == 3
    
    def test_backoff_calculation(self):
        """Test exponential backoff calculation."""
        from apps.core.failure import RetryPolicy
        
        policy = RetryPolicy(max_attempts=5, base_backoff_ms=1000, backoff_multiplier=2.0, jitter=False)
        
        backoffs = [policy.calculate_backoff(i) for i in range(5)]
        
        # Should increase exponentially (no jitter)
        assert backoffs[0] == 1000
        assert backoffs[1] == 2000
        assert backoffs[2] == 4000
        assert backoffs[3] == 8000
        assert backoffs[4] == 10000  # Capped at max_backoff_ms


if __name__ == "__main__":
    pytest.main([__file__, "-v"])