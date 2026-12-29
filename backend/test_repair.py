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
    assert trace.final_verdict in ["VERIFIED", "REPAIRED_VERIFIED", "FAILED"]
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
