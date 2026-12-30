"""Integration tests for adversarial auditor response parsing.

Tests use the REAL parser and REAL orchestrator while mocking only
the external Anthropic API provider.
"""
import pytest
from unittest.mock import Mock, patch
from repair import RepairOrchestrator
from worker import WorkerAgent, WorkerOutput
from verifiers.deterministic import DeterministicVerifier
from verifiers.adversarial import AdversarialAuditor


class MockAnthropicClient:
    """Mock Anthropic client that returns controlled responses."""

    def __init__(self, response_text: str, input_tokens: int = 100, output_tokens: int = 50):
        self.response_text = response_text
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens

    def messages_create(self, **kwargs):
        """Mock messages.create() method."""
        mock_response = Mock()
        mock_response.content = [Mock(text=self.response_text)]
        mock_response.usage = Mock(input_tokens=self.input_tokens, output_tokens=self.output_tokens)
        return mock_response


def test_valid_complete_pass_response():
    """Test valid complete PASS response."""
    mock_response = '{"verdict": "PASS", "reason": "No semantic issues detected", "confidence": 0.95}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "PASS"
        assert result.reason == "No semantic issues detected"
        assert result.confidence == 0.95


def test_valid_complete_fail_response():
    """Test valid complete FAIL response."""
    mock_response = '{"verdict": "FAIL", "reason": "Found semantic contradiction", "confidence": 0.87}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "FAIL"
        assert result.reason == "Found semantic contradiction"
        assert result.confidence == 0.87


def test_pass_without_required_fields():
    """Test PASS response missing required fields returns SKIP."""
    # Missing reason and confidence
    mock_response = '{"verdict": "PASS"}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        # Must return SKIP, not PASS
        assert result.verdict == "SKIP"
        assert "missing required 'reason' field" in result.reason.lower()
        assert result.confidence == 0.0


def test_empty_json_object():
    """Test empty JSON object returns SKIP."""
    mock_response = '{}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "missing required 'verdict' field" in result.reason.lower()


def test_unknown_verdict():
    """Test unknown verdict returns SKIP, not FAIL."""
    mock_response = '{"verdict": "MAYBE", "reason": "Uncertain", "confidence": 0.5}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        # Must return SKIP, not FAIL (to avoid unnecessary repair)
        assert result.verdict == "SKIP"
        assert "unknown verdict" in result.reason.lower()
        assert "MAYBE" in result.reason


def test_invalid_json():
    """Test invalid JSON returns SKIP."""
    mock_response = 'This is not JSON at all!'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "not valid json" in result.reason.lower()


def test_null_confidence():
    """Test null confidence returns SKIP."""
    mock_response = '{"verdict": "PASS", "reason": "Looks good", "confidence": null}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "confidence" in result.reason.lower()


def test_out_of_range_confidence():
    """Test out-of-range confidence returns SKIP."""
    # Confidence > 1.0
    mock_response = '{"verdict": "PASS", "reason": "Looks good", "confidence": 1.5}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "outside valid range" in result.reason.lower()


def test_non_finite_confidence():
    """Test non-finite confidence (NaN, Infinity) returns SKIP."""
    # Test with string "NaN"
    mock_response = '{"verdict": "PASS", "reason": "Looks good", "confidence": "NaN"}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "confidence" in result.reason.lower()


def test_empty_reason():
    """Test empty reason string returns SKIP."""
    mock_response = '{"verdict": "PASS", "reason": "", "confidence": 0.9}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "empty reason" in result.reason.lower()


def test_missing_verdict():
    """Test response missing verdict field returns SKIP."""
    mock_response = '{"reason": "Some reason", "confidence": 0.8}'

    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text=mock_response)],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        worker_output = WorkerOutput(
            claim={"test": "data"},
            raw_output={"result": "output"},
            latency_ms=0
        )

        result = auditor.audit(worker_output)

        assert result.verdict == "SKIP"
        assert "missing required 'verdict' field" in result.reason.lower()


def test_malformed_response_after_repair():
    """Test that malformed response after repair returns UNVERIFIED, not triggers second repair."""
    from verifiers.deterministic import VerificationResult

    # Mock worker that fails deterministic check first time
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

    # Mock deterministic verifier: fail first, pass second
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

    # Create real auditor with mocked client returning invalid JSON
    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text='Invalid JSON!')],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        orchestrator = RepairOrchestrator(
            worker=RepairableWorker(),
            deterministic=MockDeterministicVerifier(),
            adversarial=auditor
        )

        trace = orchestrator.execute_verified({"task": "test"})

        # Must return UNVERIFIED (not trigger second repair)
        assert trace.repair_triggered is True
        assert trace.repair_attempt_count == 1  # Only one repair attempt
        assert trace.adversarial_verdict == "SKIP"  # Invalid JSON → SKIP
        assert trace.final_verdict == "UNVERIFIED"  # SKIP → UNVERIFIED
        assert trace.repair_success is False


def test_integration_incomplete_pass_does_not_approve():
    """Integration test: Incomplete PASS response must not approve output."""
    from verifiers.deterministic import VerificationResult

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

    # Create real auditor with incomplete PASS response
    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        # Missing reason and confidence
        mock_messages.create.return_value = Mock(
            content=[Mock(text='{"verdict": "PASS"}')],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        orchestrator = RepairOrchestrator(
            worker=MockWorker(),
            deterministic=MockDeterministicVerifier(),
            adversarial=auditor
        )

        trace = orchestrator.execute_verified({"task": "test"})

        # Incomplete PASS must not approve
        assert trace.deterministic_passed is True
        assert trace.adversarial_verdict == "SKIP"
        assert trace.final_verdict == "UNVERIFIED"
        assert trace.final_verdict != "VERIFIED"
        assert trace.final_verdict != "REPAIRED_VERIFIED"


def test_integration_unknown_verdict_does_not_trigger_repair():
    """Integration test: Unknown verdict returns SKIP/UNVERIFIED, not FAIL (which triggers repair)."""
    from verifiers.deterministic import VerificationResult

    class MockWorker:
        def __init__(self):
            self.feedback_called = False

        def execute(self, task):
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

        def execute_with_feedback(self, task, feedback):
            self.feedback_called = True
            return WorkerOutput(
                claim={"test": "data"},
                raw_output={"result": "output"},
                latency_ms=0
            )

    worker = MockWorker()

    class MockDeterministicVerifier:
        def verify(self, worker_output):
            return VerificationResult(passed=True, failures=[], latency_ms=0)

    # Create real auditor with unknown verdict
    auditor = AdversarialAuditor(api_key="test_key")
    with patch.object(auditor.client, 'messages') as mock_messages:
        mock_messages.create.return_value = Mock(
            content=[Mock(text='{"verdict": "UNKNOWN", "reason": "Not sure", "confidence": 0.5}')],
            usage=Mock(input_tokens=100, output_tokens=50)
        )

        orchestrator = RepairOrchestrator(
            worker=worker,
            deterministic=MockDeterministicVerifier(),
            adversarial=auditor
        )

        trace = orchestrator.execute_verified({"task": "test"})

        # Unknown verdict must NOT trigger repair
        assert trace.repair_triggered is False
        assert worker.feedback_called is False
        assert trace.adversarial_verdict == "SKIP"
        assert trace.final_verdict == "UNVERIFIED"
