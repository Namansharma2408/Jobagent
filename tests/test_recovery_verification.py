"""Recovery verification tests.

For each injected failure verify:
- error classification
- retry count
- backoff
- recovery
- terminal state
- cleanup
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
    RetryPolicy,
    execute_with_retry,
    get_browser_circuit_breaker,
    get_llm_circuit_breaker,
    get_knowledge_circuit_breaker,
    CircuitBreaker,
)
from apps.core.queue_health import get_queue_health_tracker, reset_queue_health_tracker

from fakes import FakePage, FakeElement


class TestRecoveryVerification:
    """Verify recovery behavior for injected failures."""
    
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
                    FakeElement(tag="input", attrs={"id": "f2", "aria-label": "Field 2 *"}),
                ],
            },
            url="https://www.linkedin.com/jobs/view/1/",
        )
    
    # ============================================================
    # Error Classification Verification
    # ============================================================
    
    def test_transient_failure_classification(self):
        """Verify transient failures are correctly classified."""
        # TRANSIENT failures (retryable, max_retries=3)
        transient_failures = [
            (TimeoutError("Network timeout"), FailureReason.TEMPORARY_NAVIGATION_TIMEOUT),
            (Exception("Target closed"), FailureReason.BROWSER_DISCONNECT),
            (TimeoutError("Ollama timeout"), FailureReason.TEMPORARY_LLM_CONNECTION_ISSUE),
        ]
        
        for exc, expected_reason in transient_failures:
            failure = classify_failure(exc=exc)
            assert failure.failure_class == FailureClass.TRANSIENT
            assert failure.reason == expected_reason
            assert failure.recoverable is True
        
        # INFRASTRUCTURE failures (retryable, max_retries=2)
        infrastructure_failures = [
            (Exception("Context closed"), FailureReason.BROWSER_CONTEXT_CLOSED),
            (Exception("Page closed"), FailureReason.PAGE_CLOSED),
        ]
        
        for exc, expected_reason in infrastructure_failures:
            failure = classify_failure(exc=exc)
            assert failure.failure_class == FailureClass.INFRASTRUCTURE
            assert failure.reason == expected_reason
            assert failure.recoverable is True
    
    def test_permanent_failure_classification(self):
        """Verify permanent failures are correctly classified."""
        failures = [
            (ValueError("Invalid required answer"), FailureReason.INVALID_REQUIRED_ANSWER),
            (ValueError("Ambiguous submit button"), FailureReason.AMBIGUOUS_SUBMIT),
        ]
        
        for exc, expected_reason in failures:
            failure = classify_failure(exc=exc)
            assert failure.failure_class == FailureClass.PERMANENT
            assert failure.reason == expected_reason
            assert failure.recoverable is False
            assert failure.terminal is True
    
    def test_security_blocked_classification(self):
        """Verify security-blocked failures are correctly classified."""
        failures = [
            (Exception("CAPTCHA challenge"), FailureReason.CAPTCHA),
            (Exception("MFA required"), FailureReason.MFA),
            (Exception("Security checkpoint"), FailureReason.CHECKPOINT),
        ]
        
        for exc, expected_reason in failures:
            failure = classify_failure(exc=exc)
            assert failure.failure_class == FailureClass.SECURITY_BLOCKED
            assert failure.reason == expected_reason
            assert failure.recoverable is False
            assert failure.terminal is True
    
    def test_infrastructure_failure_classification(self):
        """Verify infrastructure failures are correctly classified."""
        failures = [
            (Exception("Browser process exited"), FailureReason.BROWSER_PROCESS_EXITED),
            (Exception("LLM service unavailable"), FailureReason.LLM_SERVICE_UNAVAILABLE),
            (Exception("Knowledge store read failed"), FailureReason.KNOWLEDGE_STORE_READ_FAILURE),
            (Exception("Knowledge store write failed"), FailureReason.KNOWLEDGE_STORE_WRITE_FAILURE),
            (Exception("Session expired"), FailureReason.SESSION_EXPIRED),
        ]
        
        for exc, expected_reason in failures:
            failure = classify_failure(exc=exc)
            assert failure.failure_class == FailureClass.INFRASTRUCTURE
            assert failure.reason == expected_reason
    
    # ============================================================
    # Retry Count and Backoff Verification
    # ============================================================
    
    def test_retry_count_bounded(self):
        """Verify retry count is bounded by max_attempts."""
        policy = RetryPolicy(max_attempts=3, base_backoff_ms=10)
        failure = classify_failure(
            exc=TimeoutError("Network timeout"),
            message="Network timeout"
        )
        
        attempt = 0
        while policy.should_retry(attempt, failure):
            attempt += 1
            time.sleep(0.001)
        
        assert attempt == 3
    
    def test_exponential_backoff(self):
        """Verify exponential backoff is applied."""
        policy = RetryPolicy(max_attempts=5, base_backoff_ms=100, backoff_multiplier=2.0)
        
        backoffs = [policy.calculate_backoff(i) for i in range(5)]
        
        assert backoffs[0] >= 50
        assert backoffs[0] <= 150
        assert backoffs[1] >= 100
        assert backoffs[1] <= 300
        assert backoffs[2] >= 200
        assert backoffs[3] >= 400
        assert backoffs[4] <= 10000
    
    def test_no_retry_for_terminal_failures(self):
        """Verify terminal failures are not retried."""
        policy = RetryPolicy(max_attempts=3)
        
        failure = classify_failure(exc=Exception("CAPTCHA"))
        assert policy.should_retry(0, failure) is False
        
        failure = classify_failure(exc=ValueError("Invalid answer"))
        assert policy.should_retry(0, failure) is False
        
        failure = classify_failure(
            exc=Exception("Submit timeout"),
            message="Submit timeout",
            context={"url": "https://linkedin.com/review"}
        )
        assert policy.should_retry(0, failure) is False
    
    def test_retry_for_transient_failures(self):
        """Verify transient failures are retried."""
        policy = RetryPolicy(max_attempts=3)
        
        failure = classify_failure(exc=TimeoutError("Network timeout"))
        assert policy.should_retry(0, failure) is True
        assert policy.should_retry(1, failure) is True
        assert policy.should_retry(2, failure) is True
        assert policy.should_retry(3, failure) is False
    
    def test_circuit_breaker_recovery(self):
        """Verify circuit breaker recovers after timeout."""
        cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout_ms=100)
        
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "open"
        assert not cb.can_execute()
        
        time.sleep(0.15)
        
        assert cb.state in ("half_open", "closed")
        assert cb.can_execute()
    
    def test_knowledge_write_atomic_recovery(self):
        """Verify knowledge atomic write prevents corruption."""
        knowledge = KnowledgeStore(str(self.tmp_path / "recovery_test.json"))
        
        knowledge.save("Q1", "A1", source="test")
        assert knowledge.get_answer("Q1") == "A1"
        
        knowledge.save("Q2", "A2", source="test")
        
        assert knowledge.get_answer("Q1") == "A1"
        assert knowledge.get_answer("Q2") == "A2"
    
    def test_state_reset_after_failure(self):
        """Verify agent state is reset after failure."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        agent.state = agent.state.__class__.APPLICATION_FORM
        agent.easy_apply_open = True
        agent.last_next_signature = "test"
        agent.repeated_next = 5
        
        agent._reset()
        
        assert agent.state == agent.state.__class__.JOB_DETAILS
        assert agent.easy_apply_open is False
        assert agent.last_next_signature == ""
        assert agent.repeated_next == 0
    
    # ============================================================
    # Terminal State Verification
    # ============================================================
    
    def test_security_challenge_terminal(self):
        """Verify security challenge leads to terminal state."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        page.url = "https://www.linkedin.com/checkpoint/challenge/"
        
        result = agent._handle_job_details()
        
        assert result is not None
        assert result.status == "security_challenge"
    
    def test_submission_uncertain_terminal(self):
        """Verify submission uncertainty leads to terminal state."""
        from apps.core.failure import classify_failure
        
        failure = classify_failure(
            exc=Exception("No confirmation"),
            message="Submit clicked but no confirmation",
            context={"url": "https://linkedin.com/review"}
        )
        
        assert failure.terminal is True
        assert failure.recoverable is False
    
    def test_auth_required_terminal(self):
        """Verify auth required leads to terminal state."""
        page = self._create_page()
        agent = DeterministicApplicationAgent(page, self.profile)
        
        # Create a fake job object
        class FakeJob:
            url = "https://www.linkedin.com/login"
            title = "Test Job"
            company = "Test Company"
        
        result = agent.run(FakeJob())
        
        assert result is not None
        assert result.status == "auth_required"
    
    # ============================================================
    # Execute with Retry Verification
    # ============================================================
    
    def test_execute_with_retry_success(self):
        """Verify execute_with_retry returns on success."""
        call_count = [0]
        
        def operation():
            call_count[0] += 1
            return "success"
        
        failure = classify_failure(message="Test")
        result, _ = execute_with_retry(operation, failure)
        
        assert result == "success"
        assert call_count[0] == 1
    
    def test_execute_with_retry_eventual_success(self):
        """Verify execute_with_retry retries then succeeds."""
        call_count = [0]
        
        def operation():
            call_count[0] += 1
            if call_count[0] < 3:
                raise TimeoutError("Network timeout")
            return "success"
        
        failure = classify_failure(
            exc=TimeoutError("Network timeout"),
            message="Network timeout"
        )
        result, _ = execute_with_retry(operation, failure)
        
        assert result == "success"
        assert call_count[0] == 3
    
    def test_execute_with_retry_exhausted(self):
        """Verify execute_with_retry raises after max attempts."""
        def operation():
            raise TimeoutError("Always fails")
        
        failure = classify_failure(exc=TimeoutError("Transient"))
        
        with pytest.raises(TimeoutError):
            execute_with_retry(operation, failure)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])