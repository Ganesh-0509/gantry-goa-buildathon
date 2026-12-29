"""Tests for Layer 1 deterministic verification."""
import pytest
from worker import WorkerOutput
from verifiers.deterministic import DeterministicVerifier, VerificationResult


def test_deterministic_verify_count_mismatch():
    """Test that count mismatch is detected."""
    verifier = DeterministicVerifier()

    worker_output = WorkerOutput(
        claim={"email_count": 10},
        raw_output={"emails": ["a@b.com", "c@d.com"]},  # Only 2, not 10
        latency_ms=100
    )

    result = verifier.verify(worker_output)

    assert result.passed == False
    assert len(result.failures) == 1
    assert result.failures[0]["check"] == "count_mismatch"
    assert result.failures[0]["expected"] == 10
    assert result.failures[0]["actual"] == 2


def test_deterministic_verify_invalid_email_format():
    """Test that invalid email format is detected."""
    verifier = DeterministicVerifier()

    worker_output = WorkerOutput(
        claim={"email_count": 2},
        raw_output={"emails": ["valid@example.com", "invalid@"]},
        latency_ms=100
    )

    result = verifier.verify(worker_output)

    assert result.passed == False
    assert any(f["check"] == "regex_invalid" for f in result.failures)


def test_deterministic_verify_schema_missing_key():
    """Test that missing schema key is detected."""
    verifier = DeterministicVerifier()

    worker_output = WorkerOutput(
        claim={"email_count": 5},
        raw_output={"data": ["a@b.com"]},  # Missing 'emails' key
        latency_ms=100
    )

    result = verifier.verify(worker_output)

    assert result.passed == False
    assert any(f["check"] == "schema_invalid" for f in result.failures)


def test_deterministic_verify_all_pass():
    """Test that valid output passes all checks."""
    verifier = DeterministicVerifier()

    worker_output = WorkerOutput(
        claim={"email_count": 2},
        raw_output={"emails": ["valid@example.com", "another@test.org"]},
        latency_ms=100
    )

    result = verifier.verify(worker_output)

    assert result.passed == True
    assert len(result.failures) == 0
    assert result.latency_ms > 0
