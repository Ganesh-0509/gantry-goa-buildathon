"""Invoice-specific deterministic verification checks."""
import time
from collections import Counter
from typing import Any
from pydantic import BaseModel


class Invoice(BaseModel):
    """Invoice record model."""
    invoice_id: str
    amount_paise: int  # Amount in paise (₹10,000 = 1000000 paise)
    description: str = ""
    vendor: str = ""


class VerificationResult(BaseModel):
    """Result from deterministic verification."""
    passed: bool
    failures: list[dict[str, Any]]
    latency_ms: int


class InvoiceVerifier:
    """Deterministic verification for invoice reconciliation.

    Performs checks against independent trusted source:
    1. Record count match
    2. Total amount match (in paise)
    3. ID multiplicity (detect duplicates)
    4. Missing IDs (in trusted but not in candidate)
    5. Unexpected IDs (in candidate but not in trusted)
    6. Per-ID amount reconciliation
    """

    def verify(self, candidate: list[dict], trusted: list[dict]) -> VerificationResult:
        """Verify candidate invoices against trusted source.

        Args:
            candidate: List of invoice dicts from agent output
            trusted: List of invoice dicts from independent source

        Returns:
            VerificationResult with passed status, failures, and latency
        """
        start_time = time.time()
        failures = []

        # Parse invoices
        candidate_invoices = [Invoice(**inv) for inv in candidate]
        trusted_invoices = [Invoice(**inv) for inv in trusted]

        # Check 1: Record count match
        if len(candidate_invoices) != len(trusted_invoices):
            failures.append({
                "check": "count_mismatch",
                "expected": len(trusted_invoices),
                "actual": len(candidate_invoices),
                "message": f"Expected {len(trusted_invoices)} invoices, got {len(candidate_invoices)}"
            })

        # Check 2: Total amount match (integer paise)
        candidate_total = sum(inv.amount_paise for inv in candidate_invoices)
        trusted_total = sum(inv.amount_paise for inv in trusted_invoices)

        if candidate_total != trusted_total:
            failures.append({
                "check": "amount_mismatch",
                "expected": trusted_total,
                "actual": candidate_total,
                "message": f"Total amount mismatch: expected ₹{trusted_total/100000:.2f}, got ₹{candidate_total/100000:.2f}"
            })

        # Check 3: ID multiplicity (detect duplicates)
        candidate_ids = Counter(inv.invoice_id for inv in candidate_invoices)
        trusted_ids = Counter(inv.invoice_id for inv in trusted_invoices)

        # Duplicates in candidate
        duplicates = [id for id, count in candidate_ids.items() if count > 1]
        if duplicates:
            failures.append({
                "check": "duplicate_ids",
                "ids": duplicates,
                "message": f"Duplicate invoice IDs found: {', '.join(duplicates)}"
            })

        # Check 4: Missing IDs (in trusted but not in candidate)
        missing = [id for id in trusted_ids if id not in candidate_ids]
        if missing:
            failures.append({
                "check": "missing_ids",
                "ids": missing,
                "message": f"Missing invoice IDs: {', '.join(missing)}"
            })

        # Check 5: Unexpected IDs (in candidate but not in trusted)
        unexpected = [id for id in candidate_ids if id not in trusted_ids]
        if unexpected:
            failures.append({
                "check": "unexpected_ids",
                "ids": unexpected,
                "message": f"Unexpected invoice IDs: {', '.join(unexpected)}"
            })

        # Check 6: Amount reconciliation per ID
        # Only check IDs that exist in both (already reported if missing/unexpected)
        common_ids = set(candidate_ids.keys()) & set(trusted_ids.keys())

        for invoice_id in common_ids:
            # Get first occurrence (in case of duplicates, already reported)
            cand_inv = next(inv for inv in candidate_invoices if inv.invoice_id == invoice_id)
            trust_inv = next(inv for inv in trusted_invoices if inv.invoice_id == invoice_id)

            if cand_inv.amount_paise != trust_inv.amount_paise:
                failures.append({
                    "check": "amount_mismatch_per_id",
                    "id": invoice_id,
                    "expected": trust_inv.amount_paise,
                    "actual": cand_inv.amount_paise,
                    "message": f"Amount mismatch for {invoice_id}: expected ₹{trust_inv.amount_paise/100000:.2f}, got ₹{cand_inv.amount_paise/100000:.2f}"
                })

        # Calculate latency (ensure at least 1ms)
        latency_ms = max(1, int((time.time() - start_time) * 1000))

        # Verification passes only if no failures
        return VerificationResult(
            passed=len(failures) == 0,
            failures=failures,
            latency_ms=latency_ms
        )
