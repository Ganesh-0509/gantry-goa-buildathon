# 🛡️ Gantry

**Stop trusting AI agents. Verify them.**

> *Verify AI agent outputs before they change real systems*

---

## 📌 Project Status

**Development Stage:** Early-stage prototype with working verification foundation

**Event:** Goa Buildathon 2027 - Open Innovation Track - Round 1 Submission

**Current Implementation:**
- ✅ Python FastAPI backend with 2-layer verification
- ✅ Deterministic checks (email validation demo)
- ✅ Adversarial LLM auditor integration (Claude)
- ✅ Self-repair loop (1 attempt max)
- ✅ SQLite execution trace storage
- ✅ React dashboard (connects to backend)
- ✅ 16/19 tests passing

**Proposed Functionality** (for 36-hour hackathon):
- 📋 Invoice reconciliation with ₹50,000 demo
- 📋 Independent source comparison
- 📋 Pre-execution simulation
- 📋 Controlled release authorization
- 📋 Idempotent execution protection

**Repository Note:** This repository contains both the existing verification prototype (originally "AgentGuard") and documentation for the proposed Gantry architecture to be built during the official hackathon period.

---

## 🎯 The Problem

**Four invoices. ₹50,000. One missing record.**

An AI agent processes invoices from a trusted source register:

### Trusted Source Register
| Invoice ID | Amount |
|------------|-------:|
| INV-101 | ₹10,000 |
| INV-102 | ₹15,200 |
| INV-103 | ₹15,200 |
| INV-104 | ₹9,600 |
| **Total** | **₹50,000** |

### Agent's Output
| Invoice ID | Amount |
|------------|-------:|
| INV-101 | ₹10,000 |
| INV-102 | ₹15,200 |
| INV-102 | ₹15,200 (duplicate!) |
| INV-104 | ₹9,600 |
| **Total** | **₹50,000** ✓ |

**Traditional validation passes:**
- ✅ Record count: 4 invoices
- ✅ Total amount: ₹50,000
- ✅ Schema: All required fields present

**But the output is wrong:**
- ❌ INV-102 appears twice (duplicate)
- ❌ INV-103 is missing entirely
- ❌ Downstream database would receive incorrect records

**The gap:** Count and total validation only check **internal consistency**. They cannot detect when an agent duplicates one record and omits another while maintaining correct aggregates.

---

## 💡 The Solution

**Gantry** proposes verification middleware that:

1. **Compares against independent evidence**
   - Loads trusted source separately from agent output
   - Detects duplicate INV-102 and missing INV-103
   - Identifies exact discrepancies

2. **Combines deterministic + semantic verification**
   - Layer 1: Structure, counts, formats, record identity
   - Layer 2: Adversarial LLM checks semantic correctness

3. **Provides one repair attempt**
   - Returns precise feedback: "INV-102 appears twice. Missing INV-103."
   - Worker corrects the output
   - Runs complete re-verification

4. **Simulates downstream actions**
   - Trial import to sandbox ledger
   - Detects conflicts (e.g., record already exists)
   - Prevents duplicate writes

5. **Controls release authorization**
   - Only verified outputs are eligible for release
   - Failed required audits return UNVERIFIED
   - Complete audit trail preserved

---

## 🏗️ Current Architecture (Implemented)

```
┌─────────────────────────────────────────────┐
│  React Dashboard (localhost:5173)           │
│  • Verification flow visualization          │
│  • Execution history                        │
│  • WebSocket updates (backend ready)        │
└─────────────────┬───────────────────────────┘
                  │ HTTP
┌─────────────────▼───────────────────────────┐
│  FastAPI Backend (localhost:8000)           │
│  • POST /execute                            │
│  • GET /executions                          │
│  • GET /executions/{id}                     │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│  Verification Pipeline                      │
│  1. Worker Agent (email extraction demo)    │
│  2. Layer 1: Deterministic (90 lines)       │
│  3. Layer 2: Adversarial Auditor (Claude)   │
│  4. Self-Repair (max 1 attempt)             │
│  5. Database Logging                        │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│  SQLite Database (execution_traces)         │
│  • Stores full verification history         │
│  • Tracks latency, tokens, costs            │
└─────────────────────────────────────────────┘
```

**Current Limitations:**
- Email extraction demo only (invoice reconciliation not yet implemented)
- Deterministic checks are specific to email validation
- No independent source loading mechanism
- No pre-execution simulation
- No controlled release enforcement

---

## 🎨 Proposed Gantry Architecture

The complete Gantry system (target for 36-hour hackathon) adds:

1. **Independent Source Management**
   - Load trusted evidence separately
   - Version-controlled verification contracts
   - Evidence references in audit trail

2. **Invoice Reconciliation Verifier**
   - Record identity and multiplicity checks
   - Duplicate and missing record detection
   - Amount reconciliation

3. **Pre-Execution Simulator**
   - Trial import to sandbox database
   - Conflict detection (existing records)
   - State validation before commit

4. **Controlled Release Service**
   - Explicit authorization gate
   - Request ID-based idempotency
   - Transaction-safe ledger writes

5. **Dashboard Enhancements**
   - Source vs. output comparison view
   - Repair before/after visualization
   - Failed audit transparency

---

## ⚡ Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Anthropic API key (optional - 3 tests will skip without it)

### 1. Clone Repository
```bash
git clone https://github.com/Ganesh-0509/gantry-goa-buildathon.git
cd gantry-goa-buildathon
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt

# Optional: Add API key for Layer 2 verification
# Create backend/.env file:
# ANTHROPIC_API_KEY=your_key_here

# Start backend
python -m uvicorn main:app --reload
```

Backend runs at: **http://localhost:8000**  
API docs: **http://localhost:8000/docs**

### 3. Frontend Setup
```bash
# New terminal
cd frontend
npm install
npm run dev
```

Frontend runs at: **http://localhost:5173**

### 4. Run Tests
```bash
cd backend
pytest -v
```

**Expected:** 16 passed, 3 skipped (without API key)

### 5. Run Demo
```bash
python demo.py
```

---

## 🧪 Current Implementation Status

| Feature | Status | Evidence | Limitations |
|---------|--------|----------|-------------|
| **Backend API** | ✅ Implemented | `backend/main.py` (FastAPI app, 3 endpoints) | Email extraction only |
| **Layer 1 Deterministic** | ✅ Implemented | `backend/verifiers/deterministic.py` (90 lines) | Email-specific checks |
| **Layer 2 Adversarial** | ✅ Implemented | `backend/verifiers/adversarial.py` (Claude integration) | Requires API key |
| **Self-Repair Loop** | ✅ Implemented | `backend/repair.py` (RepairOrchestrator, max 1 attempt) | Basic feedback formatting |
| **Execution Trace** | ✅ Implemented | `backend/database.py`, `models.py` (SQLite storage) | No visualization of traces |
| **Frontend Dashboard** | ✅ Implemented | `frontend/src/` (React + TypeScript + Vite) | Connects to real backend |
| **Tests** | ✅ 16/19 passing | `backend/test_*.py` (pytest suite) | 3 require ANTHROPIC_API_KEY |
| **Invoice Reconciliation** | 📋 Planned | - | Hackathon deliverable |
| **Independent Source** | 📋 Planned | - | Hackathon deliverable |
| **Pre-Execution Simulation** | 📋 Planned | - | Hackathon deliverable |
| **Controlled Release** | 📋 Planned | - | Hackathon deliverable |
| **Idempotency Protection** | 📋 Planned | - | Future enhancement |

**Legend:**  
✅ Implemented and tested | 📋 Planned for hackathon | 🔮 Future roadmap

---

## 🎯 Why Gantry?

### Problem Comparison

| Verification Approach | Structural Checks | Record Reconciliation | Semantic Verification | Action Safety | Repair | Traceability |
|-----------------------|-------------------|----------------------|----------------------|---------------|--------|--------------|
| **Basic validation** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **LLM post-check** | ❌ | ❌ | ⚠️ | ❌ | ❌ | ❌ |
| **Custom validators** | ✅ | ⚠️ | ❌ | ❌ | ❌ | ⚠️ |
| **Gantry (proposed)** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

**Gantry's proposed differentiation:** Integrating deterministic checks, source reconciliation, semantic auditing, bounded repair, and pre-execution simulation into one workflow with controlled release authorization.

---

## 📸 Concept Demonstration

An interactive HTML sandbox (`Gantry-Sandbox.html`) demonstrates the proposed user experience:

1. Four invoice visualization (source vs. agent output)
2. Duplicate INV-102 and missing INV-103 detection
3. One repair attempt with feedback
4. Corrected invoice verification
5. Simulated ledger approval
6. Required audit timeout scenario (zero writes)

**Note:** This is a concept sandbox using synthetic data. It demonstrates the intended workflow but does not execute the complete backend verification logic.

---

## 📚 Documentation

- **[README-IMPLEMENTATION.md](README-IMPLEMENTATION.md)** - Technical details of current implementation
- **[QUICKSTART.md](QUICKSTART.md)** - Setup instructions
- **[docs/SCREENSHOT_GUIDE.md](docs/SCREENSHOT_GUIDE.md)** - Presentation materials
- **[GANTRY_CONTEXT.md](GANTRY_CONTEXT.md)** - Proposed complete architecture (not current implementation)

---

## 🛠️ Tech Stack

**Current Implementation:**
- **Backend:** Python 3.11, FastAPI 0.104
- **Verification:** Anthropic Claude Haiku 3.5 (Layer 2)
- **Database:** SQLite (dev)
- **Frontend:** React 18, TypeScript, Vite 5
- **Testing:** pytest (19 tests total)

**Proposed Additions:**
- PostgreSQL (production database)
- Invoice reconciliation logic
- Pre-execution simulator
- Controlled release service

---

## 📋 Planned 100-Case Benchmark

**Evaluation methodology** (not yet measured):

- 30 valid invoice batches
- 15 missing-record batches
- 10 duplicate-record batches
- 15 incorrect-amount batches
- 15 semantic contradiction batches
- 15 malformed-schema batches

**Configurations:**
- A: Rules only (deterministic checks)
- B: Rules + semantic AI
- C: Rules + semantic AI + one repair

**Metrics:**
- Incorrect outputs initially approved
- Incorrect outputs ultimately released
- Valid outputs unnecessarily held
- Confirmed discrepancies detected
- Successful repairs
- Verification latency
- LLM token usage

**Status:** Planned evaluation - results not yet measured

---

## 🏆 36-Hour Hackathon Implementation Plan

### Team

**Ganesh Kumar T** - Team Lead & Primary Developer  
**Niha Fathima** - AI Verification  
**Madhwaraj S** - Backend Engineering  
**Sri Vidhya M** - Interface & Testing

### Timeline

**Hours 0-6: Foundation**
- Core API definition
- Verification workflow structure
- Shared data formats

**Hours 6-16: Core Features**
- Invoice reconciliation verifier
- Record identity checks
- Semantic auditing integration
- Trial import simulation

**Hours 16-26: Integration**
- Repair loop enhancements
- Controlled release logic
- End-to-end workflow

**Hours 26-36: Polish**
- Integration testing
- Dashboard enhancements
- Live demonstration prep

**Core Deliverables:**
- ✅ One successful invoice repair and controlled sandbox write
- ✅ One failed required audit that creates zero ledger rows
- ✅ Complete ₹50,000 invoice demonstration
- ✅ Audit receipts and failure transparency

---

## ⚠️ Current Limitations

**What Gantry does NOT guarantee:**

1. **Source trust dependency** - Gantry verifies outputs against supplied evidence. It does not validate that the source itself is genuine or complete.

2. **Semantic auditor uncertainty** - LLM-based auditors can miss contradictions or flag false positives.

3. **LLM latency and cost** - Layer 2 verification adds 2-5 seconds and ~$0.003 per check.

4. **API availability** - Required audits that cannot complete (timeout, missing credentials) now correctly return UNVERIFIED (fixed in this release).

5. **Incomplete integration** - Current implementation demonstrates email extraction. Invoice reconciliation and controlled release are planned for the hackathon.

6. **Destination-specific enforcement** - Workers with unrestricted direct database access can bypass middleware protection.

7. **Test coverage** - 3 tests require ANTHROPIC_API_KEY and are skipped in offline environments.

---

## 🚀 Roadmap

**Existing Foundation:**
- Python backend with FastAPI
- 2-layer verification architecture
- Self-repair orchestration
- Execution trace storage
- React dashboard

**Hackathon Prototype (36 hours):**
- Invoice reconciliation
- Independent source loading
- Pre-execution simulation
- Controlled release
- Complete ₹50,000 demo

**Future Enhancements:**
- Additional agent frameworks (LangChain, LangGraph)
- Inventory protection use case
- Generalized verification contracts
- Production database adapters (PostgreSQL)
- Expanded SDK with simple integration
- Performance benchmarking suite
- Advanced monitoring dashboard

---

## 🤝 Team & Competition

**Event:** Goa Buildathon 2027  
**Track:** Open Innovation  
**Stage:** Round 1 - Idea Submission

**Team:**
- Ganesh Kumar T (Team Lead & Primary Developer)
- Niha Fathima (AI Verification)
- Madhwaraj S (Backend Engineering)
- Sri Vidhya M (Interface & Testing)

**Repository:** https://github.com/Ganesh-0509/gantry-goa-buildathon

---

## 📄 License

This project does not yet have an assigned license. All rights reserved pending licensing decision.

---

## 🙏 Acknowledgments

**Project Evolution:** Gantry evolved from an earlier verification prototype internally called "AgentGuard." The current repository contains that engineering foundation alongside the proposed Gantry architecture for the hackathon.

**Event:** Built for Goa Buildathon 2027  
**Tagline:** Stop trusting AI agents. Verify them.

---

**🛡️ Gantry** - Verify AI agent outputs before they change real systems
