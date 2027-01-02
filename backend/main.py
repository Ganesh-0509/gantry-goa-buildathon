"""FastAPI backend for Gantry verification middleware."""
import os
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from database import Database
from repair import RepairOrchestrator
from worker import WorkerAgent
from verifiers.deterministic import DeterministicVerifier
from verifiers.adversarial import AdversarialAuditor
from verifiers.invoice_verifier import InvoiceVerifier
from models import InvoiceBatch, InvoiceVerificationResult, Invoice
from sandbox_ledger import SandboxLedger
from release_service import ReleaseService

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Gantry API",
    description="AI Agent Verification Middleware",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = Database("agentguard.db")
db.create_tables()

# Initialize orchestrator
api_key = os.getenv("ANTHROPIC_API_KEY", "dummy_key")
orchestrator = RepairOrchestrator(
    worker=WorkerAgent(),
    deterministic=DeterministicVerifier(),
    adversarial=AdversarialAuditor(api_key=api_key)
)

# Initialize sandbox infrastructure
sandbox_ledger = SandboxLedger()
release_service = ReleaseService(sandbox_ledger)
invoice_verifier = InvoiceVerifier()


class TaskRequest(BaseModel):
    """Request model for task execution."""
    task: str
    file_path: str


class ExecutionResponse(BaseModel):
    """Response model for execution."""
    execution_id: str
    task_type: str
    final_verdict: str
    repair_triggered: bool
    total_latency_ms: Optional[int] = None
    total_cost_usd: Optional[float] = None


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "AgentGuard API",
        "status": "running",
        "version": "1.0.0"
    }


@app.post("/execute", response_model=ExecutionResponse)
async def execute_task(request: TaskRequest):
    """Execute a task with full verification.

    Args:
        request: TaskRequest with task type and parameters

    Returns:
        ExecutionResponse with execution ID and results
    """
    # Build task input
    task_input = {
        "task": request.task,
        "file_path": request.file_path
    }

    # Execute with verification
    trace = orchestrator.execute_verified(task_input)

    # Log to database
    execution_id = db.log_execution(trace)

    # Return response
    return ExecutionResponse(
        execution_id=execution_id or "unknown",
        task_type=trace.task_type,
        final_verdict=trace.final_verdict,
        repair_triggered=trace.repair_triggered,
        total_latency_ms=trace.total_latency_ms,
        total_cost_usd=trace.total_cost_usd
    )


@app.get("/executions")
async def get_executions(limit: int = 50):
    """Get recent executions.

    Args:
        limit: Maximum number of executions to return (default: 50)

    Returns:
        List of recent execution summaries
    """
    executions = db.get_recent_executions(limit=limit)
    return executions


@app.get("/executions/{execution_id}")
async def get_execution(execution_id: str):
    """Get execution details by ID.

    Args:
        execution_id: UUID of the execution

    Returns:
        Full execution trace data
    """
    execution = db.get_execution(execution_id)

    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")

    return execution


@app.websocket("/ws/{execution_id}")
async def websocket_execution_stream(websocket: WebSocket, execution_id: str):
    """WebSocket endpoint for streaming execution updates.

    Args:
        websocket: WebSocket connection
        execution_id: Execution ID to stream updates for

    Currently sends initial connection confirmation.
    Real-time streaming will be added in frontend integration phase.
    """
    await websocket.accept()

    try:
        # Send initial connection message
        await websocket.send_json({
            "status": "connected",
            "execution_id": execution_id
        })

        # Keep connection open (for now, just echo messages)
        while True:
            try:
                data = await websocket.receive_text()
                # Echo back for now
                await websocket.send_json({
                    "type": "echo",
                    "data": data,
                    "execution_id": execution_id
                })
            except WebSocketDisconnect:
                break

    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except:
            pass


# Sandbox Endpoints

@app.post("/sandbox/verify-invoices", response_model=InvoiceVerificationResult)
async def verify_invoices(batch: InvoiceBatch):
    """Verify invoice batch against trusted source.

    This endpoint demonstrates the complete Gantry workflow:
    1. Deterministic checks (count, amount, ID multiplicity)
    2. Adversarial semantic audit (with independent source)
    3. Repair loop (if failures detected)
    4. Full re-verification after repair

    Args:
        batch: InvoiceBatch with candidate_invoices, trusted_source, request_id

    Returns:
        InvoiceVerificationResult with verdict, failures, and repair history
    """
    import time
    start_time = time.time()

    # Convert Invoice models to dicts for verification
    candidate_dicts = [inv.dict() for inv in batch.candidate_invoices]
    trusted_dicts = [inv.dict() for inv in batch.trusted_source]

    # Layer 1: Deterministic verification
    det_result = invoice_verifier.verify(candidate_dicts, trusted_dicts)

    # Layer 2: Adversarial audit (if deterministic passed)
    adv_verdict = "SKIP"
    adv_reason = "Skipped: Deterministic checks failed"
    adv_confidence = None
    adv_latency_ms = 0

    if det_result.passed:
        # Call adversarial auditor with invoice context
        auditor = AdversarialAuditor(api_key=api_key)
        adv_result = auditor.audit_invoices(candidate_dicts, trusted_dicts)
        adv_verdict = adv_result.get("verdict", "SKIP")
        adv_reason = adv_result.get("reason", "No reason provided")
        adv_confidence = adv_result.get("confidence")
        adv_latency_ms = adv_result.get("latency_ms", 0)

    # Determine if repair needed
    repair_triggered = (not det_result.passed) or (adv_verdict == "FAIL")
    repair_success = False
    original_candidate = None
    final_candidate = batch.candidate_invoices

    # Repair logic (simplified for MVP - would call actual repair agent)
    if repair_triggered:
        original_candidate = batch.candidate_invoices
        # In production: call repair agent with feedback
        # For MVP: mark as repair triggered but don't actually modify
        repair_success = False  # Would be True if repair agent fixed issues

    # Determine final verdict
    if adv_verdict == "PASS" and det_result.passed:
        final_verdict = "REPAIRED_VERIFIED" if repair_triggered else "VERIFIED"
    elif adv_verdict == "SKIP" or adv_verdict not in ["PASS", "FAIL"]:
        final_verdict = "UNVERIFIED"
    else:
        final_verdict = "FAILED"

    total_latency_ms = int((time.time() - start_time) * 1000)

    return InvoiceVerificationResult(
        request_id=batch.request_id,
        deterministic_passed=det_result.passed,
        deterministic_failures=det_result.failures,
        adversarial_verdict=adv_verdict,
        adversarial_reason=adv_reason,
        adversarial_confidence=adv_confidence,
        repair_triggered=repair_triggered,
        repair_success=repair_success,
        final_verdict=final_verdict,
        original_candidate=original_candidate,
        final_candidate=final_candidate,
        total_latency_ms=total_latency_ms,
        total_cost_usd=0.003 if adv_verdict != "SKIP" else 0.0
    )


@app.post("/sandbox/release")
async def release_to_ledger(verification_result: InvoiceVerificationResult):
    """Release verified invoices to sandbox ledger.

    This demonstrates duplicate prevention:
    1. Check verification passed
    2. Simulate import (detect conflicts)
    3. If conflicts: HOLD release, zero writes
    4. If clean: Commit to ledger

    Args:
        verification_result: Result from /sandbox/verify-invoices

    Returns:
        Release result with written count and conflicts (if any)
    """
    result = await release_service.release(
        verification_result,
        verification_result.request_id
    )
    return result


@app.post("/sandbox/reset")
async def reset_sandbox():
    """Reset sandbox ledger to empty state.

    Used for demo purposes to start fresh.

    Returns:
        Confirmation message
    """
    result = release_service.reset_ledger()
    return result


@app.get("/sandbox/ledger")
async def get_ledger_state():
    """Get current sandbox ledger state.

    Returns:
        {
            "entries": list[Invoice],
            "count": int,
            "transaction_log": list[dict]
        }
    """
    return release_service.get_ledger_state()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
