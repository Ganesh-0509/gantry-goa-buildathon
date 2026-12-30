# AgentGuard Production-Ready Implementation Design

**Date:** 2026-12-30
**Author:** Claude (with user approval)
**Status:** Draft - Awaiting Approval

---

## Intent & Why

Build a **fully functional, production-ready AgentGuard** system with:
- All critical bugs fixed
- NO mock data - only real backend data flowing through the entire system
- Real-time WebSocket updates showing live verification progress
- Goa buildathon branding applied throughout UI
- Complete end-to-end testing with verification after every step

**Why now:** Current system is 70% complete but has showstopper bugs preventing live demos. Need production-ready prototype for Goa Buildathon 2027 presentation.

---

## Goals

1. **Working Demo:** System must work end-to-end with real data
2. **Real-Time Updates:** Dashboard shows live verification progress via WebSocket
3. **Goa Branding:** Professional UI matching Goa buildathon design system
4. **Production Quality:** No TODOs, no fallbacks, no mock data
5. **Verified at Each Step:** Test and confirm after every change

---

## Non-Goals

- Advanced features beyond core verification flow
- Multiple task types (focus on email extraction)
- Mobile app (web only)
- Authentication/authorization (hackathon demo)

---

## Anti-Goals (What Would Make This a Failure)

- System that only works with mock data
- Demo that crashes during presentation
- Frontend showing cached/stale data instead of real backend responses
- "Almost working" with critical bugs remaining

---

## Constraints

- Must work on Windows (user's environment)
- Must use existing tech stack (Python/FastAPI, React/TypeScript)
- Must complete in one session with sequential verification
- Must maintain all existing tests (16/19 passing)
- Must use Goa design system colors/branding

---

## Current State

**What Exists:**
- Backend: FastAPI with 4 endpoints, 2-layer verification, self-repair (1,700 LOC)
- Frontend: React dashboard with components (200 LOC)
- Tests: 16/19 passing
- Database: SQLite with execution traces
- Documentation: Complete

**Critical Issues (from code review):**
1. Task type mismatch: worker expects `"extract_emails"`, demos send `"email_extraction"`
2. Frontend shows fallback mock data, never connects to real backend
3. WebSocket endpoint exists but is placeholder (TODO in frontend)
4. Unicode encoding crashes demo scripts on Windows
5. No real-time updates during verification

**Result:** Demo will FAIL in current state.

---

## Approaches Considered

### Approach 1: Sequential Fix-Then-Enhance ⭐ CHOSEN
- Fix bugs → Remove mocks → WebSocket → Theme → Test
- 2.5 hours, verifiable at each step
- **Why chosen:** Guarantees working system at each checkpoint

### Approach 2: Parallel Branches
- Fix multiple issues simultaneously
- 2.25 hours, all-or-nothing
- **Why rejected:** Riskier, harder to verify incrementally

### Approach 3: Minimum Viable
- Fix only showstopper, ship immediately
- 20 minutes
- **Why rejected:** Doesn't meet "everything in it" requirement

---

## Design: Sequential Implementation with Verification

### Phase 1: Critical Bug Fixes (30 minutes)
**Goal:** Make the demo actually work with real data

#### Step 1.1: Fix Task Type Mismatch (5 min)
**What:** Align task type expectations across system
**How:**
- Change `backend/worker.py:43` to accept both `"extract_emails"` and `"email_extraction"`
- Update demo.py and test-system.py to use `"extract_emails"`
**Verification:** Run `python demo.py` - should NOT show "Unknown task type" error

#### Step 1.2: Fix Unicode Encoding (5 min)
**What:** Prevent demo crashes on Windows
**How:**
- Add UTF-8 wrapper to `demo.py` and `test-system.py`
```python
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```
**Verification:** Run `python demo.py` - should display emoji/unicode correctly

#### Step 1.3: Remove All Mock Data (10 min)
**What:** Delete fallback demo data, force real backend calls
**How:**
- Remove fallback data in `frontend/src/components/ExecutionList.tsx:26-50`
- Add proper error handling and retry logic
- Show error message if backend unreachable
**Verification:** 
- Start backend
- Open http://localhost:5173
- Should show empty table (no executions yet) or real data
- Should NOT show hardcoded fake data

#### Step 1.4: Fix Frontend API Integration (10 min)
**What:** Ensure frontend actually calls backend
**How:**
- Add error logging in `frontend/src/api.ts`
- Verify proxy configuration in `vite.config.ts`
- Add CORS headers check
- Add connection retry logic
**Verification:**
- Open browser DevTools → Network tab
- Should see requests to `/api/executions`
- Should return 200 OK with real data or empty array
- Should NOT be stuck in catch() with fake data

#### Step 1.5: Fix Database Deprecation (5 min)
**What:** Fix Python 3.12 warning
**How:**
- Change `backend/database.py:89`: `datetime.utcnow()` → `datetime.now(datetime.UTC)`
**Verification:** Run backend, should see no deprecation warnings

**Phase 1 Checkpoint:**
- Run `python test-system.py` → all tests pass
- Run `python demo.py` → shows VERIFIED verdict
- Open dashboard → shows real execution from demo
- NO mock data visible anywhere

---

### Phase 2: Real-Time WebSocket (1 hour)
**Goal:** Live updates during verification flow

#### Step 2.1: Backend Event Model (10 min)
**What:** Define progress events
**How:**
- Create `backend/events.py` with event types:
  - `WORKER_START`
  - `WORKER_COMPLETE`
  - `LAYER1_START`
  - `LAYER1_COMPLETE`
  - `LAYER2_START`
  - `LAYER2_COMPLETE`
  - `REPAIR_START`
  - `REPAIR_COMPLETE`
  - `EXECUTION_COMPLETE`
**Verification:** File created, events defined

#### Step 2.2: Backend Event Emission (15 min)
**What:** Emit events during execution
**How:**
- Modify `backend/repair.py` to emit events
- Store WebSocket connections in memory (dict by execution_id)
- Broadcast events to connected clients
**Verification:** Add print statements, run demo, see events logged

#### Step 2.3: Backend WebSocket Manager (15 min)
**What:** Manage WebSocket connections
**How:**
- Create `backend/websocket_manager.py`
- Track connections by execution_id
- Handle connect/disconnect
- Broadcast events to relevant connections
**Verification:** Test WebSocket connection with Postman/wscat

#### Step 2.4: Frontend WebSocket Client (15 min)
**What:** Connect to WebSocket from React
**How:**
- Create `frontend/src/websocket.ts` with connection logic
- Use in `ExecutionGraph.tsx`
- Handle connection states (connecting, connected, disconnected)
**Verification:** Console logs show "WebSocket connected"

#### Step 2.5: Frontend Graph Updates (15 min)
**What:** Update graph nodes in real-time
**How:**
- Listen to WebSocket events
- Update node colors/status based on events
- Animate transitions between states
**Verification:**
- Run demo with dashboard open
- Graph nodes should update in real-time as verification progresses
- Final state should show complete flow

**Phase 2 Checkpoint:**
- Start backend
- Open dashboard
- Execute task from demo script
- Dashboard graph updates in real-time
- All events fire correctly

---

### Phase 3: Goa Theme Integration (45 minutes)
**Goal:** Apply Goa buildathon branding

#### Step 3.1: Extract Goa Design System (10 min)
**What:** Read and document Goa colors/fonts
**How:**
- Read `goa-design-system.json`
- Extract primary colors, fonts, spacing
- Document in CSS variables
**Verification:** File parsed, values extracted

#### Step 3.2: Apply Goa Colors (15 min)
**What:** Replace current theme with Goa colors
**How:**
- Update `frontend/src/index.css` with Goa color palette
- Replace:
  - Background: Goa primary dark
  - Accent: Goa brand colors
  - Status colors: Keep high-contrast (or use Goa equivalents)
**Verification:** 
- Reload dashboard
- Colors match Goa branding
- Still projector-readable

#### Step 3.3: Add Goa Branding Elements (10 min)
**What:** Add Goa logo/text
**How:**
- Add "Powered by Goa Buildathon 2027" footer
- Use Goa font family
- Add subtle Goa accents
**Verification:** Dashboard shows Goa branding

#### Step 3.4: Responsive Adjustments (10 min)
**What:** Ensure theme works on all screens
**How:**
- Test on different viewport sizes
- Adjust spacing/typography for mobile
**Verification:** Dashboard looks good on desktop/tablet/mobile

**Phase 3 Checkpoint:**
- Dashboard uses Goa colors
- Branding visible
- Still readable/professional
- No design regressions

---

### Phase 4: Production Polish (30 minutes)
**Goal:** Production-ready quality

#### Step 4.1: Environment Validation (5 min)
**What:** Validate API key, database, etc.
**How:**
- Add startup checks in `backend/main.py`
- Log warnings for missing config
- Graceful degradation
**Verification:** Backend starts with helpful messages

#### Step 4.2: Error Boundaries (10 min)
**What:** React error boundaries
**How:**
- Add `ErrorBoundary` component
- Wrap App in boundary
- Show friendly error message
**Verification:** Simulate error, boundary catches it

#### Step 4.3: Loading States (10 min)
**What:** Proper loading indicators
**How:**
- Add spinners during data fetch
- Loading skeleton for table
- Connection status indicator
**Verification:** Dashboard shows loading states

#### Step 4.4: Health Check Endpoint (5 min)
**What:** `/health` endpoint with database check
**How:**
- Add endpoint in `backend/main.py`
- Check database connectivity
- Return JSON with status
**Verification:** `curl http://localhost:8000/health` returns OK

**Phase 4 Checkpoint:**
- All error cases handled
- No crashes
- Professional UX
- Health check working

---

### Phase 5: End-to-End Testing (30 minutes)
**Goal:** Verify complete system

#### Step 5.1: Full System Test (10 min)
**What:** Test complete flow
**How:**
1. Start backend
2. Start frontend
3. Execute task
4. Watch real-time updates
5. Verify database entry
6. Verify dashboard display
**Verification:** Complete flow works perfectly

#### Step 5.2: Error Scenarios (10 min)
**What:** Test failure cases
**How:**
- Invalid PDF
- Missing file
- Backend crash
- WebSocket disconnect
**Verification:** System handles errors gracefully

#### Step 5.3: Performance Test (10 min)
**What:** Verify speed
**How:**
- 10 executions in sequence
- Check latency
- Check memory usage
**Verification:** Performance within spec (Layer 1 <500ms, Layer 2 <5s)

**Phase 5 Checkpoint:**
- All tests pass
- System is robust
- Ready for demo

---

### Phase 6: Documentation & Final Checks (15 minutes)

#### Step 6.1: Update Documentation (10 min)
**What:** Update all docs to match changes
**How:**
- Update README.md
- Update QUICKSTART.md
- Remove outdated references to mock data
**Verification:** Docs are accurate

#### Step 6.2: Final Verification (5 min)
**What:** Complete system check
**How:**
- Run all tests
- Run demo script
- Check dashboard
- Verify no TODOs left
**Verification:** System is production-ready

---

## Success Criteria

After completion:
- ✅ Demo script works perfectly (no errors)
- ✅ Dashboard shows ONLY real backend data
- ✅ Real-time WebSocket updates work
- ✅ Goa theme applied throughout
- ✅ All 16+ tests passing
- ✅ No mock data anywhere
- ✅ No TODOs in production code
- ✅ System ready for live demo

---

## Technical Decisions (My Calls)

1. **WebSocket Storage:** In-memory dict (not Redis) for simplicity
2. **Event Format:** JSON with `type`, `execution_id`, `data`, `timestamp`
3. **Frontend State:** React hooks (not Redux) - sufficient for this scale
4. **CSS Variables:** For Goa theme - easy to adjust
5. **Error Handling:** Try-catch with user-friendly messages
6. **Testing:** Manual + automated - both required

---

## Verification Protocol

After EVERY step:
1. **Code Change:** Make the change
2. **Syntax Check:** No errors in IDE
3. **Run Tests:** Relevant tests pass
4. **Manual Test:** Try the specific feature
5. **Report:** Confirm what works before proceeding

After EVERY phase:
1. **Full System Test:** End-to-end flow
2. **Dashboard Check:** Visual verification
3. **Demo Script:** `python demo.py` works
4. **Checkpoint:** Explicit "Phase X complete" before moving on

---

## Timeline

- Phase 1: 30 minutes (critical fixes)
- Phase 2: 60 minutes (WebSocket)
- Phase 3: 45 minutes (Goa theme)
- Phase 4: 30 minutes (polish)
- Phase 5: 30 minutes (testing)
- Phase 6: 15 minutes (docs)

**Total: ~3.5 hours** with verification at each step

---

## Deliverables

1. Fully functional AgentGuard system
2. Real-time WebSocket updates
3. Goa-branded UI
4. Zero mock data
5. Complete test coverage
6. Updated documentation
7. Working demo ready for presentation

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| WebSocket complexity causes delays | Phase 2 is standalone, can skip if needed |
| Goa theme conflicts with readability | Test on projector, adjust if needed |
| Breaking changes during refactor | Test after every step, can rollback |
| Time overrun | Each phase is independently useful |

---

## Approval Checklist

Before proceeding, confirm:
- [ ] Sequential approach is correct
- [ ] Verification after each step is acceptable
- [ ] Goa theme will be applied
- [ ] No mock data is requirement
- [ ] Timeline is reasonable
- [ ] Ready to begin Phase 1

---

**Status:** Awaiting your approval to proceed with implementation.

Once approved, I will invoke `superpowers:writing-plans` to create detailed task breakdown.
