"""FastAPI backend for AgentGuard verification system."""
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

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="AgentGuard API",
    description="Production-grade AI agent verification system",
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
