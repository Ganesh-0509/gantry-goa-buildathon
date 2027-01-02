"""Release service for controlled output authorization.

KEY PRINCIPLE: Even verified outputs may be unsafe to release.

Example:
- Invoices INV-101, 102, 103, 104 pass verification
- But INV-103 already exists in ledger (manual entry by reviewer)
- Release must be HELD to prevent duplicate write

This service:
1. Only releases VERIFIED or REPAIRED_VERIFIED outputs
2. Simulates import to detect conflicts
3. Blocks release if conflicts detected
4. Commits only after simulation passes
"""
from typing import Optional
from models import InvoiceVerificationResult, Invoice
from sandbox_ledger import SandboxLedger


class ReleaseService:
    """Controls release of verified outputs to sandbox ledger.

    Safety workflow:
    1. Check verification passed
    2. Simulate import (detect conflicts)
    3. If conflicts: HOLD and report
    4. If clean: Commit and return receipt
    """

    def __init__(self, ledger: SandboxLedger):
        """Initialize release service with sandbox ledger.

        Args:
            ledger: SandboxLedger instance to write to
        """
        self.ledger = ledger

    async def release(
        self,
        verification_result: InvoiceVerificationResult,
        request_id: str
    ) -> dict:
        """Attempt to release verified invoices to ledger.

        Workflow:
        1. Check final_verdict is VERIFIED or REPAIRED_VERIFIED
        2. Simulate import to detect conflicts
        3. If conflicts: HOLD release, return reason
        4. If clean: Commit to ledger, return receipt

        Args:
            verification_result: Result from invoice verification
            request_id: Unique request identifier

        Returns:
            {
                "released": bool,
                "reason": str (if not released),
                "conflicts": list[str] (if conflicts detected),
                "receipt": dict (if released),
                "written": int
            }
        """
        # Gate 1: Only release verified outputs
        if verification_result.final_verdict not in ["VERIFIED", "REPAIRED_VERIFIED"]:
            return {
                "released": False,
                "reason": f"Verification failed: {verification_result.final_verdict}",
                "detail": verification_result.adversarial_reason or "No reason provided",
                "written": 0
            }

        # Gate 1.5: Check idempotency BEFORE simulation
        # (Simulation would detect conflicts for already-committed invoices)
        existing_log = next(
            (log for log in self.ledger.transaction_log if log["request_id"] == request_id),
            None
        )

        if existing_log and existing_log.get("committed"):
            return {
                "released": True,
                "receipt": existing_log["receipt"],
                "written": existing_log["receipt"]["written"],
                "simulation": {"skipped": "Request already processed"},
                "verdict_was": verification_result.final_verdict,
                "idempotent": True,
                "message": "Request already processed, returning cached receipt"
            }

        # Gate 2: Simulate import (detect conflicts)
        invoices_to_release = verification_result.final_candidate
        simulation = self.ledger.simulate_import(invoices_to_release, request_id)

        # Gate 3: Check for conflicts
        if simulation["conflicts"]:
            return {
                "released": False,
                "reason": f"Pre-existing records detected: {', '.join(simulation['conflicts'])}. Would create duplicates.",
                "conflicts": simulation["conflicts"],
                "simulation": simulation,
                "written": 0,
                "verdict_was": verification_result.final_verdict,
                "message": "Even verified outputs blocked by conflict detection"
            }

        # Gate 4: Commit to ledger
        receipt = self.ledger.commit_import(
            invoices_to_release,
            request_id,
            simulation["simulation_id"]
        )

        # Check if commit succeeded
        if receipt["status"] == "REJECTED":
            return {
                "released": False,
                "reason": receipt["reason"],
                "receipt": receipt,
                "written": 0
            }

        # Handle DUPLICATE_REQUEST (idempotent - already committed)
        if receipt["status"] == "DUPLICATE_REQUEST":
            return {
                "released": True,
                "receipt": receipt,
                "written": receipt["written"],
                "simulation": simulation,
                "verdict_was": verification_result.final_verdict,
                "idempotent": True,
                "message": "Request already processed, returning cached receipt"
            }

        return {
            "released": True,
            "receipt": receipt,
            "written": receipt["written"],
            "simulation": simulation,
            "verdict_was": verification_result.final_verdict
        }

    def get_ledger_state(self) -> dict:
        """Get current sandbox ledger state.

        Returns:
            {
                "entries": list[Invoice],
                "count": int,
                "transaction_log": list[dict]
            }
        """
        return {
            "entries": [inv.dict() for inv in self.ledger.get_all_invoices()],
            "count": self.ledger.count(),
            "transaction_log": self.ledger.get_transaction_log()
        }

    def reset_ledger(self) -> dict:
        """Reset sandbox ledger to empty state.

        Used for demo purposes to start fresh.

        Returns:
            {"reset": True, "message": str}
        """
        self.ledger.reset()
        return {
            "reset": True,
            "message": "Sandbox ledger reset to empty state"
        }
