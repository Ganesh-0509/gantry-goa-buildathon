# Gantry — Complete Project Context & Audit Brief
**Last Updated:** 2026-12-30  
**Workspace:** `c:\goa buildathon`  
**Competition:** Goa Buildathon 2027 (Unstop Round 1 — Idea Submission / PPT Round)  
**Target Track / Prize:** AI & Agent Architecture (36-hour Round 2 build if shortlisted)  
**Previous Name:** `AgentGuard` *(renamed to **`Gantry`** because `AgentGuard` is heavily crowded across papers, startups, and GitHub repos)*

> **Purpose of this file:** Single source of truth containing **every verified detail** about the project — product, architecture, exact code implementation, test results, known bugs/faults, doc-vs-code mismatches, branding, template, and Round 1 PPT status — so another agent can accurately understand the project and **identify every flaw, gap, risk, or contradiction**.

---

## 1. Executive Summary

- **Project Name:** **Gantry**
- **Tagline:** *"Stop trusting AI agents. Verify them."*
- **Core Idea:** Real-time verification middleware that sits between an AI agent and production to catch **silent failures** (where an agent claims "success" even though its output is wrong, incomplete, or hallucinated) **before** bad outputs ship.
- **Metaphor:** Just like a port gantry crane/arch scans every container before it leaves the dock, Gantry scans every AI agent output before it hits production.
- **Team Size:** **4 people** (names/roles currently placeholders on Slide 1).
- **Honest Status:** **~65% working MVP** (backend core + tests pass, frontend compiles, **NOT** yet a full multi-scenario live production demo — see Section 6 for every known fault and gap).

---

## 2. Official Competition Requirements (Unstop Round 1)

**Format:** PPT submission proposing a solution to a real-world problem (mandatory to qualify for Round 2).

**Required Slides (6 core + 1–2 extra = 8 slides total):**
1. Problem Statement
2. Proposed Solution
3. Innovation
4. Target Users & Impact
5. Tech Stack
6. Implementation Plan
7. *(+1–2 extra slides allowed — we use Slide 1 for Title/Team and Slide 8 for MVP Proof & Closing)*

**Evaluation Criteria:**
- Innovation | Feasibility | Relevance | Impact | Technical Approach

**Strict Guidelines:**
- Submit **original ideas only** (no claiming existing projects as your own).
- Keep PPT **concise and clear**.
- Solution **must be feasible within 36 hours** (Round 2).
- Shortlisted teams advance to Round 2.

---

## 3. Intended Architecture vs. Actually Built Code

### Conceptual 2-Layer Verification Flow
```text
Task Input
   │
   ▼
[1] Worker Agent  ──► produces { claim, raw_output, latency_ms }
   │
   ▼
[2] Layer 1: Deterministic Verifier  (fast, $0 API cost)
    • Schema validation ('emails' key exists)
    • Count match (claim.email_count == len(raw_output.emails))
    • Regex validation (each email matches strict anchored regex)
   │
   ├── FAIL ──► skip Layer 2 (saves tokens/cost) ──► [4] Self-Repair
   ▼ PASS
[3] Layer 2: Adversarial LLM Auditor  (Claude Haiku 3.5)
    • Semantic correctness, logical consistency, completeness, hallucination
    • Returns JSON { verdict: PASS|FAIL, reason, confidence, flagged_records }
    • Tracks tokens + USD cost ($0.80/1M input, $4.00/1M output)
   │
   ├── FAIL ──► [4] Self-Repair Loop (MAX_REPAIR_ATTEMPTS = 1)
   │               formats exact L1/L2 discrepancy feedback
   │               calls worker.execute_with_feedback(task_input, feedback)
   │               re-verifies L1 + L2
   ▼ PASS
Final Verdict: VERIFIED  |  REPAIRED_VERIFIED  |  FAILED
   │
   ▼
SQLite Trace Log (agentguard.db) ──► FastAPI REST/WebSocket ──► React Flow Dashboard
```

### Actual Implemented Tech Stack (Verified from Repo)
| Layer | Exact Codebase Implementation | Notes / Doc Mismatch |
|---|---|---|
| **Backend API** | Python 3.12 · FastAPI `0.104.1` · Uvicorn `0.24.0` · Pydantic `2.5.0` | Matches docs |
| **Worker Agent** | `pdfplumber 0.10.3` + `re` (`extract_emails` task only) | Docs pitch 3 demos (Healthcare, Fintech, E-commerce); **only 1 exists** |
| **Layer 1 Verifier** | Pure Python (`re`, dict key check, count comparison) | Hardcoded for email schema (`emails` / `email_count`), **not generic yet** |
| **Layer 2 Auditor** | `anthropic==0.7.8` calling `claude-3-5-haiku-20241022` | **No `.env` or `ANTHROPIC_API_KEY` configured**; live API never executed |
| **Orchestration** | Custom Python class `RepairOrchestrator` in `backend/repair.py` | Docs/README previously claimed **LangGraph** — **not installed or used** |
| **Database** | SQLite (`agentguard.db`, single table `execution_traces`) | Docs/README previously claimed **Supabase (Postgres + Storage)** — **not used** |
| **Frontend** | React `18.2.0` · TypeScript `5.3.3` · Vite `5.0.8` · Tailwind `4.3.5` · React Flow `11.10.0` · Axios `1.6.2` | Docs/README previously claimed **Next.js 14** — **not used** |
| **Deployment** | Local only (`start-all.bat`, `start-backend.bat`, `start-frontend.bat`) | Docs claim Vercel + Railway — no Docker/deploy configs exist |
| **SDK Wrapper** | **Does NOT exist** | Old slides pitch `from agentguard import AgentGuardWrapper` (3-line drop-in) — **vaporware right now** |

---

## 4. Exact Codebase File Map

### Active Backend (`c:\goa buildathon\backend\`)
- `main.py` (182 lines) — FastAPI app with CORS for `localhost:5173` / `127.0.0.1:5173`. Endpoints:
  - `GET /` — health check
  - `POST /execute` — accepts `{ task: str, file_path: str }`, runs `orchestrator.execute_verified()`, logs to SQLite, returns summary
  - `GET /executions?limit=50` — returns recent execution summaries
  - `GET /executions/{execution_id}` — returns full deserialized trace or 404
  - `WS /ws/{execution_id}` — **echo stub only** (accepts connection, sends `{"status":"connected"}`, echoes client text; does **NOT** stream real verification events!)
- `models.py` (52 lines) — `ExecutionTrace` Pydantic model (uses deprecated Pydantic v1 class-based `Config`).
- `database.py` (205 lines) — SQLite wrapper (`check_same_thread=False`, single shared connection), indexes on `created_at`, `task_type`, `final_verdict`. Uses deprecated `datetime.utcnow()`.
- `worker.py` (167 lines) — `WorkerOutput(dict)` + `WorkerAgent`. Only handles `task == "extract_emails"`.
  - **NOTE:** `execute_with_feedback()` calls `self.execute(task_input)` again and only adds a stricter regex filter if `"invalid"` or `"regex"` is in feedback. **It ignores Layer 2 semantic feedback and count mismatches!**
- `verifiers/deterministic.py` (89 lines) — `DeterministicVerifier`. Checks: (1) `"emails"` key exists, (2) `claim["email_count"] == len(raw_output["emails"])`, (3) `re.fullmatch(EMAIL_PATTERN, email)` for each item.
- `verifiers/adversarial.py` (218 lines) — `AdversarialAuditor`. Calls Anthropic `claude-3-5-haiku-20241022`, parses JSON (handles markdown code fences), computes token cost. On `APIError` or any `Exception`, returns `verdict="SKIP"`.
- `repair.py` (245 lines) — `RepairOrchestrator`. `MAX_REPAIR_ATTEMPTS = 1`. Coordinates Worker → L1 → L2 → optional Repair → Re-verify.
- `requirements.txt` (9 lines) — pinned dependencies (`anthropic==0.7.8` is very old vs. current SDK — potential compatibility/API risk!).
- `agentguard.db` — SQLite DB file (24 KB).
- Tests: `test_api.py`, `test_database.py`, `test_repair.py`, `test_verifiers_adversarial.py`, `test_verifiers_deterministic.py`, `test_worker.py`.

### Active Frontend (`c:\goa buildathon\frontend\`)
- `src/App.tsx` (32 lines) — Dark dashboard layout with static `selectedExecution = 'demo-execution-1'`.
- `src/api.ts` — Axios client pointing at backend API.
- `src/components/ExecutionGraph.tsx` (31 lines) — **Static 5-node React Flow graph** with hardcoded positions and 3 edges (note: `Self-Repair` node `'4'` has **NO edges connected to it at all**!). WebSocket `useEffect` is an empty `TODO` comment.
- `src/components/ExecutionList.tsx` (92 lines) — Calls `getExecutions()`, falls back to **3 hardcoded fake demo rows** (`email_extraction`, `payment_reconciliation`, `api_validation`) if API request fails.
- `src/index.css` — High-contrast dark theme (`#0a0e1a` background).

### Demo Data, Scripts & Media
- `demo_data/sample_resume.pdf` — Single sample PDF for email extraction.
- Root helper scripts: `demo.py`, `test-system.py`, `start-all.bat`, `start-backend.bat`, `start-frontend.bat`, `run-tests.bat`, `create_template_ppt.py`, `generate_gantry_logo.py`, `place_gantry_logo_template.py`, `build_slide1.py`.
- `assets/`:
  - `goa-buildathon-27-template.jpg` (`1672×941`, user-supplied pixel-art coastal sunset template)
  - `gantry-logo-official.png` (`1842×404`, cleaned transparent PNG of user's chosen Gantry logo)
  - `gantry-logo-official-preview.png` (preview on dark indigo)
  - *(Also earlier unused logo experiments: `gantry-emblem-pixel.jpg`, `gantry-logo-icon-*.png/svg`, `gantry-logo-lockup-*.png`)*
- `docs/screenshots/` and `docs/videos/` — **EMPTY** (no screenshots or demo video captured yet).
- **Reference PPTs kept in root** (user's own past winning/complete decks for design benchmark):
  - `57.pptx` (6 slides, 11.2 MB, 202 embedded images)
  - `SIH26123 FutureForge_1.pptx` (6 slides, 11.7 MB, 192 embedded images)
  - `27383_TG10_Presentation Round.pptx.pptx` (12 slides, 17.9 MB, 156 embedded images)
- **Active PPT being built:**
  - `Gantry-Goa-Buildathon-2027-Template.pptx` (`20.0 × 11.256 in`, 8 slides — **Slide 1 complete with team placeholders, Slides 2–8 currently blank with template + header logo**).

---

## 5. Verified Test & Build Results (Run on 2026-12-30)

- **Backend `pytest -v`:** **`16 passed, 3 skipped, 6 warnings in 11.14s`**
  - Skipped tests (all require live `ANTHROPIC_API_KEY`):
    1. `test_repair.py::test_repair_loop_triggered_on_failure`
    2. `test_verifiers_adversarial.py::test_adversarial_audit_catches_semantic_error`
    3. `test_verifiers_adversarial.py::test_adversarial_audit_passes_valid_output`
  - Warnings: Pydantic v2 class-based `Config` deprecation (`models.py`), `datetime.utcnow()` deprecation (`database.py`), `pytest-asyncio` fixture loop scope warning.
- **Frontend `npm run build`:** **PASSED** (`vite build` succeeded in 3.28s, `dist/` built cleanly).
- **`.env` status:** Neither `c:\goa buildathon\.env` nor `c:\goa buildathon\backend\.env` exists.

---

## 6. Known Faults, Bugs & Weaknesses (PRIORITY AUDIT LIST)

These are **verified faults** already spotted — another agent should validate these AND hunt for deeper ones:

### Critical / Architectural Faults
1. **Fail-Open Security Bug (`backend/repair.py` lines 105–110 & 172):**
   - If Layer 2 returns `verdict == "SKIP"` (API key missing, rate limit, timeout, Anthropic outage), `RepairOrchestrator` sets **`final_verdict = "VERIFIED"`**!
   - A verification/trust tool **failing open** silently approves unverified outputs during outages — exact opposite of the product's core promise! Should be `UNVERIFIED` / `DEGRADED` or fail-closed.
2. **Self-Repair Doesn't Actually Repair Semantic / Count Errors (`backend/worker.py` lines 88–114):**
   - `execute_with_feedback()` just re-runs the same deterministic regex extraction (`self.execute(task_input)`). It only adds a redundant `re.fullmatch()` filter when `"invalid"` or `"regex"` appears in feedback.
   - If Layer 2 fails semantically or a count mismatches, the worker returns the **exact same output** on retry — making the "AI self-repair" claim mostly theatrical right now.
3. **Worker & Layer 1 Are Hardcoded to Emails Only (`worker.py`, `deterministic.py`):**
   - `DeterministicVerifier` assumes `raw_output["emails"]` and `claim["email_count"]`. It is NOT a generic pluggable verification engine yet.
4. **Anachronistic / Unverified Dependency (`backend/requirements.txt`):**
   - `anthropic==0.7.8` is very old (late 2023) while code calls `claude-3-5-haiku-20241022` (late 2024). Even `response.usage` / message API signatures should be verified with a live key or upgraded.
5. **Adversarial Prompt Blind Spot (`backend/verifiers/adversarial.py`):**
   - `AUDITOR_PROMPT` **hardcodes** `"Deterministic Checks (Already Passed): - HTTP Status: All 200/201"` even though Layer 1 does NOT check HTTP status codes at all! This misleads the LLM auditor with fabricated context.
   - Also, the auditor never sees the **original source document/text** (only `worker_claim` vs `raw_output`). If the worker missed 4 emails from the PDF, **neither** Layer 1 nor Layer 2 can detect those missed emails! (Direct contradiction of Slide/Doc Healthcare example: *"Worker said 47 emails, Auditor found 51"* — impossible without passing the raw PDF text to the verifier!)
6. **Self-Repair Trace Overwrites Original Attempt (`backend/repair.py` lines 155–160):**
   - On retry, `trace.worker_claim = repaired_output.claim` and `trace.raw_tool_output = repaired_output.raw_output` **overwrite** the failed first attempt. This breaks the "full audit trail" promise — judges/auditors can't see *what changed* before vs. after repair!
7. **Layer 1 & 2 Latency Overwrite / Total Cost Missing on Early Failures (`backend/repair.py`):**
   - When worker returns `"error"`, `trace.total_cost_usd` stays `None`. During repair, `deterministic_latency_ms` isn't summed/updated, and `worker_latency_ms` isn't accumulated for retry.

### Backend / Security / Production Faults
8. **Path Traversal Risk (`backend/main.py` `/execute`):**
   - `POST /execute` passes arbitrary user-supplied `file_path` straight to `pdfplumber.open(file_path)` with zero directory restriction/validation.
9. **SQLite Shared Connection (`backend/database.py`):**
   - Single `sqlite3.connect(..., check_same_thread=False)` shared across async/concurrent FastAPI requests without a lock or connection pool; risks race conditions/corruption under load.
10. **WebSocket Is a Non-Functional Echo Stub (`backend/main.py` & `frontend/src/components/ExecutionGraph.tsx`):**
    - Backend just echoes text; frontend `useEffect` is empty; `Self-Repair` node has zero connected edges.
11. **Database Naming & Branding Still Says `AgentGuard` Everywhere:**
    - `agentguard.db`, FastAPI title `"AgentGuard API"`, `frontend` title/header `"⚡ AgentGuard"`, `README.md`, `PRODUCT.md`, `PROJECT_STATUS.md`, `COMPLETION_REPORT.md` all still use the old name `AgentGuard` instead of **`Gantry`**.

### Frontend / UX Faults
12. **Dashboard Falls Back Silently to Fake Data (`ExecutionList.tsx`):**
    - If backend is down, UI renders 3 fake executions with **no banner/warning** telling the user it's showing mock data.
13. **No Execution Selection / Drill-Down:**
    - Clicking a row in `ExecutionList` does nothing; `selectedExecution` in `App.tsx` is hardcoded to `'demo-execution-1'`; there is no UI to inspect `worker_claim`, `raw_output`, `adversarial_reason`, or `repair_feedback`.
14. **No Task Trigger UI:**
    - Dashboard cannot trigger `POST /execute` or upload a PDF — demos require `curl` or `demo.py`.

### Pitch / Honesty / Round 1 PPT Faults
15. **Overstated / Unverified Claims in Older Docs (`README-SUBMISSION.md`, `AgentGuard-Round1-PPT-Content.md`, `PROJECT_STATUS.md`):**
    - `"PROJECT_STATUS.md"` claims **"Completion: 95%, Code: 100%"** — inaccurate given stubs, single scenario, missing SDK, fail-open bug, and unexecuted live LLM tests.
    - Old docs cite `"15,000+ LangChain issues"`, `"$50K–500K/year"`, `"$2.4B Gartner 2027"`, `"3 YC companies interested"`, `"10,000+ GitHub stars"`, `"94/100 Expected Score"` — **many of these numbers are unverified/placeholder/hyped** and risk judge skepticism if not backed by real, verifiable sources!
    - Specific GitHub issue numbers (`LangChain #15,234`, `Anthropic SDK #892`, `LangGraph #3,456`) should be **verified live** before putting them on Slide 2!
    - `"3-line drop-in integration"` (`AgentGuardWrapper`) is promised but **not implemented** yet.
    - Competitive matrix should include **real modern competitors** (LangSmith, Langfuse, Guardrails AI, NeMo Guardrails, Instructor/PydanticAI retries) and acknowledge honestly what they *do* offer (instead of claiming "zero existing verification tools").

---

## 7. Branding & Slide Deck Status

### Brand Identity (Locked)
- **Name:** **Gantry**
- **Tagline:** *"Stop trusting AI agents. Verify them."*
- **Logo:** `c:\goa buildathon\assets\gantry-logo-official.png` (cleaned transparent PNG — yellow gantry arch + coral retry-X arc + emerald verified check + bold cream `Gantry` wordmark)
- **Template:** `c:\goa buildathon\assets\goa-buildathon-27-template.jpg` (Goa Buildathon '27 pixel-art coastal sunset with beveled white frame, shack/`</>` laptop bottom-left, sunset sailboat bottom-right)
- **Palette:**
  - Deep Indigo card fill: `#0C1334` / `#080E28` (semi-transparent over template sky)
  - Primary Text: `#FFFFFF` / Cream `#F8F5E8`
  - Secondary Text: `#CBD5E1` / `#94A3B8`
  - Sunset Gold (primary accent): `#FFC247`
  - Verified Emerald: `#10B981`
  - Coral (failure/alert): `#FF6B4A`
  - Sky Cyan (secondary tech): `#38BDF8`

### 8-Slide PPT Plan (`Gantry-Goa-Buildathon-2027-Template.pptx`)
| Slide | Topic | Status |
|---|---|---|
| **1** | Title + Hook + 4-Member Team Strip (placeholders) | ✅ Built & visually verified |
| **2** | Problem Statement | ⏳ Blank (next) |
| **3** | Proposed Solution (2-Layer Architecture Diagram) | ⏳ Blank |
| **4** | Innovation (vs. Existing Tools + Drop-In Concept) | ⏳ Blank |
| **5** | Target Users & Impact (3 Scenarios + Economics) | ⏳ Blank |
| **6** | Tech Stack (Honest Core + Round 2 Scale) | ⏳ Blank |
| **7** | Implementation Plan (36-Hr Non-Overlapping Gantt + Risks) | ⏳ Blank |
| **8** | MVP Proof, Links & Closing | ⏳ Blank |

---

## 8. Suggested Audit Questions for the Reviewing Agent

When inspecting this project for faults, focus on:
1. **Logic & Verification Integrity:** Can the verifier *actually* catch the failures it claims (especially missing items from source PDFs, silent hallucinations, and semantic errors)?
2. **Fail-Safe Behavior:** What happens on LLM timeout, malformed JSON, API errors, missing keys, or partial tool crashes?
3. **Self-Repair Realness:** Does retry actually fix failures without looping or hiding the original bad output?
4. **Security & Reliability:** File path validation, SQLite concurrency, CORS, secret handling, prompt injection inside untrusted PDFs passed to the LLM auditor.
5. **Claim vs. Evidence Audit:** Which metrics, GitHub issues, market numbers, competitor claims, and "built" features in the docs/PPT are genuinely real vs. exaggerated or unbuilt?
6. **36-Hour Feasibility:** What is the cleanest, highest-impact scope for a 4-person team to ship and demo live at Goa Buildathon 2027?
