"""Pydantic models for AgentGuard execution traces and invoice verification."""
from typing import Optional, Any
from pydantic import BaseModel, Field


class ExecutionTrace(BaseModel):
    """Execution trace for a verified agent task."""

    # Task metadata
    task_type: str
    task_input: dict[str, Any]

    # Worker execution
    worker_claim: Optional[dict[str, Any]] = None
    raw_tool_output: Optional[dict[str, Any]] = None
    worker_latency_ms: Optional[int] = None
    worker_tokens_used: Optional[int] = None
    worker_cost_usd: Optional[float] = None

    # Layer 1: Deterministic
    deterministic_passed: Optional[bool] = None
    deterministic_failures: Optional[list[dict[str, Any]]] = None
    deterministic_latency_ms: Optional[int] = None

    # Layer 2: Adversarial
    adversarial_verdict: Optional[str] = None  # PASS/FAIL/SKIP
    adversarial_reason: Optional[str] = None
    adversarial_confidence: Optional[float] = None
    adversarial_latency_ms: Optional[int] = None
    adversarial_tokens_used: Optional[int] = None
    adversarial_cost_usd: Optional[float] = None

    # Self-repair
    repair_triggered: bool = False
    repair_feedback: Optional[str] = None
    repair_attempt_count: int = 0
    repair_success: Optional[bool] = None
    original_worker_claim: Optional[dict[str, Any]] = None  # Preserved before repair
    original_raw_tool_output: Optional[dict[str, Any]] = None  # Preserved before repair

    # Final verdict
    final_verdict: str  # VERIFIED, FAILED, REPAIRED_VERIFIED, UNVERIFIED
    total_latency_ms: Optional[int] = None
    total_cost_usd: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "task_type": "email_extraction",
                "task_input": {"file_path": "resume.pdf"},
                "worker_claim": {"email_count": 10},
                "final_verdict": "VERIFIED"
            }
        }


# Invoice Verification Models

class Invoice(BaseModel):
    """Invoice record model."""
    invoice_id: str = Field(..., description="Invoice identifier (e.g., INV-101)")
    amount_paise: int = Field(..., description="Amount in paise (₹10,000 = 1000000 paise)")
    description: str = Field(default="", description="Optional invoice description")
    vendor: str = Field(default="", description="Optional vendor name")

    class Config:
        json_schema_extra = {
            "example": {
                "invoice_id": "INV-101",
                "amount_paise": 1000000,
                "description": "Office supplies",
                "vendor": "ABC Corp"
            }
        }


class InvoiceBatch(BaseModel):
    """Input batch for invoice verification."""
    request_id: str = Field(..., description="Unique request identifier for idempotency")
    candidate_invoices: list[Invoice] = Field(..., description="Agent's output invoices")
    trusted_source: list[Invoice] = Field(..., description="Host-provided reference invoices")

    class Config:
        json_schema_extra = {
            "example": {
                "request_id": "req_2027_001",
                "candidate_invoices": [
                    {"invoice_id": "INV-101", "amount_paise": 1000000},
                    {"invoice_id": "INV-102", "amount_paise": 1520000}
                ],
                "trusted_source": [
                    {"invoice_id": "INV-101", "amount_paise": 1000000},
                    {"invoice_id": "INV-102", "amount_paise": 1520000}
                ]
            }
        }


class InvoiceVerificationResult(BaseModel):
    """Result of invoice verification with repair history."""
    request_id: str
    deterministic_passed: bool
    deterministic_failures: list[dict[str, Any]]
    adversarial_verdict: str  # PASS/FAIL/SKIP
    adversarial_reason: str
    adversarial_confidence: Optional[float] = None
    repair_triggered: bool = False
    repair_success: Optional[bool] = None
    final_verdict: str  # VERIFIED/REPAIRED_VERIFIED/UNVERIFIED/FAILED
    original_candidate: Optional[list[Invoice]] = None  # Preserved if repair triggered
    final_candidate: list[Invoice]  # After repair (if any)
    total_latency_ms: Optional[int] = None
    total_cost_usd: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "request_id": "req_2027_001",
                "deterministic_passed": True,
                "deterministic_failures": [],
                "adversarial_verdict": "PASS",
                "adversarial_reason": "No semantic discrepancies detected",
                "repair_triggered": False,
                "final_verdict": "VERIFIED",
                "final_candidate": [
                    {"invoice_id": "INV-101", "amount_paise": 1000000},
                    {"invoice_id": "INV-102", "amount_paise": 1520000}
                ]
            }
        }
