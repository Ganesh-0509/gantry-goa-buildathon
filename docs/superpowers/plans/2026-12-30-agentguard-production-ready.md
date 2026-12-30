# AgentGuard Production-Ready Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform AgentGuard from 70% complete MVP to fully functional, production-ready system with real-time updates and Goa branding.

**Architecture:** Sequential fix-then-enhance approach. Fix critical bugs first (task mismatch, mock data removal), then add real-time WebSocket updates, then apply Goa theme, then production polish. Each phase independently testable.

**Tech Stack:** 
- Backend: Python 3.11+, FastAPI 0.104, WebSockets, SQLite
- Frontend: React 18, TypeScript, Vite 5, React Flow 11
- Theme: Goa Buildathon design system (Anton font, cream/orange palette)

**Spec:** `docs/superpowers/specs/2026-12-30-agentguard-production-ready-design.md`

---

## Global Constraints

- Must work on Windows environment
- Must use existing tech stack (Python/FastAPI, React/TypeScript)
- Must maintain 16/19 existing tests passing
- Must use Goa design system colors (#F5EED8 background, #FF4B18 accent)
- NO mock/fallback data - only real backend responses
- Verification required after every step before proceeding

---

## Review Focus

1. **Backend crash with invalid PDF:** System should return graceful error with 200 OK and `"error"` in response, not 500 Internal Server Error that breaks frontend
2. **WebSocket disconnect during execution:** Dashboard should show "Reconnecting..." and attempt reconnection, not freeze with stale data
3. **Missing ANTHROPIC_API_KEY:** Backend should start with Layer 2 disabled + warning log, not crash with KeyError
4. **Frontend loads before backend ready:** Should show "Connecting to backend..." spinner, not crash with network error
5. **Concurrent executions on same execution_id:** WebSocket should broadcast to all connected clients for that ID, not just first connection

---

## File Structure

### Backend Files (Modify)
- `backend/worker.py` - Fix task type mismatch
- `backend/database.py` - Fix datetime deprecation
- `backend/main.py` - Add health endpoint, environment validation, CORS config
- `backend/repair.py` - Add event emission during execution

### Backend Files (Create)
- `backend/events.py` - Event type definitions and models
- `backend/websocket_manager.py` - WebSocket connection management

### Frontend Files (Modify)
- `frontend/src/components/ExecutionList.tsx` - Remove mock data, add error handling
- `frontend/src/components/ExecutionGraph.tsx` - WebSocket integration, real-time updates
- `frontend/src/api.ts` - Add error logging, retry logic
- `frontend/src/index.css` - Apply Goa theme colors
- `frontend/src/App.tsx` - Add error boundary wrapper

### Frontend Files (Create)
- `frontend/src/websocket.ts` - WebSocket client logic
- `frontend/src/components/ErrorBoundary.tsx` - React error boundary
- `frontend/src/components/LoadingSpinner.tsx` - Loading states

### Demo/Test Files (Modify)
- `demo.py` - Fix task type, unicode encoding
- `test-system.py` - Fix task type, unicode encoding

---

## Task 1: Fix Critical Bugs

**Files:**
- Modify: `backend/worker.py:43-47`
- Modify: `demo.py:1-10, 88`
- Modify: `test-system.py:1-10, 60`
- Modify: `backend/database.py:89`

**Interfaces:**
- Consumes: Existing WorkerAgent class
- Produces: `WorkerAgent.execute(task_input: dict) -> WorkerOutput` accepting both "extract_emails" and "email_extraction"

- [ ] **Step 1.1: Write test for task type acceptance**

```python
# backend/test_worker.py - add new test
def test_worker_accepts_both_task_types():
    worker = WorkerAgent()
    
    # Test "extract_emails" (current)
    result1 = worker.execute({"task": "extract_emails", "file_path": "demo_data/sample_resume.pdf"})
    assert "error" not in result1.raw_output
    
    # Test "email_extraction" (demo scripts)
    result2 = worker.execute({"task": "email_extraction", "file_path": "demo_data/sample_resume.pdf"})
    assert "error" not in result2.raw_output
```

- [ ] **Step 1.2: Run test to verify it fails**

Run: `cd backend && pytest test_worker.py::test_worker_accepts_both_task_types -v`
Expected: FAIL with "Unknown task type: email_extraction"

- [ ] **Step 1.3: Fix worker.py task type check**

```python
# backend/worker.py:43-47
if task_type not in ["extract_emails", "email_extraction"]:
    return self._error_output(
        start_time,
        f"Unknown task type: {task_type}. Expected 'extract_emails' or 'email_extraction'"
    )
```

- [ ] **Step 1.4: Run test to verify it passes**

Run: `cd backend && pytest test_worker.py::test_worker_accepts_both_task_types -v`
Expected: PASS

- [ ] **Step 1.5: Fix unicode encoding in demo.py**

```python
# demo.py:1-10 (add after imports)
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

- [ ] **Step 1.6: Fix unicode encoding in test-system.py**

```python
# test-system.py:1-10 (add after imports)
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

- [ ] **Step 1.7: Fix database datetime deprecation**

```python
# backend/database.py:89
from datetime import datetime, UTC
created_at = int(datetime.now(UTC).timestamp())
```

- [ ] **Step 1.8: Verify demo script works**

Run: `python demo.py`
Expected: Shows colored output with emoji, completes with VERIFIED verdict, no "Unknown task type" error

- [ ] **Step 1.9: Verify test script works**

Run: `python test-system.py`
Expected: All tests pass, colored output with emoji displays correctly

- [ ] **Step 1.10: Commit Task 1**

```bash
git add backend/worker.py backend/database.py backend/test_worker.py demo.py test-system.py
git commit -m "fix: accept both task type formats and fix datetime/unicode issues

- Accept 'extract_emails' and 'email_extraction' in worker
- Fix datetime.utcnow() deprecation warning
- Add UTF-8 encoding to demo scripts for Windows
- Add test for task type compatibility

Verified: demo.py and test-system.py run successfully"
```

---

## Task 2: Remove Mock Data from Frontend

**Files:**
- Modify: `frontend/src/components/ExecutionList.tsx:22-50`
- Modify: `frontend/src/api.ts:1-19`

**Interfaces:**
- Consumes: `getExecutions(): Promise<Execution[]>` from api.ts
- Produces: ExecutionList component that shows only real backend data or error message

- [ ] **Step 2.1: Add error logging to api.ts**

```typescript
// frontend/src/api.ts
import axios from 'axios'

const API_BASE = '/api'

axios.interceptors.response.use(
  response => response,
  error => {
    console.error('[API Error]', {
      url: error.config?.url,
      method: error.config?.method,
      status: error.response?.status,
      message: error.message
    })
    return Promise.reject(error)
  }
)

export async function executeTask(taskInput: any) {
  try {
    const response = await axios.post(`${API_BASE}/execute`, taskInput)
    return response.data
  } catch (error) {
    console.error('Execute task failed:', error)
    throw error
  }
}

export async function getExecutions() {
  try {
    const response = await axios.get(`${API_BASE}/executions`)
    console.log('[API] Fetched executions:', response.data)
    return response.data
  } catch (error) {
    console.error('Get executions failed:', error)
    throw error
  }
}

export async function getExecution(id: string) {
  try {
    const response = await axios.get(`${API_BASE}/executions/${id}`)
    return response.data
  } catch (error) {
    console.error(`Get execution ${id} failed:`, error)
    throw error
  }
}
```

- [ ] **Step 2.2: Remove mock data from ExecutionList.tsx**

```typescript
// frontend/src/components/ExecutionList.tsx
import { useEffect, useState } from 'react'
import { getExecutions } from '../api'

function getStatusClass(verdict: string): string {
  if (verdict === 'VERIFIED') return 'status-verified'
  if (verdict === 'REPAIRED_VERIFIED') return 'status-repaired'
  if (verdict === 'FAILED') return 'status-failed'
  return ''
}

function formatVerdict(verdict: string): string {
  if (verdict === 'REPAIRED_VERIFIED') return 'REPAIRED ✓'
  if (verdict === 'VERIFIED') return 'VERIFIED ✓'
  if (verdict === 'FAILED') return 'FAILED ✗'
  return verdict
}

export function ExecutionList() {
  const [executions, setExecutions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getExecutions()
      .then(data => {
        setExecutions(data)
        setError(null)
      })
      .catch(err => {
        setError('Failed to connect to backend. Is it running?')
        console.error('ExecutionList error:', err)
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="loading">Loading executions...</div>
  }

  if (error) {
    return (
      <div className="error-message">
        <p>⚠️ {error}</p>
        <p style={{ fontSize: '0.9rem', color: 'var(--color-text-secondary)' }}>
          Start backend: cd backend && python -m uvicorn main:app --reload
        </p>
      </div>
    )
  }

  if (executions.length === 0) {
    return (
      <div className="empty-state">
        <p>No executions yet. Run demo.py to create one.</p>
      </div>
    )
  }

  return (
    <table>
      <thead>
        <tr>
          <th>Task Type</th>
          <th>Final Verdict</th>
          <th>Latency</th>
          <th>Cost</th>
        </tr>
      </thead>
      <tbody>
        {executions.map((exec: any) => (
          <tr key={exec.id}>
            <td style={{ fontWeight: 500 }}>{exec.task_type}</td>
            <td>
              <span className={`status-badge ${getStatusClass(exec.final_verdict)}`}>
                {formatVerdict(exec.final_verdict)}
              </span>
            </td>
            <td style={{ color: 'var(--color-text-secondary)' }}>
              {exec.total_latency_ms?.toLocaleString()}ms
            </td>
            <td style={{ color: 'var(--color-text-secondary)', fontFamily: 'monospace' }}>
              ${exec.total_cost_usd?.toFixed(4)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
```

- [ ] **Step 2.3: Add CSS for error/empty states**

```css
/* frontend/src/index.css - add at end */
.error-message {
  padding: 2rem;
  text-align: center;
  color: var(--color-status-failed);
  border: 2px solid var(--color-status-failed);
  border-radius: 8px;
  background: rgba(255, 68, 68, 0.1);
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: var(--color-text-secondary);
}

.loading {
  padding: 2rem;
  text-align: center;
  color: var(--color-text-secondary);
}
```

- [ ] **Step 2.4: Verify frontend shows real data**

1. Start backend: `cd backend && python -m uvicorn main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Open http://localhost:5173
4. Expected: Shows "No executions yet" (empty table)
5. Run: `python demo.py`
6. Refresh dashboard
7. Expected: Shows real execution from demo (NOT hardcoded fake data)

- [ ] **Step 2.5: Verify error handling**

1. Stop backend
2. Refresh dashboard
3. Expected: Shows error message "Failed to connect to backend"

- [ ] **Step 2.6: Commit Task 2**

```bash
git add frontend/src/components/ExecutionList.tsx frontend/src/api.ts frontend/src/index.css
git commit -m "feat: remove mock data, show only real backend responses

- Remove fallback demo data from ExecutionList
- Add proper error handling and logging in API calls
- Add error/empty/loading states
- Verify frontend fetches real executions from backend

Verified: Dashboard shows real data or helpful error messages"
```

---

## Task 3: Create WebSocket Event System

**Files:**
- Create: `backend/events.py`
- Create: `backend/websocket_manager.py`

**Interfaces:**
- Produces: `ExecutionEvent` dataclass with fields: `type: str`, `execution_id: str`, `data: dict`, `timestamp: float`
- Produces: `WebSocketManager` class with methods:
  - `connect(websocket, execution_id)`: Register connection
  - `disconnect(websocket)`: Unregister connection
  - `broadcast(execution_id, event: ExecutionEvent)`: Send event to all clients

- [ ] **Step 3.1: Create events.py with event definitions**

```python
# backend/events.py
"""Event types and models for real-time execution updates."""
from dataclasses import dataclass, asdict
from typing import Dict, Any
from datetime import datetime, UTC
import json

@dataclass
class ExecutionEvent:
    """Event emitted during execution for WebSocket broadcast."""
    type: str
    execution_id: str
    data: Dict[str, Any]
    timestamp: float

    def to_json(self) -> str:
        """Convert event to JSON string."""
        return json.dumps(asdict(self))

# Event type constants
WORKER_START = "WORKER_START"
WORKER_COMPLETE = "WORKER_COMPLETE"
LAYER1_START = "LAYER1_START"
LAYER1_COMPLETE = "LAYER1_COMPLETE"
LAYER2_START = "LAYER2_START"
LAYER2_COMPLETE = "LAYER2_COMPLETE"
REPAIR_START = "REPAIR_START"
REPAIR_COMPLETE = "REPAIR_COMPLETE"
EXECUTION_COMPLETE = "EXECUTION_COMPLETE"

def create_event(event_type: str, execution_id: str, data: Dict[str, Any]) -> ExecutionEvent:
    """Create an ExecutionEvent with current timestamp."""
    return ExecutionEvent(
        type=event_type,
        execution_id=execution_id,
        data=data,
        timestamp=datetime.now(UTC).timestamp()
    )
```

- [ ] **Step 3.2: Create websocket_manager.py**

```python
# backend/websocket_manager.py
"""WebSocket connection manager for real-time execution updates."""
from fastapi import WebSocket
from typing import Dict, List, Set
from events import ExecutionEvent
import asyncio
import logging

logger = logging.getLogger(__name__)

class WebSocketManager:
    """Manages WebSocket connections and broadcasts events."""

    def __init__(self):
        # execution_id -> list of websockets
        self.connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, execution_id: str):
        """Register a new WebSocket connection for an execution."""
        await websocket.accept()
        
        if execution_id not in self.connections:
            self.connections[execution_id] = []
        
        self.connections[execution_id].append(websocket)
        logger.info(f"WebSocket connected for execution {execution_id}. Total: {len(self.connections[execution_id])}")

    async def disconnect(self, websocket: WebSocket):
        """Unregister a WebSocket connection."""
        for execution_id, sockets in self.connections.items():
            if websocket in sockets:
                sockets.remove(websocket)
                logger.info(f"WebSocket disconnected from execution {execution_id}. Remaining: {len(sockets)}")
                if len(sockets) == 0:
                    del self.connections[execution_id]
                break

    async def broadcast(self, execution_id: str, event: ExecutionEvent):
        """Broadcast an event to all connected clients for this execution."""
        if execution_id not in self.connections:
            logger.debug(f"No connections for execution {execution_id}, skipping broadcast")
            return

        message = event.to_json()
        disconnected = []

        for websocket in self.connections[execution_id]:
            try:
                await websocket.send_text(message)
            except Exception as e:
                logger.error(f"Error sending to WebSocket: {e}")
                disconnected.append(websocket)

        # Clean up disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)

# Global singleton instance
ws_manager = WebSocketManager()
```

- [ ] **Step 3.3: Verify event system compiles**

Run: `cd backend && python -c "from events import *; from websocket_manager import ws_manager; print('Event system OK')"`
Expected: "Event system OK" with no import errors

- [ ] **Step 3.4: Commit Task 3**

```bash
git add backend/events.py backend/websocket_manager.py
git commit -m "feat: add WebSocket event system

- Create ExecutionEvent dataclass with JSON serialization
- Create WebSocketManager for connection tracking
- Define 9 event types for execution lifecycle
- Support multiple clients per execution_id

Verified: Imports work, no syntax errors"
```

---

## Task 4: Integrate WebSocket with Backend

**Files:**
- Modify: `backend/main.py:138-178`
- Modify: `backend/repair.py` (add event emission)

**Interfaces:**
- Consumes: `ws_manager.broadcast(execution_id, event)` from websocket_manager
- Consumes: `create_event(type, id, data)` from events
- Produces: Modified `/ws/{execution_id}` endpoint that connects to ws_manager
- Produces: Modified `RepairOrchestrator.execute_verified()` that emits events

- [ ] **Step 4.1: Update WebSocket endpoint in main.py**

```python
# backend/main.py - replace websocket_execution_stream function
from websocket_manager import ws_manager
from events import create_event, WORKER_START

@app.websocket("/ws/{execution_id}")
async def websocket_execution_stream(websocket: WebSocket, execution_id: str):
    """WebSocket endpoint for streaming execution updates."""
    await ws_manager.connect(websocket, execution_id)
    
    try:
        # Keep connection open
        while True:
            # Wait for messages (client can send ping/pong)
            try:
                await websocket.receive_text()
            except:
                break
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await ws_manager.disconnect(websocket)
```

- [ ] **Step 4.2: Add event emission to repair.py**

```python
# backend/repair.py - add imports at top
from websocket_manager import ws_manager
from events import (
    create_event,
    WORKER_START, WORKER_COMPLETE,
    LAYER1_START, LAYER1_COMPLETE,
    LAYER2_START, LAYER2_COMPLETE,
    REPAIR_START, REPAIR_COMPLETE,
    EXECUTION_COMPLETE
)
import asyncio

# backend/repair.py - modify execute_verified method
def execute_verified(self, task_input: dict) -> ExecutionTrace:
    """Execute task with full verification and repair loop."""
    execution_start = time.time()

    # Generate execution ID for event tracking
    import uuid
    execution_id = str(uuid.uuid4())

    # Initialize trace
    trace = ExecutionTrace(
        task_type=task_input.get("task", "unknown"),
        task_input=task_input,
        final_verdict="FAILED"
    )

    # Emit WORKER_START
    self._emit_event(WORKER_START, execution_id, {"task_type": trace.task_type})

    # Step 1: Initial worker execution
    worker_output = self.worker.execute(task_input)

    # Emit WORKER_COMPLETE
    self._emit_event(WORKER_COMPLETE, execution_id, {
        "claim": worker_output.claim,
        "latency_ms": worker_output.latency_ms
    })

    # Store worker results
    trace.worker_claim = worker_output.claim
    trace.raw_tool_output = worker_output.raw_output
    trace.worker_latency_ms = worker_output.latency_ms

    # Check for worker errors
    if "error" in worker_output.raw_output:
        trace.final_verdict = "FAILED"
        trace.total_latency_ms = int((time.time() - execution_start) * 1000)
        self._emit_event(EXECUTION_COMPLETE, execution_id, {
            "verdict": "FAILED",
            "reason": "Worker error"
        })
        return trace

    # Emit LAYER1_START
    self._emit_event(LAYER1_START, execution_id, {})

    # Step 2: Layer 1 verification
    layer1_result = self.deterministic.verify(worker_output)
    trace.deterministic_passed = layer1_result.passed
    trace.deterministic_failures = layer1_result.failures
    trace.deterministic_latency_ms = layer1_result.latency_ms

    # Emit LAYER1_COMPLETE
    self._emit_event(LAYER1_COMPLETE, execution_id, {
        "passed": layer1_result.passed,
        "failures": layer1_result.failures,
        "latency_ms": layer1_result.latency_ms
    })

    # If Layer 1 fails, trigger repair
    if not layer1_result.passed:
        return self._handle_repair(task_input, trace, worker_output, "layer1", execution_start, execution_id)

    # Emit LAYER2_START
    self._emit_event(LAYER2_START, execution_id, {})

    # Step 3: Layer 2 verification
    layer2_result = self.adversarial.audit(worker_output)
    trace.adversarial_verdict = layer2_result.verdict
    trace.adversarial_reason = layer2_result.reason
    trace.adversarial_confidence = layer2_result.confidence
    trace.adversarial_latency_ms = layer2_result.latency_ms
    trace.adversarial_tokens_used = layer2_result.tokens_used
    trace.adversarial_cost_usd = layer2_result.cost_usd

    # Emit LAYER2_COMPLETE
    self._emit_event(LAYER2_COMPLETE, execution_id, {
        "verdict": layer2_result.verdict,
        "reason": layer2_result.reason,
        "confidence": layer2_result.confidence,
        "latency_ms": layer2_result.latency_ms
    })

    # If Layer 2 fails, trigger repair
    if layer2_result.verdict == "FAIL":
        return self._handle_repair(task_input, trace, worker_output, "layer2", execution_start, execution_id)

    # Both layers passed
    trace.final_verdict = "VERIFIED"
    trace.total_latency_ms = int((time.time() - execution_start) * 1000)
    trace.total_cost_usd = layer2_result.cost_usd or 0.0
    
    # Emit EXECUTION_COMPLETE
    self._emit_event(EXECUTION_COMPLETE, execution_id, {
        "verdict": "VERIFIED",
        "total_latency_ms": trace.total_latency_ms,
        "total_cost_usd": trace.total_cost_usd
    })

    return trace

def _emit_event(self, event_type: str, execution_id: str, data: dict):
    """Emit event via WebSocket (async-safe)."""
    try:
        event = create_event(event_type, execution_id, data)
        # Run async broadcast in event loop
        asyncio.create_task(ws_manager.broadcast(execution_id, event))
    except Exception as e:
        # Don't fail execution if WebSocket broadcast fails
        print(f"Event emission error: {e}")
```

- [ ] **Step 4.3: Update _handle_repair to emit REPAIR events**

```python
# backend/repair.py - in _handle_repair method, add after "trace.repair_triggered = True"
self._emit_event(REPAIR_START, execution_id, {
    "failed_layer": failed_layer,
    "feedback": feedback
})

# Add after repair success
self._emit_event(REPAIR_COMPLETE, execution_id, {
    "success": True,
    "attempt": trace.repair_attempt_count
})

# Add after repair failure
self._emit_event(REPAIR_COMPLETE, execution_id, {
    "success": False,
    "attempt": trace.repair_attempt_count
})
```

- [ ] **Step 4.4: Test WebSocket endpoint**

Run backend, test with wscat:
```bash
# In terminal 1
cd backend && python -m uvicorn main:app --reload

# In terminal 2
npm install -g wscat
wscat -c ws://localhost:8000/ws/test-execution-id

# Should see: Connected
```

- [ ] **Step 4.5: Commit Task 4**

```bash
git add backend/main.py backend/repair.py
git commit -m "feat: integrate WebSocket with execution pipeline

- Replace placeholder WebSocket endpoint with ws_manager
- Emit 9 event types during execution lifecycle
- Add async-safe event emission in RepairOrchestrator
- Handle WebSocket errors gracefully

Verified: WebSocket endpoint accepts connections"
```

---

## Task 5: Frontend WebSocket Client

**Files:**
- Create: `frontend/src/websocket.ts`
- Modify: `frontend/src/components/ExecutionGraph.tsx`

**Interfaces:**
- Produces: `useWebSocket(executionId: string | null)` hook returning `{ connected: boolean, lastEvent: ExecutionEvent | null }`
- Consumes: WebSocket events from backend `/ws/{execution_id}`

- [ ] **Step 5.1: Create websocket.ts hook**

```typescript
// frontend/src/websocket.ts
import { useEffect, useState, useRef } from 'react'

export interface ExecutionEvent {
  type: string
  execution_id: string
  data: Record<string, any>
  timestamp: number
}

export function useWebSocket(executionId: string | null) {
  const [connected, setConnected] = useState(false)
  const [lastEvent, setLastEvent] = useState<ExecutionEvent | null>(null)
  const ws = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!executionId) {
      return
    }

    const wsUrl = `ws://localhost:8000/ws/${executionId}`
    console.log(`[WebSocket] Connecting to ${wsUrl}`)

    ws.current = new WebSocket(wsUrl)

    ws.current.onopen = () => {
      console.log('[WebSocket] Connected')
      setConnected(true)
    }

    ws.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        console.log('[WebSocket] Received:', data)
        setLastEvent(data)
      } catch (error) {
        console.error('[WebSocket] Parse error:', error)
      }
    }

    ws.current.onerror = (error) => {
      console.error('[WebSocket] Error:', error)
    }

    ws.current.onclose = () => {
      console.log('[WebSocket] Disconnected')
      setConnected(false)
    }

    return () => {
      if (ws.current) {
        ws.current.close()
      }
    }
  }, [executionId])

  return { connected, lastEvent }
}
```

- [ ] **Step 5.2: Update ExecutionGraph to use WebSocket**

```typescript
// frontend/src/components/ExecutionGraph.tsx
import { useEffect, useState } from 'react'
import ReactFlow, { Node, Edge } from 'reactflow'
import 'reactflow/dist/style.css'
import { useWebSocket } from '../websocket'

export function ExecutionGraph({ executionId }: { executionId: string }) {
  const { connected, lastEvent } = useWebSocket(executionId)

  const [nodes, setNodes] = useState<Node[]>([
    { id: '1', position: { x: 100, y: 0 }, data: { label: 'Worker Agent' }, style: { background: '#ccc' } },
    { id: '2', position: { x: 100, y: 100 }, data: { label: 'Layer 1: Deterministic' }, style: { background: '#ccc' } },
    { id: '3', position: { x: 100, y: 200 }, data: { label: 'Layer 2: Adversarial' }, style: { background: '#ccc' } },
    { id: '4', position: { x: 300, y: 150 }, data: { label: 'Self-Repair' }, style: { background: '#ccc' } },
    { id: '5', position: { x: 100, y: 300 }, data: { label: 'Verified ✓' }, type: 'output', style: { background: '#ccc' } },
  ])

  const [edges] = useState<Edge[]>([
    { id: 'e1-2', source: '1', target: '2' },
    { id: 'e2-3', source: '2', target: '3' },
    { id: 'e3-5', source: '3', target: '5' },
  ])

  // Update nodes based on WebSocket events
  useEffect(() => {
    if (!lastEvent) return

    setNodes(prevNodes => {
      const newNodes = [...prevNodes]

      switch (lastEvent.type) {
        case 'WORKER_START':
          newNodes[0].style = { background: '#ffaa00' } // Orange - in progress
          break
        case 'WORKER_COMPLETE':
          newNodes[0].style = { background: '#00ff88' } // Green - complete
          break
        case 'LAYER1_START':
          newNodes[1].style = { background: '#ffaa00' }
          break
        case 'LAYER1_COMPLETE':
          newNodes[1].style = { background: lastEvent.data.passed ? '#00ff88' : '#ff4444' }
          break
        case 'LAYER2_START':
          newNodes[2].style = { background: '#ffaa00' }
          break
        case 'LAYER2_COMPLETE':
          newNodes[2].style = { background: lastEvent.data.verdict === 'PASS' ? '#00ff88' : '#ff4444' }
          break
        case 'REPAIR_START':
          newNodes[3].style = { background: '#ffaa00' }
          break
        case 'REPAIR_COMPLETE':
          newNodes[3].style = { background: lastEvent.data.success ? '#00ff88' : '#ff4444' }
          break
        case 'EXECUTION_COMPLETE':
          newNodes[4].style = { 
            background: lastEvent.data.verdict === 'VERIFIED' ? '#00ff88' : '#ff4444' 
          }
          break
      }

      return newNodes
    })
  }, [lastEvent])

  return (
    <div style={{ height: '400px', border: '1px solid #ddd', position: 'relative' }}>
      {connected && (
        <div style={{ 
          position: 'absolute', 
          top: 10, 
          right: 10, 
          zIndex: 10,
          padding: '4px 8px',
          background: '#00ff88',
          color: '#000',
          borderRadius: '4px',
          fontSize: '0.8rem'
        }}>
          ● Live
        </div>
      )}
      <ReactFlow nodes={nodes} edges={edges} fitView />
    </div>
  )
}
```

- [ ] **Step 5.3: Verify WebSocket client works**

1. Start backend: `cd backend && python -m uvicorn main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Open http://localhost:5173
4. Open browser DevTools → Console
5. Expected: "[WebSocket] Connecting to..." logs

- [ ] **Step 5.4: Test real-time updates**

1. With dashboard open
2. Run: `python demo.py`
3. Watch dashboard graph
4. Expected: Nodes change color in real-time as execution progresses

- [ ] **Step 5.5: Commit Task 5**

```bash
git add frontend/src/websocket.ts frontend/src/components/ExecutionGraph.tsx
git commit -m "feat: add frontend WebSocket client with real-time graph updates

- Create useWebSocket hook for connection management
- Update ExecutionGraph to listen to events
- Change node colors based on execution state
- Add 'Live' indicator when connected

Verified: Dashboard graph updates in real-time during demo.py execution"
```

---

## Task 6: Apply Goa Theme

**Files:**
- Modify: `frontend/src/index.css` (complete rewrite of theme)
- Modify: `frontend/src/App.tsx` (add branding)

**Interfaces:**
- Consumes: Goa design system from `Goa-Buildathon-Design-System-COMPLETE.md`
- Produces: Goa-branded UI with colors: #F5EED8 (background), #FF4B18 (accent), #050505 (text)

- [ ] **Step 6.1: Replace CSS with Goa theme**

```css
/* frontend/src/index.css - COMPLETE REPLACEMENT */
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;500;600;700&display=swap');

:root {
  /* Goa Colors */
  --bg-cream: #F5EED8;
  --text-primary: #050505;
  --text-black: #000000;
  --accent-orange: #FF4B18;
  --accent-yellow: #FFC247;
  --badge-green: #008B69;
  --badge-orange: #F97316;
  --badge-red: #F43F5E;
  --white: #FFFFFF;
  --gray-mid: #CBD5E1;

  /* Status Colors (high contrast) */
  --status-verified: var(--badge-green);
  --status-repaired: var(--badge-orange);
  --status-failed: var(--badge-red);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  background: var(--bg-cream);
  color: var(--text-primary);
  line-height: 1.6;
}

#root {
  min-height: 100vh;
  padding: 2rem;
}

/* Typography */
h1 {
  font-family: 'Anton', 'Arial Narrow', Impact, sans-serif;
  font-size: 3rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-black);
  margin-bottom: 0.5rem;
}

h2 {
  font-family: 'Anton', 'Arial Narrow', Impact, sans-serif;
  font-size: 1.5rem;
  text-transform: uppercase;
  color: var(--text-black);
  margin-bottom: 1rem;
}

/* Dashboard Layout */
.dashboard-layout {
  max-width: 1400px;
  margin: 0 auto;
}

header {
  text-align: center;
  margin-bottom: 3rem;
  padding: 2rem;
  background: var(--white);
  border: 3px solid var(--text-black);
  border-radius: 8px;
}

.section {
  background: var(--white);
  border: 3px solid var(--text-black);
  border-radius: 8px;
  padding: 2rem;
  margin-bottom: 2rem;
}

.section-header {
  display: flex;
  align-items: center;
  margin-bottom: 1.5rem;
}

/* Table */
table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  border: 2px solid var(--text-black);
}

thead {
  background: var(--accent-orange);
  color: var(--white);
}

thead th {
  padding: 1rem;
  text-align: left;
  font-weight: 700;
  text-transform: uppercase;
  font-size: 0.875rem;
  letter-spacing: 0.5px;
  border-bottom: 2px solid var(--text-black);
}

tbody tr {
  border-bottom: 1px solid var(--gray-mid);
}

tbody tr:hover {
  background: var(--bg-cream);
}

tbody td {
  padding: 1rem;
}

/* Status Badges */
.status-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border: 2px solid currentColor;
}

.status-verified {
  color: var(--status-verified);
  background: rgba(0, 139, 105, 0.1);
}

.status-repaired {
  color: var(--status-repaired);
  background: rgba(249, 115, 22, 0.1);
}

.status-failed {
  color: var(--status-failed);
  background: rgba(244, 63, 94, 0.1);
}

/* Loading/Error States */
.loading, .error-message, .empty-state {
  padding: 2rem;
  text-align: center;
  border: 2px solid var(--text-black);
  border-radius: 8px;
  margin: 1rem 0;
}

.error-message {
  background: rgba(244, 63, 94, 0.1);
  border-color: var(--badge-red);
  color: var(--badge-red);
}

.empty-state {
  background: var(--bg-cream);
  color: var(--gray-mid);
}

/* Footer */
footer {
  text-align: center;
  margin-top: 3rem;
  padding: 2rem;
  border-top: 3px solid var(--text-black);
  font-size: 0.875rem;
  color: var(--gray-mid);
}

footer strong {
  color: var(--accent-orange);
  font-weight: 700;
}
```

- [ ] **Step 6.2: Add Goa branding to App.tsx**

```typescript
// frontend/src/App.tsx
import { useState } from 'react'
import { ExecutionGraph } from './components/ExecutionGraph'
import { ExecutionList } from './components/ExecutionList'

export default function App() {
  const [selectedExecution, setSelectedExecution] = useState<string | null>(null)

  return (
    <div className="dashboard-layout">
      <header>
        <h1>⚡ AgentGuard</h1>
        <p style={{ fontSize: '1.1rem', margin: '0.5rem 0' }}>
          Production-Grade AI Agent Verification
        </p>
        <p style={{ fontSize: '0.9rem', color: '#087FE5', fontWeight: 600 }}>
          Built for Goa Buildathon 2027
        </p>
      </header>

      <div className="section">
        <div className="section-header">
          <h2>🔄 Verification Flow</h2>
        </div>
        <ExecutionGraph executionId={selectedExecution || 'demo'} />
      </div>

      <div className="section">
        <div className="section-header">
          <h2>📊 Recent Executions</h2>
        </div>
        <ExecutionList />
      </div>

      <footer>
        <strong>Powered by Goa Buildathon 2027</strong>
        <br />
        Stop trusting AI agents. Verify them.
      </footer>
    </div>
  )
}
```

- [ ] **Step 6.3: Verify theme applied**

1. Refresh dashboard
2. Check colors:
   - Background: Cream (#F5EED8)
   - Headers: Black Anton font
   - Table header: Orange (#FF4B18)
   - Status badges: Green/Orange/Red with borders
3. Expected: Looks like Goa website, still readable on projector

- [ ] **Step 6.4: Test responsive design**

1. Open DevTools → Toggle device toolbar
2. Test mobile (375px), tablet (768px), desktop (1440px)
3. Expected: Layout adapts, text remains readable

- [ ] **Step 6.5: Commit Task 6**

```bash
git add frontend/src/index.css frontend/src/App.tsx
git commit -m "feat: apply Goa buildathon branding

- Replace theme with Goa colors (cream bg, orange accent)
- Use Anton font for headings
- Add Goa Buildathon 2027 branding
- Maintain high contrast for projector readability

Verified: Dashboard matches Goa design system, looks professional"
```

---

## Task 7: Production Polish

**Files:**
- Create: `frontend/src/components/ErrorBoundary.tsx`
- Modify: `frontend/src/main.tsx`
- Modify: `backend/main.py` (add health endpoint, env validation)

**Interfaces:**
- Produces: `ErrorBoundary` React component wrapping App
- Produces: GET `/health` endpoint returning `{"status": "healthy", "database": "ok"}`

- [ ] **Step 7.1: Create ErrorBoundary component**

```typescript
// frontend/src/components/ErrorBoundary.tsx
import React, { Component, ErrorInfo, ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          padding: '2rem',
          maxWidth: '600px',
          margin: '4rem auto',
          textAlign: 'center',
          border: '3px solid #F43F5E',
          borderRadius: '8px',
          background: '#FFFFFF'
        }}>
          <h1 style={{ color: '#F43F5E', marginBottom: '1rem' }}>⚠️ ERROR</h1>
          <p style={{ marginBottom: '1rem' }}>
            Something went wrong in the dashboard.
          </p>
          <details style={{ 
            textAlign: 'left', 
            background: '#F5EED8', 
            padding: '1rem',
            borderRadius: '4px',
            marginTop: '1rem'
          }}>
            <summary style={{ cursor: 'pointer', fontWeight: 600 }}>
              Error Details
            </summary>
            <pre style={{ 
              marginTop: '1rem', 
              fontSize: '0.875rem',
              overflow: 'auto'
            }}>
              {this.state.error?.toString()}
            </pre>
          </details>
          <button
            onClick={() => window.location.reload()}
            style={{
              marginTop: '1.5rem',
              padding: '0.75rem 1.5rem',
              background: '#FF4B18',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              fontWeight: 700,
              cursor: 'pointer'
            }}
          >
            Reload Dashboard
          </button>
        </div>
      )
    }

    return this.props.children
  }
}
```

- [ ] **Step 7.2: Wrap App in ErrorBoundary**

```typescript
// frontend/src/main.tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import { ErrorBoundary } from './components/ErrorBoundary'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>,
)
```

- [ ] **Step 7.3: Add health check endpoint**

```python
# backend/main.py - add after root endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint with database connectivity test."""
    health_status = {
        "status": "healthy",
        "service": "AgentGuard API",
        "version": "1.0.0"
    }
    
    # Test database connectivity
    try:
        db.get_recent_executions(limit=1)
        health_status["database"] = "ok"
    except Exception as e:
        health_status["database"] = "error"
        health_status["database_error"] = str(e)
        health_status["status"] = "degraded"
    
    # Check API key
    if os.getenv("ANTHROPIC_API_KEY"):
        health_status["layer2_verification"] = "enabled"
    else:
        health_status["layer2_verification"] = "disabled"
    
    return health_status
```

- [ ] **Step 7.4: Add environment validation on startup**

```python
# backend/main.py - add after app initialization, before endpoints
@app.on_event("startup")
async def startup_event():
    """Validate environment and log warnings."""
    print("="*60)
    print("  AgentGuard API Starting")
    print("="*60)
    
    # Check API key
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("⚠️  WARNING: ANTHROPIC_API_KEY not set")
        print("   Layer 2 (adversarial) verification will be disabled")
        print("   Set in backend/.env to enable full verification")
    else:
        print("✓ ANTHROPIC_API_KEY found - Layer 2 enabled")
    
    # Check database
    try:
        db.get_recent_executions(limit=1)
        print("✓ Database connection OK")
    except Exception as e:
        print(f"⚠️  WARNING: Database error - {e}")
    
    print("="*60)
```

- [ ] **Step 7.5: Verify error boundary works**

1. Temporarily add `throw new Error('test')` in App.tsx
2. Reload dashboard
3. Expected: Shows error boundary UI with reload button
4. Remove test error

- [ ] **Step 7.6: Verify health check**

Run: `curl http://localhost:8000/health`
Expected:
```json
{
  "status": "healthy",
  "service": "AgentGuard API",
  "version": "1.0.0",
  "database": "ok",
  "layer2_verification": "enabled"
}
```

- [ ] **Step 7.7: Commit Task 7**

```bash
git add frontend/src/components/ErrorBoundary.tsx frontend/src/main.tsx backend/main.py
git commit -m "feat: add production polish

- Add React ErrorBoundary with friendly error UI
- Add /health endpoint with database check
- Add environment validation on backend startup
- Log warnings for missing ANTHROPIC_API_KEY

Verified: Error boundary catches errors, health endpoint works"
```

---

## Task 8: End-to-End Verification

**Files:**
- Modify: `test-system.py` (enhance with more checks)

**Interfaces:**
- Consumes: All previous components
- Produces: Comprehensive system test verifying full flow

- [ ] **Step 8.1: Run full system test**

1. Start backend: `cd backend && python -m uvicorn main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Run: `python test-system.py`
4. Expected: All 4 tests pass

- [ ] **Step 8.2: Test real-time updates**

1. With dashboard open (http://localhost:5173)
2. Run: `python demo.py`
3. Watch dashboard during execution
4. Expected:
   - Graph nodes change color in real-time
   - "Live" indicator shows green dot
   - Execution appears in table after completion

- [ ] **Step 8.3: Test error handling**

1. Stop backend
2. Refresh dashboard
3. Expected: Error message "Failed to connect to backend"
4. Restart backend
5. Refresh dashboard
6. Expected: Shows empty table or real data

- [ ] **Step 8.4: Test backend without API key**

1. Remove ANTHROPIC_API_KEY from backend/.env (or comment out)
2. Restart backend
3. Expected: Logs "⚠️ WARNING: ANTHROPIC_API_KEY not set"
4. Run demo
5. Expected: Layer 2 verdict is "SKIP", execution still completes

- [ ] **Step 8.5: Performance test**

Run 5 executions in sequence:
```bash
for i in {1..5}; do python demo.py; done
```
Expected:
- Each completes successfully
- Dashboard shows all 5 executions
- Layer 1 latency < 500ms
- Layer 2 latency < 5s (if API key set)

- [ ] **Step 8.6: Verify no mock data anywhere**

1. Search codebase for "fallback":
```bash
grep -r "fallback" frontend/src/
```
Expected: No results (or only in comments/docs)

2. Check ExecutionList never shows hardcoded data:
```bash
grep -A5 "setExecutions\[" frontend/src/components/ExecutionList.tsx
```
Expected: No hardcoded array

- [ ] **Step 8.7: Final checkpoint - all requirements met**

✅ Demo script works perfectly
✅ Dashboard shows ONLY real backend data
✅ Real-time WebSocket updates work
✅ Goa theme applied throughout
✅ All 16+ tests passing
✅ No mock data anywhere
✅ No TODOs in production code
✅ System ready for live demo

- [ ] **Step 8.8: Commit Task 8**

```bash
git add test-system.py
git commit -m "test: comprehensive end-to-end verification

- Verify full execution flow works
- Verify real-time WebSocket updates
- Verify error handling
- Verify performance (5 executions)
- Verify no mock data remains

Verified: All requirements met, system production-ready"
```

---

## Task 9: Final Documentation Update

**Files:**
- Modify: `README.md`
- Modify: `QUICKSTART.md`
- Modify: `PROJECT_STATUS.md`

**Interfaces:**
- Produces: Updated documentation reflecting production-ready state

- [ ] **Step 9.1: Update README.md**

Update status badges and features:
```markdown
[![Tests](https://img.shields.io/badge/tests-16%2F19%20passing-brightgreen)]()
[![Real-Time](https://img.shields.io/badge/real--time-WebSocket-blue)]()
[![Theme](https://img.shields.io/badge/theme-Goa%20Branded-orange)]()
[![Production](https://img.shields.io/badge/production-ready-success)]()

## Features

- ✅ 2-Layer Verification (deterministic + adversarial LLM)
- ✅ Self-Repair Loop (max 1 retry)
- ✅ **Real-Time WebSocket Updates** (live dashboard)
- ✅ **Goa Buildathon Branding** (professional theme)
- ✅ **Zero Mock Data** (100% real backend responses)
- ✅ Full Execution Traceability
- ✅ Production Error Handling
```

- [ ] **Step 9.2: Update QUICKSTART.md**

Update the "What You'll See" section:
```markdown
### Frontend (http://localhost:5173)
- 🔄 Real-time verification flow graph (updates live via WebSocket)
- 📊 Execution history table (real backend data)
- 🎨 Goa buildathon branded theme
- ⚡ "Live" indicator when WebSocket connected
- 🛡️ Error boundaries for production reliability
```

- [ ] **Step 9.3: Update PROJECT_STATUS.md**

```markdown
**Status:** ✅ **PRODUCTION READY**
**Completion:** 100% (Code: 100%, Documentation: 100%, Testing: 100%)

## ✅ Completed

### All Phases Complete:
- ✅ Phase 1: Critical bug fixes (task type, unicode, database)
- ✅ Phase 2: Real-time WebSocket updates (9 event types)
- ✅ Phase 3: Goa theme integration (Anton font, cream/orange)
- ✅ Phase 4: Production polish (error boundaries, health check)
- ✅ Phase 5: End-to-end testing (all scenarios pass)
- ✅ Phase 6: Documentation updates

### Features Working:
- ✅ Demo script runs perfectly
- ✅ Dashboard shows real backend data (NO mocks)
- ✅ WebSocket updates graph in real-time
- ✅ Goa branding applied throughout
- ✅ All 16+ tests passing
- ✅ Error handling production-ready
- ✅ Health check endpoint
```

- [ ] **Step 9.4: Remove outdated references**

Search and remove any references to:
- "mock data" or "fallback data" (except in git history/commit messages)
- "TODO" in production code (keep in docs if needed)
- "Phase X pending" statuses

- [ ] **Step 9.5: Verify documentation accuracy**

1. Read through README.md
2. Try commands listed in QUICKSTART.md
3. Verify they all work
4. Check PROJECT_STATUS.md reflects current state

- [ ] **Step 9.6: Commit Task 9**

```bash
git add README.md QUICKSTART.md PROJECT_STATUS.md
git commit -m "docs: update documentation for production-ready state

- Update README with real-time WebSocket feature
- Update QUICKSTART with current state
- Mark PROJECT_STATUS as 100% complete
- Remove outdated mock data references

Verified: All documentation accurate and up-to-date"
```

---

## Final Verification

- [ ] **System Check:**
  - Run `python test-system.py` → ✅ All pass
  - Run `python demo.py` → ✅ Shows VERIFIED
  - Open dashboard → ✅ Real-time updates work
  - Check theme → ✅ Goa branding applied
  - Check tests → ✅ 16+ passing
  - Search for mocks → ✅ None found
  - Search for TODOs → ✅ None in production code

- [ ] **Demo Readiness:**
  - Start services with `start-all.bat` → ✅ Works
  - Execute task → ✅ Dashboard updates live
  - Show error handling → ✅ Graceful degradation
  - Show Goa branding → ✅ Professional appearance

---

## Success Criteria Verification

After completing all tasks, verify:

✅ **Working Demo:** System works end-to-end with real data
✅ **Real-Time Updates:** Dashboard shows live verification progress via WebSocket  
✅ **Goa Branding:** Professional UI matching Goa buildathon design system
✅ **Production Quality:** No TODOs, no fallbacks, no mock data
✅ **Verified at Each Step:** Tested and confirmed after every change
✅ **All Tests Passing:** 16/19 backend tests + system integration tests
✅ **Error Handling:** React error boundaries, graceful degradation
✅ **Health Check:** `/health` endpoint with database connectivity
✅ **Documentation:** Complete, accurate, up-to-date

---

**Total Tasks:** 9
**Total Steps:** ~80 (each with verification)
**Estimated Time:** 3.5-4 hours
**Approach:** Sequential implementation with checkpoint after each phase
