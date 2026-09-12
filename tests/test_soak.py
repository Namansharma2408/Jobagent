"""Soak test: 100+ form cycles without real submissions.

Target: 100+ form cycles
Measure: failure rate, recovery rate, memory trend, browser stability,
         knowledge stability, mapping stability, runtime drift
"""

from __future__ import annotations

import gc
import json
import os
import time
from pathlib import Path

import pytest

from apps.applications.application import DeterministicApplicationAgent
from apps.forms.engine import FormEngine
from apps.forms.scanner import FormScanner
from apps.forms.resolver import FormResolver
from apps.forms.validator import FormValidator
from apps.forms.executor import FormExecutor
from apps.forms.verifier import FormVerifier
from apps.knowledge.store import KnowledgeStore
from apps.core.resource_monitor import get_resource_monitor, reset_resource_monitor
from apps.core.queue_health import get_queue_health_tracker, reset_queue_health_tracker
from apps.core.failure import get_browser_circuit_breaker, get_llm_circuit_breaker, get_knowledge_circuit_breaker

from fakes import FakePage, FakeElement


class TestSoak:
    """Soak tests for long-run stability."""
    
    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        """Set up test environment."""
        self.tmp_path = tmp_path
        self.resource_monitor = get_resource_monitor()
        self.resource_monitor.reset()
        self.resource_monitor.set_baseline()
        
        self.queue_tracker = get_queue_health_tracker()
        self.queue_tracker.reset()
        
        # Reset circuit breakers
        get_browser_circuit_breaker()._failure_count = 0
        get_browser_circuit_breaker()._state = "closed"
        get_llm_circuit_breaker()._failure_count = 0
        get_llm_circuit_breaker()._state = "closed"
        get_knowledge_circuit_breaker()._failure_count = 0
        get_knowledge_circuit_breaker()._state = "closed"
        
        # Profile for testing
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
        
        # Create fake resume
        (tmp_path / "resume.pdf").write_bytes(b"%PDF-1.4 fake")
        
        yield
        
        # Cleanup
        gc.collect()
    
    def _create_form_page(self, num_fields: int = 10) -> FakePage:
        """Create a fake page with form fields."""
        elements = {}
        
        for i in range(num_fields):
            field_id = f"field_{i}"
            elements[field_id] = [
                FakeElement(
                    tag="input",
                    attrs={
                        "type": "text",
                        "id": field_id,
                        "aria-label": f"Field {i} *",
                    },
                )
            ]
        
        # Add body element for text content
        elements["body"] = [
            FakeElement(tag="body", text="Job application form")
        ]
        
        return FakePage(
            elements=elements,
            url="https://www.linkedin.com/jobs/view/1/",
        )
    
    def _create_select_field(self, field_id: str, options: list[str]) -> FakeElement:
        """Create a select field element."""
        option_elements = []
        for opt in options:
            option_elements.append(
                FakeElement(tag="option", attrs={"value": opt.lower()}, text=opt)
            )
        
        return FakeElement(
            tag="select",
            attrs={"id": field_id, "aria-label": f"{field_id} *"},
            children={"option": option_elements},
        )
    
    def test_100_form_cycles(self):
        """Run 100+ form cycles and measure stability."""
        num_cycles = 100
        cycle_times = []
        failure_count = 0
        recovery_count = 0
        
        # Create form engine components
        scanner = FormScanner()
        knowledge = KnowledgeStore(str(self.tmp_path / "knowledge.json"))
        resolver = FormResolver(profile=self.profile, knowledge=knowledge)
        validator = FormValidator()
        executor = FormExecutor()
        verifier = FormVerifier()
        
        print(f"\n[soak] Starting {num_cycles} form cycles...")
        
        for cycle in range(num_cycles):
            cycle_start = time.monotonic()
            
            # Create fresh page each cycle (simulates new job)
            page = self._create_form_page(num_fields=8)
            self.resource_monitor.register_page(page)
            
            self.queue_tracker.mark_queued()
            self.queue_tracker.mark_started()
            
            try:
                # Scan form
                snapshot = scanner.scan(page)
                
                # Resolve and fill each field
                for field in snapshot.fields:
                    if field.required and not field.value.strip():
                        resolution = resolver.resolve(field)
                        if resolution.answer is not None:
                            valid, _ = validator.validate(field, resolution.answer)
                            if valid:
                                ok, _ = executor.fill(page, field, resolution.answer)
                                if ok:
                                    verified = verifier.verify(page, field, resolution.answer)
                                    if verified:
                                        pass  # Success
                                    else:
                                        failure_count += 1
                                else:
                                    failure_count += 1
                            else:
                                failure_count += 1
                        else:
                            failure_count += 1
                
                # Verify all required fields
                all_verified, missing = verifier.verify_all_required(page, snapshot.fields)
                if not all_verified:
                    failure_count += len(missing)
                
                self.queue_tracker.mark_completed()
                
            except Exception as exc:
                failure_count += 1
                print(f"[soak] Cycle {cycle} failed: {exc}")
                self.queue_tracker.mark_failed()
            
            cycle_elapsed = (time.monotonic() - cycle_start) * 1000
            cycle_times.append(cycle_elapsed)
            
            # Periodic resource check
            if cycle % 20 == 0:
                snapshot = self.resource_monitor.check_and_record()
                print(f"[soak] Cycle {cycle}: {cycle_elapsed:.1f}ms, "
                      f"memory={snapshot.memory_mb:.1f}MB, "
                      f"pages={snapshot.open_pages}, "
                      f"threads={snapshot.thread_count}")
            
            # Small delay to simulate real usage
            time.sleep(0.01)
        
        # Final resource check
        final_snapshot = self.resource_monitor.check_and_record()
        rm_trend = self.resource_monitor.get_trend()
        
        # Calculate metrics
        avg_cycle_time = sum(cycle_times) / len(cycle_times)
        max_cycle_time = max(cycle_times)
        min_cycle_time = min(cycle_times)
        total_time = sum(cycle_times)
        failure_rate = failure_count / num_cycles
        
        print(f"\n[soak] === SOAK TEST RESULTS ===")
        print(f"  Cycles: {num_cycles}")
        print(f"  Total time: {total_time:.0f}ms")
        print(f"  Avg cycle time: {avg_cycle_time:.1f}ms")
        print(f"  Min cycle time: {min_cycle_time:.1f}ms")
        print(f"  Max cycle time: {max_cycle_time:.1f}ms")
        print(f"  Failures: {failure_count}")
        print(f"  Failure rate: {failure_rate:.2%}")
        print(f"  Final memory: {final_snapshot.memory_mb:.1f}MB")
        print(f"  Memory trend: {rm_trend.get('memory_trend_mb', 'N/A'):.1f}MB")
        print(f"  Open pages: {final_snapshot.open_pages}")
        print(f"  Open contexts: {final_snapshot.open_contexts}")
        print(f"  Thread count: {final_snapshot.thread_count}")
        
        qh = self.queue_tracker.get_summary()
        print(f"  Queue success rate: {qh['success_rate']:.2%}")
        print(f"  Throughput: {qh['throughput_per_minute']:.1f}/min")
        
        # Assertions for soak test
        assert failure_rate < 0.05, f"Failure rate too high: {failure_rate:.2%}"
        assert final_snapshot.memory_mb < 500, f"Memory too high: {final_snapshot.memory_mb:.1f}MB"
        assert final_snapshot.open_pages < 10, f"Too many open pages: {final_snapshot.open_pages}"
        assert final_snapshot.thread_count < 50, f"Too many threads: {final_snapshot.thread_count}"
        
        # Check for memory leak (trend should be small)
        if not rm_trend.get("insufficient_data"):
            memory_trend = rm_trend["memory_trend_mb"]
            assert abs(memory_trend) < 50, f"Memory leak detected: {memory_trend:.1f}MB growth"
    
    def test_form_engine_100_cycles(self):
        """Run FormEngine.process() 100 times."""
        num_cycles = 100
        failure_count = 0
        
        engine = FormEngine(
            profile=self.profile,
            knowledge_path=str(self.tmp_path / "knowledge.json"),
            ollama_model="qwen3.5:2b",
            max_passes=3,
        )
        
        print(f"\n[soak] Running FormEngine {num_cycles} cycles...")
        
        for cycle in range(num_cycles):
            page = self._create_form_page(num_fields=12)
            self.resource_monitor.register_page(page)
            
            try:
                result = engine.process(page)
                # Verify no unresolved required fields
                if result.result.unresolved:
                    failure_count += len(result.result.unresolved)
                
                self.queue_tracker.mark_completed()
                
            except Exception as exc:
                failure_count += 1
                print(f"[soak] Engine cycle {cycle} failed: {exc}")
                self.queue_tracker.mark_failed()
            
            if cycle % 25 == 0:
                snapshot = self.resource_monitor.check_and_record()
                print(f"[soak] Engine cycle {cycle}: memory={snapshot.memory_mb:.1f}MB")
            
            time.sleep(0.005)
        
        failure_rate = failure_count / num_cycles
        final_snapshot = self.resource_monitor.check_and_record()
        
        print(f"\n[soak] FormEngine: {num_cycles} cycles, "
              f"{failure_count} failures ({failure_rate:.2%}), "
              f"memory={final_snapshot.memory_mb:.1f}MB")
        
        assert failure_rate < 0.10, f"Engine failure rate too high: {failure_rate:.2%}"
    
    def test_knowledge_stability(self):
        """Test knowledge store stability over many operations."""
        knowledge = KnowledgeStore(str(self.tmp_path / "knowledge_soak.json"))
        
        print("\n[soak] Testing knowledge store stability...")
        
        # Write many entries
        for i in range(1000):
            question = f"Test question {i} about skill {i % 20}"
            answer = f"Answer {i}"
            knowledge.save(question, answer, source="test", confidence=0.9)
            
            if i % 200 == 0:
                # Verify read works
                retrieved = knowledge.get_answer(question)
                assert retrieved == answer, f"Knowledge read failed at {i}"
        
        # Verify all entries readable
        for i in range(0, 1000, 50):
            question = f"Test question {i} about skill {i % 20}"
            answer = f"Answer {i}"
            retrieved = knowledge.get_answer(question)
            assert retrieved == answer, f"Knowledge read failed at {i}"
        
        print(f"[soak] Knowledge store: 1000 writes + 20 reads verified")
        
        # Check file size is reasonable
        file_size = (self.tmp_path / "knowledge_soak.json").stat().st_size
        print(f"[soak] Knowledge file size: {file_size / 1024:.1f}KB")
        assert file_size < 10 * 1024 * 1024, "Knowledge file too large"
    
    def test_runtime_drift(self):
        """Measure runtime drift over many cycles."""
        num_cycles = 200
        cycle_times = []
        
        scanner = FormScanner()
        knowledge = KnowledgeStore(str(self.tmp_path / "knowledge_drift.json"))
        resolver = FormResolver(profile=self.profile, knowledge=knowledge)
        validator = FormValidator()
        executor = FormExecutor()
        
        page = self._create_form_page(num_fields=5)
        self.resource_monitor.register_page(page)
        
        for cycle in range(num_cycles):
            start = time.monotonic()
            
            snapshot = scanner.scan(page)
            for field in snapshot.fields[:3]:  # Process first 3 fields
                resolution = resolver.resolve(field)
                if resolution.answer:
                    executor.fill(page, field, resolution.answer)
            
            elapsed = (time.monotonic() - start) * 1000
            cycle_times.append(elapsed)
            
            if cycle % 50 == 0:
                self.resource_monitor.check_and_record()
        
        # Check for drift - later cycles should not be significantly slower
        first_half = cycle_times[:num_cycles//2]
        second_half = cycle_times[num_cycles//2:]
        
        avg_first = sum(first_half) / len(first_half)
        avg_second = sum(second_half) / len(second_half)
        
        drift_ratio = avg_second / avg_first if avg_first > 0 else 1.0
        
        print(f"\n[soak] Runtime drift: first_half_avg={avg_first:.1f}ms, "
              f"second_half_avg={avg_second:.1f}ms, ratio={drift_ratio:.2f}")
        
        assert drift_ratio < 2.0, f"Runtime drift too high: {drift_ratio:.2f}x"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])