"""Tests for Layer 2 adversarial LLM auditor."""
import os
import pytest
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from worker import WorkerOutput


@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="API key not set")
def test_adversarial_audit_catches_semantic_error():
    """Test that adversarial auditor catches semantic errors like phone numbers instead of emails."""
    from verifiers.adversarial import AdversarialAuditor

    auditor = AdversarialAuditor(api_key=os.getenv("ANTHROPIC_API_KEY"))

    # Worker claims 5 emails, but raw output has phone numbers
    worker_output = WorkerOutput(
        claim={"email_count": 5, "task": "extract emails"},
        raw_output={"emails": ["+1234567890", "+9876543210", "123-456-7890"]},
        latency_ms=100
    )

    result = auditor.audit(worker_output)

    assert result.verdict == "FAIL"
    assert "email" in result.reason.lower() or "phone" in result.reason.lower()
    assert result.confidence is not None
    assert result.latency_ms > 0


@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="API key not set")
def test_adversarial_audit_passes_valid_output():
    """Test that adversarial auditor passes valid email extraction."""
    from verifiers.adversarial import AdversarialAuditor

    auditor = AdversarialAuditor(api_key=os.getenv("ANTHROPIC_API_KEY"))

    # Valid email extraction
    worker_output = WorkerOutput(
        claim={"email_count": 2, "task": "extract emails"},
        raw_output={"emails": ["john@example.com", "jane@test.org"]},
        latency_ms=100
    )

    result = auditor.audit(worker_output)

    assert result.verdict == "PASS"
    assert result.reason is not None
    assert result.confidence is not None
    assert result.latency_ms > 0


def test_adversarial_audit_api_failure():
    """Test graceful degradation when API fails."""
    from verifiers.adversarial import AdversarialAuditor

    auditor = AdversarialAuditor(api_key="invalid_key_12345")

    worker_output = WorkerOutput(
        claim={"email_count": 2},
        raw_output={"emails": ["a@b.com", "c@d.com"]},
        latency_ms=100
    )

    result = auditor.audit(worker_output)

    # Should not crash, should return SKIP verdict
    assert result.verdict == "SKIP"
    assert "api error" in result.reason.lower() or "failed" in result.reason.lower()
    assert result.latency_ms >= 0


def test_adversarial_audit_empty_output():
    """Test handling of empty worker output."""
    from verifiers.adversarial import AdversarialAuditor

    # Test with no API key - should still handle gracefully
    auditor = AdversarialAuditor(api_key="test_key")

    worker_output = WorkerOutput(
        claim={"email_count": 0},
        raw_output={"emails": []},
        latency_ms=50
    )

    result = auditor.audit(worker_output)

    # Should handle empty output without crashing
    assert result.verdict in ["PASS", "FAIL", "SKIP"]
    assert result.reason is not None
