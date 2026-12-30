"""Self-repair orchestration for Gantry.

Orchestrates the full verification flow:
Worker → Layer 1 → Layer 2 → Self-Repair (if needed) → Re-verify
"""
import time
from typing import Optional
from models import ExecutionTrace
from worker import WorkerAgent
from verifiers.deterministic import DeterministicVerifier
from verifiers.adversarial import AdversarialAuditor


class RepairOrchestrator:
    """Orchestrates agent execution with verification and self-repair.

    Flow:
    1. Worker executes initial task
    2. Run Layer 1 (deterministic) verification
    3. If Layer 1 fails → trigger repair (skip Layer 2)
    4. If Layer 1 passes → run Layer 2 (adversarial)
    5. If Layer 2 fails → trigger repair
    6. Repair: Format feedback, call worker.execute_with_feedback()
    7. Re-verify (Layer 1 + Layer 2)
    8. Max 1 retry, then return FINAL_FAILURE
    """

    MAX_REPAIR_ATTEMPTS = 1

    def __init__(
        self,
        worker: WorkerAgent,
        deterministic: DeterministicVerifier,
        adversarial: AdversarialAuditor
    ):
        """Initialize repair orchestrator.

        Args:
            worker: Worker agent to execute tasks
            deterministic: Layer 1 deterministic verifier
            adversarial: Layer 2 adversarial auditor
        """
        self.worker = worker
        self.deterministic = deterministic
        self.adversarial = adversarial

    def execute_verified(self, task_input: dict) -> ExecutionTrace:
        """Execute task with full verification and repair loop.

        Args:
            task_input: Task input dict (task type, parameters)

        Returns:
            ExecutionTrace with full execution and verification results
        """
        execution_start = time.time()

        # Initialize trace
        trace = ExecutionTrace(
            task_type=task_input.get("task", "unknown"),
            task_input=task_input,
            final_verdict="FAILED"  # Default to FAILED
        )

        # Step 1: Initial worker execution
        worker_output = self.worker.execute(task_input)

        # Store worker results
        trace.worker_claim = worker_output.claim
        trace.raw_tool_output = worker_output.raw_output
        trace.worker_latency_ms = worker_output.latency_ms

        # Check for worker errors
        if "error" in worker_output.raw_output:
            trace.final_verdict = "FAILED"
            trace.total_latency_ms = int((time.time() - execution_start) * 1000)
            return trace

        # Step 2: Layer 1 verification
        layer1_result = self.deterministic.verify(worker_output)
        trace.deterministic_passed = layer1_result.passed
        trace.deterministic_failures = layer1_result.failures
        trace.deterministic_latency_ms = layer1_result.latency_ms

        # If Layer 1 fails, trigger repair
        if not layer1_result.passed:
            return self._handle_repair(task_input, trace, worker_output, "layer1", execution_start)

        # Step 3: Layer 2 verification (only if Layer 1 passed)
        layer2_result = self.adversarial.audit(worker_output)
        trace.adversarial_verdict = layer2_result.verdict
        trace.adversarial_reason = layer2_result.reason
        trace.adversarial_confidence = layer2_result.confidence
        trace.adversarial_latency_ms = layer2_result.latency_ms
        trace.adversarial_tokens_used = layer2_result.tokens_used
        trace.adversarial_cost_usd = layer2_result.cost_usd

        # If Layer 2 fails, trigger repair
        if layer2_result.verdict == "FAIL":
            return self._handle_repair(task_input, trace, worker_output, "layer2", execution_start)

        # If Layer 2 skipped (API error), mark as UNVERIFIED - cannot approve without required audit
        if layer2_result.verdict == "SKIP":
            trace.final_verdict = "UNVERIFIED"
            trace.adversarial_reason = "Required semantic audit could not complete (API unavailable or error)"
            trace.total_latency_ms = int((time.time() - execution_start) * 1000)
            trace.total_cost_usd = layer2_result.cost_usd or 0.0
            return trace

        # Only explicit PASS allows approval
        if layer2_result.verdict == "PASS":
            trace.final_verdict = "VERIFIED"
            trace.total_latency_ms = int((time.time() - execution_start) * 1000)
            trace.total_cost_usd = layer2_result.cost_usd or 0.0
            return trace

        # Unknown/malformed verdict - cannot approve
        trace.final_verdict = "UNVERIFIED"
        trace.adversarial_reason = f"Unknown audit verdict '{layer2_result.verdict}' - cannot approve"
        trace.total_latency_ms = int((time.time() - execution_start) * 1000)
        trace.total_cost_usd = layer2_result.cost_usd or 0.0
        return trace

    def _handle_repair(
        self,
        task_input: dict,
        trace: ExecutionTrace,
        original_output,
        failed_layer: str,
        execution_start: float
    ) -> ExecutionTrace:
        """Handle repair loop when verification fails.

        Args:
            task_input: Original task input
            trace: Current execution trace
            original_output: Original worker output
            failed_layer: Which layer failed ("layer1" or "layer2")
            execution_start: Start time of execution

        Returns:
            Updated ExecutionTrace with repair results
        """
        # Mark repair as triggered
        trace.repair_triggered = True
        trace.repair_attempt_count = 0

        # Format feedback based on which layer failed
        if failed_layer == "layer1":
            feedback = self._format_layer1_feedback(trace.deterministic_failures)
        else:  # layer2
            feedback = self._format_layer2_feedback(
                trace.adversarial_reason,
                trace.adversarial_confidence
            )

        trace.repair_feedback = feedback

        # Attempt repair (max 1 retry)
        for attempt in range(self.MAX_REPAIR_ATTEMPTS):
            trace.repair_attempt_count = attempt + 1

            # Execute with feedback
            repaired_output = self.worker.execute_with_feedback(task_input, feedback)

            # Preserve original outputs before overwriting (audit trail requirement)
            if attempt == 0:  # Only save original on first repair attempt
                trace.original_worker_claim = trace.worker_claim
                trace.original_raw_tool_output = trace.raw_tool_output

            # Update trace with repaired worker output
            trace.worker_claim = repaired_output.claim
            trace.raw_tool_output = repaired_output.raw_output

            # Re-verify with Layer 1
            layer1_result = self.deterministic.verify(repaired_output)
            trace.deterministic_passed = layer1_result.passed
            trace.deterministic_failures = layer1_result.failures

            if not layer1_result.passed:
                # Repair failed Layer 1 again
                continue

            # Re-verify with Layer 2
            layer2_result = self.adversarial.audit(repaired_output)
            trace.adversarial_verdict = layer2_result.verdict
            trace.adversarial_reason = layer2_result.reason
            trace.adversarial_confidence = layer2_result.confidence
            trace.adversarial_tokens_used = (
                trace.adversarial_tokens_used or 0
            ) + (layer2_result.tokens_used or 0)
            trace.adversarial_cost_usd = (
                trace.adversarial_cost_usd or 0.0
            ) + (layer2_result.cost_usd or 0.0)

            # Check Layer 2 result - only explicit PASS allows approval
            if layer2_result.verdict == "SKIP":
                # Required audit could not complete - cannot approve
                trace.repair_success = False
                trace.final_verdict = "UNVERIFIED"
                trace.adversarial_reason = "Required semantic audit could not complete after repair (API unavailable or error)"
                trace.total_latency_ms = int((time.time() - execution_start) * 1000)
                trace.total_cost_usd = trace.adversarial_cost_usd or 0.0
                return trace

            if layer2_result.verdict == "PASS":
                # Repair successful!
                trace.repair_success = True
                trace.final_verdict = "REPAIRED_VERIFIED"
                trace.total_latency_ms = int((time.time() - execution_start) * 1000)
                trace.total_cost_usd = trace.adversarial_cost_usd or 0.0
                return trace

            if layer2_result.verdict == "FAIL":
                # Layer 2 still failing, continue loop for another repair attempt
                continue

            # Unknown/malformed verdict after repair - cannot approve
            trace.repair_success = False
            trace.final_verdict = "UNVERIFIED"
            trace.adversarial_reason = f"Unknown audit verdict '{layer2_result.verdict}' after repair - cannot approve"
            trace.total_latency_ms = int((time.time() - execution_start) * 1000)
            trace.total_cost_usd = trace.adversarial_cost_usd or 0.0
            return trace

        # Max attempts reached, repair failed
        trace.repair_success = False
        trace.final_verdict = "FAILED"
        trace.total_latency_ms = int((time.time() - execution_start) * 1000)
        trace.total_cost_usd = trace.adversarial_cost_usd or 0.0
        return trace

    def _format_layer1_feedback(self, failures: Optional[list]) -> str:
        """Format feedback from Layer 1 deterministic failures.

        Args:
            failures: List of failure dicts from Layer 1

        Returns:
            Human-readable feedback string
        """
        if not failures:
            return "Unknown deterministic failure"

        feedback_parts = []
        for failure in failures:
            check = failure.get("check", "unknown")
            if check == "count_mismatch":
                feedback_parts.append(
                    f"Count mismatch: claimed {failure['expected']} but found {failure['actual']}"
                )
            elif check == "regex_invalid":
                feedback_parts.append(
                    f"Invalid format: '{failure.get('email', 'item')}' does not match required pattern"
                )
            elif check == "schema_invalid":
                feedback_parts.append(
                    f"Schema error: missing required field '{failure.get('field', 'unknown')}'"
                )
            else:
                feedback_parts.append(f"Check '{check}' failed: {failure.get('message', '')}")

        return "; ".join(feedback_parts)

    def _format_layer2_feedback(self, reason: Optional[str], confidence: Optional[float]) -> str:
        """Format feedback from Layer 2 adversarial audit.

        Args:
            reason: Failure reason from Layer 2
            confidence: Confidence score from Layer 2

        Returns:
            Human-readable feedback string
        """
        if not reason:
            return "Adversarial audit detected semantic issues"

        confidence_pct = int((confidence or 0.5) * 100)
        return f"Semantic issue detected (confidence: {confidence_pct}%): {reason}"
