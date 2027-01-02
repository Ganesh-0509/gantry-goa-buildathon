"""Sandbox ledger for demonstrating duplicate prevention.

This in-memory ledger simulates a production database to prove that:
1. Pre-execution simulation detects conflicts
2. Only verified outputs can be released
3. Idempotent commits prevent duplicate writes
"""
from typing import Optional
from models import Invoice


class SandboxLedger:
    """In-memory ledger for invoice demonstration.

    Provides:
    - simulate_import(): Trial run to detect conflicts (no writes)
    - commit_import(): Actual write after simulation passes
    - Idempotency: Same request_id returns cached receipt
    """

    def __init__(self):
        """Initialize empty ledger."""
        self.entries: dict[str, Invoice] = {}  # invoice_id -> Invoice
        self.transaction_log: list[dict] = []

    def simulate_import(self, invoices: list[Invoice], request_id: str) -> dict:
        """Simulate importing invoices WITHOUT committing.

        This is the KEY to duplicate prevention:
        - Check if any invoice_id already exists
        - Return conflicts WITHOUT writing
        - Caller decides whether to proceed

        Args:
            invoices: List of invoices to import
            request_id: Unique request identifier

        Returns:
            {
                "conflicts": list[str],  # Invoice IDs that already exist
                "would_write": int,      # Number of new records
                "simulation_id": str
            }
        """
        conflicts = [inv.invoice_id for inv in invoices if inv.invoice_id in self.entries]
        would_write = len([inv for inv in invoices if inv.invoice_id not in self.entries])

        return {
            "conflicts": conflicts,
            "would_write": would_write,
            "simulation_id": f"sim_{request_id}",
            "simulated": True
        }

    def commit_import(self, invoices: list[Invoice], request_id: str, simulation_id: str) -> dict:
        """Actually commit invoices to ledger.

        Safety gates:
        1. Idempotency: Check if request_id already processed
        2. Conflict check: Verify no conflicts (should have been caught in simulation)
        3. Write: Add invoices to ledger
        4. Receipt: Return transaction receipt

        Args:
            invoices: List of invoices to commit
            request_id: Unique request identifier
            simulation_id: Simulation ID from simulate_import()

        Returns:
            {
                "status": "COMMITTED" | "REJECTED" | "DUPLICATE_REQUEST",
                "reason": str (if rejected),
                "written": int,
                "request_id": str,
                "simulation_id": str
            }
        """
        # Check 1: Idempotency - has this request_id been processed?
        existing_log = next(
            (log for log in self.transaction_log if log["request_id"] == request_id),
            None
        )

        if existing_log:
            # Return cached receipt (no additional writes)
            return {
                **existing_log["receipt"],
                "status": "DUPLICATE_REQUEST",
                "message": "Request already processed, returning cached receipt"
            }

        # Check 2: Conflicts (should have been caught in simulation)
        conflicts = [inv.invoice_id for inv in invoices if inv.invoice_id in self.entries]
        if conflicts:
            receipt = {
                "status": "REJECTED",
                "reason": f"Conflicts detected: {conflicts}. Simulation should have caught these.",
                "written": 0,
                "request_id": request_id,
                "simulation_id": simulation_id
            }
            # Log rejection (for audit trail)
            self.transaction_log.append({
                "request_id": request_id,
                "receipt": receipt,
                "committed": False
            })
            return receipt

        # Check 3: Commit invoices
        for inv in invoices:
            self.entries[inv.invoice_id] = inv

        receipt = {
            "status": "COMMITTED",
            "request_id": request_id,
            "written": len(invoices),
            "simulation_id": simulation_id,
            "invoice_ids": [inv.invoice_id for inv in invoices]
        }

        # Log transaction
        self.transaction_log.append({
            "request_id": request_id,
            "receipt": receipt,
            "committed": True
        })

        return receipt

    def get_invoice(self, invoice_id: str) -> Optional[Invoice]:
        """Get single invoice by ID.

        Args:
            invoice_id: Invoice identifier

        Returns:
            Invoice if exists, None otherwise
        """
        return self.entries.get(invoice_id)

    def get_all_invoices(self) -> list[Invoice]:
        """Get all invoices in ledger.

        Returns:
            List of all invoices
        """
        return list(self.entries.values())

    def get_transaction_log(self) -> list[dict]:
        """Get full transaction log.

        Returns:
            List of transaction log entries
        """
        return self.transaction_log

    def reset(self):
        """Reset ledger to empty state.

        Used for demo purposes to start fresh.
        """
        self.entries.clear()
        self.transaction_log.clear()

    def count(self) -> int:
        """Get count of invoices in ledger.

        Returns:
            Number of invoices
        """
        return len(self.entries)
