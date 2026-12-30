# Gantry Architecture

**Last Updated:** December 31, 2026

---

## Overview

Gantry is proposed as verification middleware that sits between AI agents and downstream systems, combining deterministic checks, semantic auditing, bounded repair, and controlled release.

---

## Current Implementation (Email Demo)

```mermaid
graph TD
    A[Frontend Dashboard<br/>React + Vite<br/>localhost:5173] -->|HTTP POST /execute| B[FastAPI Backend<br/>localhost:8000]
    B -->|Execute task| C[Worker Agent<br/>worker.py]
    C -->|Return output| D[Layer 1: Deterministic<br/>deterministic.py]
    D -->|If passed| E[Layer 2: Adversarial<br/>adversarial.py + Claude]
    D -->|If failed| F[Self-Repair Loop<br/>repair.py]
    E -->|If failed| F
    F -->|Max 1 attempt| D
    E -->|Verdict| G[Database<br/>SQLite execution_traces]
    B -->|Return trace| A
    
    style D fill:#10B981
    style E fill:#38BDF8
    style F fill:#FFC247
    style G fill:#0F172A,color:#fff
```

### Component Details

**Frontend (React + TypeScript)**
- `App.tsx` - Main dashboard layout
- `ExecutionGraph.tsx` - Verification flow visualization
- `ExecutionList.tsx` - Execution history table
- `api.ts` - Backend API client

**Backend (Python + FastAPI)**
- `main.py` - API endpoints (/execute, /executions, /ws)
- `worker.py` - Agent worker (email extraction demo)
- `verifiers/deterministic.py` - Layer 1 checks
- `verifiers/adversarial.py` - Layer 2 LLM audit
- `repair.py` - Self-repair orchestrator
- `database.py` - SQLite persistence
- `models.py` - ExecutionTrace data model

---

## Proposed Gantry Architecture (Hackathon Target)

```mermaid
graph TB
    Host[Host Application] -->|Task + Evidence| SDK[Gantry SDK]
    
    Agent[AI Agent Worker] -->|Proposes Output| SDK
    
    SDK -->|Load trusted evidence| SourceMgr[Source Manager<br/>Independent Loading]
    
    SDK -->|Verify| L1[Layer 1: Deterministic<br/>- Schema checks<br/>- Record identity<br/>- Duplicate detection<br/>- Amount reconciliation]
    
    L1 -->|Pass| L2[Layer 2: Semantic<br/>- LLM adversarial audit<br/>- Claim verification<br/>- Evidence checking]
    
    L1 -->|Fail| Repair[Self-Repair Controller<br/>Max 1 attempt]
    L2 -->|Fail| Repair
    
    Repair -->|Feedback| Agent
    Agent -->|Corrected output| L1
    
    L2 -->|Pass| Sim[Pre-Execution Simulator<br/>Trial import to sandbox]
    
    Sim -->|Conflict detected| Review[Human Review Queue]
    Sim -->|Success + Approved| Release[Controlled Release Service]
    
    Release -->|Idempotent write| Dest[Destination Database<br/>Protected ledger]
    
    SDK -->|Store trace| Trace[Execution Trace DB<br/>Complete audit trail]
    
    SDK -->|Return decision| Host
    
    style L1 fill:#10B981
    style L2 fill:#38BDF8
    style Repair fill:#FFC247
    style Release fill:#0F172A,color:#fff
    style Dest fill:#1A2352,color:#fff
```

### Proposed Components (Hackathon Deliverables)

**1. Source Manager** (Hours 6-16)
- Independent evidence loading
- Version control for trusted sources
- Snapshot isolation during verification

**2. Invoice Reconciliation Verifier** (Hours 6-16)
- Record identity checks (detect missing/duplicate IDs)
- Amount reconciliation
- Multiplicity validation

**3. Pre-Execution Simulator** (Hours 16-26)
- Trial import to sandbox database
- Conflict detection (record already exists)
- State validation before commit

**4. Controlled Release Service** (Hours 16-26)
- Explicit authorization gate
- Request ID-based idempotency
- Transaction-safe ledger writes
- Prevents duplicate execution

**5. Enhanced Dashboard** (Hours 26-36)
- Source vs. output comparison view
- Repair before/after visualization
- Failed audit transparency

---

## Data Flow

### Successful Verification Path

```
1. Host supplies: task, trusted source, verification contract
2. Agent executes task → proposes output
3. Source Manager loads independent evidence
4. Layer 1 checks:
   - Schema validation
   - Record count match
   - Duplicate/missing detection
   - Amount reconciliation
5. Layer 2 audit:
   - Semantic correctness
   - Claim verification
   - Evidence citations
6. Pre-Execution Simulator:
   - Trial import to sandbox
   - Conflict check
7. Controlled Release:
   - Authorization verified
   - Idempotent write to destination
8. Execution Trace:
   - Complete audit trail stored
   - Decision returned to host
```

### Repair Path

```
1. Verification fails at Layer 1 or Layer 2
2. Repair Controller formats precise feedback:
   - "INV-102 appears twice. Missing INV-103 for ₹15,200."
3. Agent receives feedback, corrects output
4. Complete re-verification (Layers 1 + 2 + simulation)
5. If passed → release; if failed → FAILED verdict
6. Max 1 repair attempt to prevent cost explosion
```

### Failure Path

```
1. Required audit cannot complete (API timeout, missing credentials)
2. System returns: verdict=UNVERIFIED
3. Reason logged: "Required semantic audit could not complete"
4. Zero writes to destination database
5. Human review required
```

---

## Trust Boundaries

### What Gantry Verifies

✅ **Agent output matches trusted source** (record-level reconciliation)  
✅ **Semantic claims are supported by evidence** (LLM audit)  
✅ **Proposed action is safe to execute** (pre-execution simulation)  
✅ **Duplicate requests are detected** (idempotency)  
✅ **Complete audit trail preserved** (compliance)

### What Gantry Does NOT Verify

❌ **Source authenticity** - Assumes supplied evidence is trustworthy  
❌ **LLM auditor correctness** - Adversarial auditor can miss errors  
❌ **Destination state invariants** - Only checks immediate conflicts  
❌ **Worker agent security** - Cannot prevent bypass if agent has direct DB access

---

## Security Model

### Threat Model

**Protected Against:**
- Agent omitting records (detected by reconciliation)
- Agent duplicating records (detected by reconciliation)
- Semantic hallucinations (detected by Layer 2)
- Duplicate writes (prevented by idempotency)
- State conflicts (detected by pre-execution simulation)

**NOT Protected Against:**
- Compromised trusted source
- Worker agent with direct database credentials bypassing Gantry
- Adversarial prompts to LLM auditor
- Timing attacks or race conditions (if destination state changes between simulation and release)

### Recommended Deployment

```
1. Remove direct database credentials from worker agents
2. Route all writes through Gantry's release service
3. Implement source authentication (digital signatures)
4. Add database-level policies as defense-in-depth
5. Monitor execution traces for anomalies
```

---

## Performance Characteristics

### Current Measurements (Email Demo)

| Component | Latency | Cost |
|-----------|---------|------|
| Worker execution | ~500ms | $0 |
| Layer 1 (deterministic) | 100-500ms | $0 |
| Layer 2 (adversarial) | 2-5s | ~$0.003 |
| Database write | <10ms | $0 |
| **Total** | **3-6s** | **~$0.003** |

### Proposed Invoice Demo (Estimated)

| Component | Latency | Cost |
|-----------|---------|------|
| Worker execution | ~1s | $0 |
| Layer 1 (deterministic) | 200ms-1s | $0 |
| Layer 2 (adversarial) | 2-5s | ~$0.003 |
| Pre-execution simulation | 50-200ms | $0 |
| Controlled release | 50-100ms | $0 |
| **Total** | **4-8s** | **~$0.003** |

### Comparison

| Verification Approach | Latency | Cost | Catches Duplicates | Catches Semantic Errors |
|-----------------------|---------|------|-------------------|------------------------|
| None | 0s | $0 | ❌ | ❌ |
| Basic validation | <100ms | $0 | ❌ | ❌ |
| LLM post-check only | 2-5s | ~$0.003 | ⚠️ | ⚠️ |
| **Gantry** | 4-8s | ~$0.003 | ✅ | ✅ |
| Human review | Minutes-Hours | $5-20 | ✅ | ✅ |

---

## Scalability Considerations

**Current Limitations:**
- Synchronous blocking (one verification at a time per request)
- SQLite (not suitable for concurrent writes)
- No caching or batch processing

**Production Requirements:**
- Async verification with queue-based architecture
- PostgreSQL or similar for concurrent access
- Redis for caching repeat verifications
- Horizontal scaling of verifier workers
- Load balancing and rate limiting

---

## Technology Choices

### Why FastAPI?
- Native async support (for future async verification)
- Automatic OpenAPI documentation
- Type safety with Pydantic
- WebSocket support built-in

### Why SQLite (dev)?
- Zero configuration
- File-based (easy for hackathon demo)
- Full SQL support

### Why PostgreSQL (proposed prod)?
- Concurrent access
- ACID transactions
- JSON column support (for execution traces)
- Production-proven

### Why React?
- Component-based UI
- Large ecosystem (React Flow for visualization)
- Fast development with Vite
- TypeScript support

### Why Claude (Adversarial Auditor)?
- Strong semantic understanding
- Accepts long contexts (source + output + evidence)
- Explicit reasoning in responses
- API availability

---

## Deployment Architecture (Proposed)

```
┌─────────────────────────────────────┐
│  Frontend (Vercel)                  │
│  - Static build                     │
│  - CDN distribution                 │
└──────────────┬──────────────────────┘
               │ HTTPS
┌──────────────▼──────────────────────┐
│  Backend (Railway / Cloud Run)      │
│  - FastAPI app                      │
│  - Auto-scaling                     │
│  - WebSocket support                │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│  PostgreSQL (Managed)               │
│  - Execution traces                 │
│  - Audit logs                       │
└─────────────────────────────────────┘
               │
┌──────────────▼──────────────────────┐
│  Anthropic API                      │
│  - Layer 2 semantic verification    │
└─────────────────────────────────────┘
```

---

## Future Enhancements

**Phase 1 (Current):** Email demo with 2-layer verification

**Phase 2 (Hackathon):** Invoice reconciliation + controlled release

**Phase 3 (Post-Hackathon):**
- Pluggable verification contracts
- Multiple agent frameworks (LangChain, LangGraph)
- Additional use cases (inventory, shipping, compliance)
- Performance optimization (async, caching, batch)
- Security hardening (auth, rate limits, encryption)

**Phase 4 (Production):**
- Enterprise features (multi-tenancy, RBAC, SSO)
- Advanced monitoring (Datadog, Prometheus)
- SLA guarantees (99.9% uptime)
- Compliance certifications (SOC 2, GDPR)

---

## Comparison with Alternatives

| Feature | Basic Validation | Guardrails AI | LangKit | Gantry |
|---------|-----------------|---------------|---------|---------|
| **Schema checks** | ✅ | ✅ | ✅ | ✅ |
| **Record reconciliation** | ❌ | ❌ | ❌ | ✅ |
| **Semantic verification** | ❌ | ⚠️ | ✅ | ✅ |
| **Bounded repair** | ❌ | ❌ | ❌ | ✅ |
| **Pre-execution simulation** | ❌ | ❌ | ❌ | ✅ |
| **Controlled release** | ❌ | ❌ | ❌ | ✅ |
| **Complete audit trail** | ❌ | ⚠️ | ⚠️ | ✅ |

**Note:** Comparison is based on public documentation. Full competitive analysis requires hands-on testing.

---

## Open Questions

1. **How to handle streaming/partial updates?** Current design assumes complete batch processing.

2. **How to version verification contracts?** Need schema evolution strategy.

3. **How to handle time-sensitive data?** (e.g., stock prices that change during verification)

4. **How to audit the auditor?** Need ground-truth validation of LLM semantic checks.

5. **How to handle multi-step workflows?** (e.g., verify → approve → execute → reconcile)

---

**Last Updated:** December 31, 2026  
**Status:** Current implementation (email demo) + Proposed architecture (hackathon target)  
**Repository:** https://github.com/Ganesh-0509/gantry-goa-buildathon
