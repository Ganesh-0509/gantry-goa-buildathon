"""Pydantic models for AgentGuard execution traces."""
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
