"""Layer 1: Deterministic verification checks."""
import time
import re
from typing import Any
from pydantic import BaseModel


class VerificationResult(BaseModel):
    """Result from deterministic verification."""

    passed: bool
    failures: list[dict[str, Any]]
    latency_ms: int


class DeterministicVerifier:
    """Deterministic verification layer for agent outputs.

    Performs three checks:
    1. Schema validation: Check raw_output has required keys
    2. Count match: claim["email_count"] == len(raw_output["emails"])
    3. Regex validation: Each email matches valid email pattern
    """

    # Strict email validation pattern (anchored)
    EMAIL_PATTERN = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    def verify(self, worker_output: dict) -> VerificationResult:
        """Verify worker output with deterministic checks.

        Args:
            worker_output: WorkerOutput dict with claim, raw_output, latency_ms

        Returns:
            VerificationResult with passed status, failures list, and latency
        """
        start_time = time.time()
        failures = []

        claim = worker_output.get("claim", {}) if isinstance(worker_output, dict) else worker_output.claim
        raw_output = worker_output.get("raw_output", {}) if isinstance(worker_output, dict) else worker_output.raw_output

        # Check 1: Schema validation
        if "emails" not in raw_output:
            failures.append({
                "check": "schema_invalid",
                "field": "emails",
                "message": "Missing required key 'emails' in raw_output"
            })
            # Cannot proceed with other checks if schema is invalid
            latency_ms = max(1, int((time.time() - start_time) * 1000))
            return VerificationResult(
                passed=False,
                failures=failures,
                latency_ms=latency_ms
            )

        # Check 2: Count match
        expected_count = claim.get("email_count", 0)
        actual_count = len(raw_output["emails"])

        if expected_count != actual_count:
            failures.append({
                "check": "count_mismatch",
                "expected": expected_count,
                "actual": actual_count,
                "message": f"Claim says {expected_count} emails, but raw_output has {actual_count}"
            })

        # Check 3: Regex validation for each email
        emails = raw_output["emails"]
        for idx, email in enumerate(emails):
            if not re.fullmatch(self.EMAIL_PATTERN, email):
                failures.append({
                    "check": "regex_invalid",
                    "index": idx,
                    "email": email,
                    "message": f"Email '{email}' does not match valid email pattern"
                })

        # Calculate latency (ensure at least 1ms)
        latency_ms = max(1, int((time.time() - start_time) * 1000))

        # Verification passes only if no failures
        return VerificationResult(
            passed=len(failures) == 0,
            failures=failures,
            latency_ms=latency_ms
        )
