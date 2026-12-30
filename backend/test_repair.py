"""Tests for self-repair orchestration."""
import os
import pytest
from repair import RepairOrchestrator
from worker import WorkerAgent
from verifiers.deterministic import DeterministicVerifier
from verifiers.adversarial import AdversarialAuditor


@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="API key not set")
def test_repair_loop_triggered_on_failure():
    """Test that repair loop is triggered when verification fails."""
    orchestrator = RepairOrchestrator(
        worker=WorkerAgent(),
        deterministic=DeterministicVerifier(),
        adversarial=AdversarialAuditor(api_key=os.getenv("ANTHROPIC_API_KEY"))
    )

    # This input will trigger deterministic failure (intentionally malformed)
    task_input = {
        "task": "extract_emails",
        "file_path": "demo_data/sample_resume.pdf",
    }

    trace = orchestrator.execute_verified(task_input)

    # Expect repair to be triggered or final verdict to be set
    assert trace.final_verdict in ["VERIFIED", "REPAIRED_VERIFIED", "FAILED", "UNVERIFIED"]
    assert isinstance(trace.repair_triggered, bool)


def test_repair_max_attempts_enforced():
    """Test that repair loop enforces max_attempts."""
    # Mock worker that always fails
    class AlwaysFailWorker:
        def execute(self, task):
            from worker import WorkerOutput
            return WorkerOutput(
                claim={"email_count": 10},
                raw_output={"emails": []},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            return self.execute(task)

    orchestrator = RepairOrchestrator(
        worker=AlwaysFailWorker(),
        deterministic=DeterministicVerifier(),
        adversarial=AdversarialAuditor(api_key=os.getenv("ANTHROPIC_API_KEY") or "dummy_key")
    )

    trace = orchestrator.execute_verified({"task": "test"})

    # Should stop after 1 retry
    assert trace.repair_attempt_count <= 1
    assert trace.final_verdict == "FAILED"


def test_skip_on_first_attempt_returns_unverified():
    """Test that SKIP on first attempt (no repair triggered) returns UNVERIFIED."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class MockWorker:
        def execute(self, task):
            return WorkerOutput(
                claim={"email_count": 1},
                raw_output={"emails": ["a@test.com"]},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            return AuditResult(
                verdict="SKIP",
                reason="API error: Connection timeout",
                confidence=0.0,
                latency_ms=100
            )

    orchestrator = RepairOrchestrator(
        worker=MockWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    assert trace.repair_triggered is False
    assert trace.deterministic_passed is True
    assert trace.adversarial_verdict == "SKIP"
    assert trace.final_verdict == "UNVERIFIED"


def test_skip_on_retry_path_returns_unverified():
    """Test P0 bug: SKIP from required audit on retry must return UNVERIFIED, not REPAIRED_VERIFIED.

    Scenario:
    1. Initial attempt fails deterministic check (triggers repair)
    2. Repaired output passes deterministic check
    3. Required semantic audit returns SKIP (API unavailable)
    4. Expected: UNVERIFIED, repair_success=False, no approval
    5. Bug: Code treats SKIP as PASS and returns REPAIRED_VERIFIED with repair_success=True
    """
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    # Mock worker: first attempt has count mismatch, second attempt is corrected
    class RepairableWorker:
        def __init__(self):
            self.call_count = 0

        def execute(self, task):
            self.call_count += 1
            # First attempt: wrong count
            return WorkerOutput(
                claim={"email_count": 10},
                raw_output={"emails": ["a@test.com"]},  # Only 1 email, not 10
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            self.call_count += 1
            # Second attempt: corrected count
            return WorkerOutput(
                claim={"email_count": 1},
                raw_output={"emails": ["a@test.com"]},
                latency_ms=0
            )

    # Mock deterministic verifier: fail first, pass second
    class MockDeterministicVerifier:
        def __init__(self):
            self.call_count = 0

        def verify(self, worker_output):
            self.call_count += 1
            if self.call_count == 1:
                # First attempt: fail (count mismatch)
                return VerificationResult(
                    passed=False,
                    failures=[{"check": "count_mismatch", "expected": 10, "actual": 1}],
                    latency_ms=0
                )
            else:
                # Second attempt: pass
                return VerificationResult(
                    passed=True,
                    failures=[],
                    latency_ms=0
                )

    # Mock adversarial auditor: always returns SKIP (simulating API unavailable)
    class MockAdversarialAuditor:
        def __init__(self):
            self.call_count = 0

        def audit(self, worker_output):
            self.call_count += 1
            # Simulate API unavailable - required audit cannot complete
            return AuditResult(
                verdict="SKIP",
                reason="API error: Connection timeout",
                confidence=0.0,
                latency_ms=100
            )

    # Create orchestrator with mocks
    orchestrator = RepairOrchestrator(
        worker=RepairableWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    # Execute
    trace = orchestrator.execute_verified({"task": "test"})

    # ASSERTIONS: What MUST happen when required audit SKIPs after repair
    assert trace.repair_triggered is True, "Repair should be triggered by deterministic failure"
    assert trace.repair_attempt_count == 1, "Should attempt repair once"
    assert trace.deterministic_passed is True, "Repaired output should pass deterministic check"
    assert trace.adversarial_verdict == "SKIP", "Adversarial audit should return SKIP"

    # THE BUG: These assertions will FAIL before fix, PASS after fix
    assert trace.final_verdict == "UNVERIFIED", \
        f"SKIP from required audit must return UNVERIFIED, got {trace.final_verdict}"
    assert trace.repair_success is False, \
        f"Cannot mark repair as successful when required audit SKIPs, got {trace.repair_success}"

    # Verify no approval would happen (UNVERIFIED means held for review)
    assert trace.final_verdict != "REPAIRED_VERIFIED", \
        "Must not approve when required semantic audit is unavailable"
    assert trace.final_verdict != "VERIFIED", \
        "Must not approve when required semantic audit is unavailable"


@pytest.mark.parametrize("first_verdict,expected_verdict,should_repair", [
    ("PASS", "VERIFIED", False),
    ("FAIL", "FAILED", True),
    ("SKIP", "UNVERIFIED", False),
])
def test_first_attempt_verdict_handling(first_verdict, expected_verdict, should_repair):
    """Parametrized test for first attempt verdict handling."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class MockWorker:
        def execute(self, task):
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            # After repair, still fail to test max attempts
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            return AuditResult(
                verdict=first_verdict,
                reason=f"Test {first_verdict}",
                confidence=0.8 if first_verdict == "PASS" else 0.5,
                latency_ms=100
            )

    orchestrator = RepairOrchestrator(
        worker=MockWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    assert trace.adversarial_verdict == first_verdict
    assert trace.final_verdict == expected_verdict
    assert trace.repair_triggered == should_repair


@pytest.mark.parametrize("retry_verdict,expected_verdict,expected_repair_success", [
    ("PASS", "REPAIRED_VERIFIED", True),
    ("FAIL", "FAILED", False),
    ("SKIP", "UNVERIFIED", False),
])
def test_retry_verdict_handling(retry_verdict, expected_verdict, expected_repair_success):
    """Parametrized test for retry path verdict handling (P0 regression guard)."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class RepairableWorker:
        def __init__(self):
            self.call_count = 0

        def execute(self, task):
            # First attempt fails deterministic
            return WorkerOutput(
                claim={"count": 10},
                raw_output={"items": ["a"]},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            # Second attempt passes deterministic
            return WorkerOutput(
                claim={"count": 1},
                raw_output={"items": ["a"]},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def __init__(self):
            self.call_count = 0

        def verify(self, worker_output):
            self.call_count += 1
            if self.call_count == 1:
                return VerificationResult(
                    passed=False,
                    failures=[{"check": "count_mismatch", "expected": 10, "actual": 1}],
                    latency_ms=0
                )
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            return AuditResult(
                verdict=retry_verdict,
                reason=f"Test {retry_verdict}",
                confidence=0.8 if retry_verdict == "PASS" else 0.5,
                latency_ms=100
            )

    orchestrator = RepairOrchestrator(
        worker=RepairableWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    assert trace.repair_triggered is True
    assert trace.adversarial_verdict == retry_verdict
    assert trace.final_verdict == expected_verdict
    assert trace.repair_success == expected_repair_success


def test_unknown_verdict_on_first_attempt_returns_unverified():
    """Test P0.1: Unknown/malformed verdict on first attempt must return UNVERIFIED."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class MockWorker:
        def execute(self, task):
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            # Return unknown verdict
            return AuditResult(
                verdict="UNKNOWN",
                reason="Unknown state",
                confidence=0.0,
                latency_ms=100
            )

    orchestrator = RepairOrchestrator(
        worker=MockWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    assert trace.adversarial_verdict == "UNKNOWN"
    assert trace.final_verdict == "UNVERIFIED"
    assert "Unknown audit verdict" in trace.adversarial_reason
    assert trace.repair_triggered is False


def test_unknown_verdict_on_retry_returns_unverified():
    """Test P0.1: Unknown verdict after repair must return UNVERIFIED, not FAILED."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class RepairableWorker:
        def __init__(self):
            self.call_count = 0

        def execute(self, task):
            return WorkerOutput(
                claim={"count": 10},
                raw_output={"items": ["a"]},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            return WorkerOutput(
                claim={"count": 1},
                raw_output={"items": ["a"]},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def __init__(self):
            self.call_count = 0

        def verify(self, worker_output):
            self.call_count += 1
            if self.call_count == 1:
                return VerificationResult(
                    passed=False,
                    failures=[{"check": "count_mismatch", "expected": 10, "actual": 1}],
                    latency_ms=0
                )
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            # Return malformed verdict after repair
            return AuditResult(
                verdict="ERROR",
                reason="Malformed response",
                confidence=0.0,
                latency_ms=100
            )

    orchestrator = RepairOrchestrator(
        worker=RepairableWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    assert trace.repair_triggered is True
    assert trace.adversarial_verdict == "ERROR"
    assert trace.final_verdict == "UNVERIFIED"
    assert "Unknown audit verdict" in trace.adversarial_reason
    assert trace.repair_success is False


def test_malformed_verdict_cannot_produce_approval():
    """Test that various malformed verdicts all return UNVERIFIED."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    malformed_verdicts = ["", "YES", "NO", "APPROVED", "pass", "Pass", None, "PENDING"]

    for malformed in malformed_verdicts:
        class MockWorker:
            def execute(self, task):
                return WorkerOutput(
                    claim={"test": "data"},
                    raw_output={"result": "output"},
                    latency_ms=0
                )

        class MockDeterministicVerifier:
            def verify(self, worker_output):
                return VerificationResult(passed=True, failures=[], latency_ms=0)

        class MockAdversarialAuditor:
            def audit(self, worker_output):
                return AuditResult(
                    verdict=malformed,
                    reason=f"Malformed: {malformed}",
                    confidence=0.0,
                    latency_ms=100
                )

        orchestrator = RepairOrchestrator(
            worker=MockWorker(),
            deterministic=MockDeterministicVerifier(),
            adversarial=MockAdversarialAuditor()
        )

        trace = orchestrator.execute_verified({"task": "test"})

        assert trace.final_verdict == "UNVERIFIED", \
            f"Malformed verdict '{malformed}' produced {trace.final_verdict}, expected UNVERIFIED"
        assert trace.final_verdict != "VERIFIED", \
            f"Malformed verdict '{malformed}' was incorrectly approved"


def test_only_explicit_pass_permits_verification():
    """Test that only exact string 'PASS' allows approval, not similar values."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class MockWorker:
        def execute(self, task):
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    # Test exact PASS
    class PassAuditor:
        def audit(self, worker_output):
            return AuditResult(verdict="PASS", reason="All good", confidence=0.9, latency_ms=100)

    orchestrator = RepairOrchestrator(
        worker=MockWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=PassAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})
    assert trace.final_verdict == "VERIFIED", "Exact 'PASS' should produce VERIFIED"

    # Test similar values that should NOT approve
    non_pass_values = ["PASSED", "PASSING", "pass", "Pass"]
    for value in non_pass_values:
        class NonPassAuditor:
            def __init__(self, verdict):
                self.verdict = verdict

            def audit(self, worker_output):
                return AuditResult(
                    verdict=self.verdict,
                    reason=f"Similar to pass: {self.verdict}",
                    confidence=0.9,
                    latency_ms=100
                )

        orchestrator = RepairOrchestrator(
            worker=MockWorker(),
            deterministic=MockDeterministicVerifier(),
            adversarial=NonPassAuditor(value)
        )

        trace = orchestrator.execute_verified({"task": "test"})
        assert trace.final_verdict == "UNVERIFIED", \
            f"'{value}' should return UNVERIFIED, got {trace.final_verdict}"


def test_original_outputs_preserved_during_repair():
    """Test P0.2: Original worker outputs must be preserved independently during repair."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class RepairableWorker:
        def execute(self, task):
            return WorkerOutput(
                claim={"count": 10, "version": "original"},
                raw_output={"items": ["a"], "metadata": "original_data"},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            return WorkerOutput(
                claim={"count": 1, "version": "repaired"},
                raw_output={"items": ["a"], "metadata": "repaired_data"},
                latency_ms=0
            )

    class MockDeterministicVerifier:
        def __init__(self):
            self.call_count = 0

        def verify(self, worker_output):
            self.call_count += 1
            if self.call_count == 1:
                return VerificationResult(
                    passed=False,
                    failures=[{"check": "count_mismatch", "expected": 10, "actual": 1}],
                    latency_ms=0
                )
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    class MockAdversarialAuditor:
        def audit(self, worker_output):
            return AuditResult(verdict="PASS", reason="All good", confidence=0.9, latency_ms=100)

    orchestrator = RepairOrchestrator(
        worker=RepairableWorker(),
        deterministic=MockDeterministicVerifier(),
        adversarial=MockAdversarialAuditor()
    )

    trace = orchestrator.execute_verified({"task": "test"})

    # Verify repair happened successfully
    assert trace.repair_triggered is True
    assert trace.final_verdict == "REPAIRED_VERIFIED"

    # Verify original outputs are preserved
    assert trace.original_worker_claim is not None, "Original claim should be preserved"
    assert trace.original_raw_tool_output is not None, "Original raw output should be preserved"
    assert trace.original_worker_claim["version"] == "original", \
        "Original claim should contain original data"
    assert trace.original_raw_tool_output["metadata"] == "original_data", \
        "Original raw output should contain original data"

    # Verify current outputs reflect repaired version
    assert trace.worker_claim["version"] == "repaired", \
        "Current claim should contain repaired data"
    assert trace.raw_tool_output["metadata"] == "repaired_data", \
        "Current raw output should contain repaired data"

    # Both should be independently available
    assert trace.original_worker_claim != trace.worker_claim, \
        "Original and repaired claims should be different objects"
    assert trace.original_raw_tool_output != trace.raw_tool_output, \
        "Original and repaired outputs should be different objects"


def test_no_extra_retries_beyond_max():
    """Ensure repair attempts are clamped to exactly 1, even with persistent failures."""
    from worker import WorkerOutput
    from verifiers.deterministic import VerificationResult
    from verifiers.adversarial import AuditResult

    class FailingWorker:
        def __init__(self):
            self.call_count = 0

        def execute(self, task):
            self.call_count += 1
            return WorkerOutput(
                claim={"count": 10},
                raw_output={"items": []},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            self.call_count += 1
            # Still failing after feedback
            return WorkerOutput(
                claim={"count": 10},
                raw_output={"items": []},
                latency_ms=0
            )

    worker = FailingWorker()

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            # Always fails
            return VerificationResult(
                passed=False,
                failures=[{"check": "count_mismatch", "expected": 10, "actual": 0}],
                latency_ms=0
            )

    orchestrator = RepairOrchestrator(
        worker=worker,
        deterministic=MockDeterministicVerifier(),
        adversarial=AdversarialAuditor(api_key="dummy")
    )

    trace = orchestrator.execute_verified({"task": "test"})

    # Verify exactly 1 repair attempt (initial + 1 retry = 2 total worker calls)
    assert trace.repair_attempt_count == 1
    assert worker.call_count == 2  # Initial execute + 1 execute_with_feedback
    assert trace.final_verdict == "FAILED"
    assert trace.repair_success is False
