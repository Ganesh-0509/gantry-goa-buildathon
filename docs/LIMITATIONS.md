# Gantry - Current Limitations

**Last Updated:** December 31, 2026

---

## ⚠️ What Gantry Does NOT Guarantee

### 1. Source Trust Dependency

**Limitation:** Gantry verifies agent outputs against supplied evidence. It does not validate that the source itself is genuine, complete, or current.

**Example:**
- Trusted source says: "INV-101: ₹10,000"
- Agent outputs: "INV-101: ₹10,000"
- Gantry: ✅ VERIFIED

**But if the original invoice was forged or the source was tampered with, Gantry cannot detect this.**

**Mitigation:** Implement upstream source authentication, digital signatures, or blockchain-based evidence chains (future work).

---

### 2. Semantic Auditor Uncertainty

**Limitation:** LLM-based adversarial auditors can:
- Miss subtle contradictions
- Flag false positives
- Provide inconsistent judgments
- Hallucinate issues that don't exist

**Example:**
- Source: "Payment due within 30 days of delivery"
- Agent claim: "Payment due within 30 days of invoice date"
- LLM auditor might: PASS (missed the discrepancy)

**Current Status:** No ground-truth validation of LLM auditor accuracy

**Mitigation:** Planned 100-case benchmark with labeled expected outcomes to measure auditor precision/recall.

---

### 3. LLM Latency and Cost

**Current Measurements (Email Demo):**
- Layer 1 (deterministic): 100-500ms, $0
- Layer 2 (adversarial): 2-5 seconds, ~$0.003 per verification

**Impact:**
- Adds 2-5 seconds to every verification workflow
- Cost scales linearly with verification volume
- Not suitable for real-time (<100ms) use cases

**Comparison:**
- Human review: $5-20 per check, minutes/hours
- Production failure: $1,000s in damage

**Mitigation:** Layer 2 can be made optional for low-risk workflows. Cache repeat verifications.

---

### 4. API Availability

**Fixed Issue (P0.1):**
- **Before:** When Layer 2 API timed out or failed, system returned VERIFIED (fail-open vulnerability)
- **After:** System now returns UNVERIFIED (fail-safe behavior)

**Remaining Risk:**
- If API is unavailable and Layer 2 is marked as required, verification will block
- No automatic fallback or retry logic

**Workaround:** Configure Layer 2 as optional for non-critical workflows, or implement retry with exponential backoff.

---

### 5. Incomplete Integration

**Current Implementation:**
- ✅ Email extraction demonstration (working end-to-end)
- ❌ Invoice reconciliation (planned for hackathon)
- ❌ Controlled release (planned for hackathon)
- ❌ Pre-execution simulation (planned for hackathon)

**What This Means:**
- Cannot yet demonstrate the complete ₹50,000 invoice scenario
- No independent source loading mechanism
- No trial import or conflict detection
- No idempotent execution protection

**Timeline:** Core invoice features planned for Hours 6-26 of hackathon

---

### 6. Destination-Specific Enforcement

**Limitation:** Gantry is middleware, not a database firewall.

**Bypass Scenario:**
```python
# Worker agent can still bypass Gantry
agent_output = extract_invoices(source)
database.insert(agent_output)  # Direct write, no verification!
```

**Proper Integration:**
```python
# Worker proposes, Gantry verifies, release service writes
agent_output = extract_invoices(source)
decision = gantry.verify(agent_output, source)
if decision.approved:
    gantry.release(decision.id)  # Controlled write
```

**Mitigation Required:**
- Remove direct database credentials from worker agents
- Route all writes through Gantry's release service
- Implement database-level policies (future work)

---

### 7. Test Coverage Gaps

**Current Test Status:**
- Backend: 16/19 tests passing (3 skipped without API key)
- Frontend: No automated tests
- Integration: Limited end-to-end coverage
- Performance: No load testing

**Specific Gaps:**
- No tests for invoice reconciliation (doesn't exist yet)
- No tests for concurrent executions
- No tests for database transaction failures
- No tests for WebSocket reconnection
- No UI regression tests

**Risk:** UI changes or backend refactoring could break frontend without detection

---

### 8. Single-Repair Limitation

**Current Behavior:** Max 1 repair attempt per execution

**Scenario Where This Fails:**
1. Worker outputs 4 invoices with duplicate INV-102
2. Repair feedback: "Remove duplicate INV-102, add missing INV-103"
3. Worker corrects INV-102 but introduces new error (wrong amount on INV-104)
4. Max attempts reached → FAILED

**Rationale for Limitation:**
- Prevents infinite repair loops
- Prevents cost explosion (each repair = 1 full re-verification)
- Forces agents to get it right on second try

**Alternative:** Staged repair (fix one issue at a time), but adds complexity

---

### 9. Schema and Data Assumptions

**Email Demo Assumptions:**
- Emails are in a flat list
- Each email is a string
- Email pattern is strict (no internationalized domains)

**Invoice Demo Assumptions (Planned):**
- Invoices have unique IDs
- Amounts are exact decimals (no floating-point ambiguity)
- Source register is complete and final
- No partial batches or streaming updates

**Failure Case:** Streaming invoice updates where source changes during verification

---

### 10. No Replay or Rollback

**Current Behavior:**
- Gantry stores execution trace
- Cannot replay a past verification
- Cannot rollback a released output

**Scenario:**
1. Invoice batch is verified and released
2. Downstream system writes to ledger
3. Bug discovered in verifier logic
4. No way to identify which releases were affected

**Mitigation (Future):**
- Add verification contract versioning
- Tag each release with verifier version
- Build replay tool for auditing past decisions

---

### 11. Synchronous Blocking

**Current Design:** Verification is fully synchronous

```python
result = gantry.verify(output)  # Blocks for 2-5 seconds
```

**Impact:**
- Cannot process multiple verifications concurrently per request
- No async/await support
- Worker must wait for complete verification before continuing

**Future:** Async verification with callback or queue-based architecture

---

### 12. No Multi-Tenancy

**Current Implementation:**
- Single SQLite database
- No user/tenant isolation
- No API authentication
- No rate limiting

**Security Risk:** Anyone with API access can:
- View all execution traces
- Trigger unlimited verifications
- Exhaust API quotas

**Mitigation Required:** Add authentication, tenant isolation, rate limits (production requirement)

---

### 13. Windows-Specific Issues

**Known Issues:**
- Unicode output in demo.py crashes on some Windows terminals
- File paths use backslashes (not cross-platform)
- CRLF line endings in Git on Windows

**Workaround:** Use UTF-8 terminal encoding, WSL, or cross-platform path handling

---

### 14. Deterministic Verifier Brittleness

**Current Implementation:**
- Hardcoded checks for email validation
- Regex patterns are strict
- No configurable verification contracts

**Example Brittleness:**
```python
EMAIL_PATTERN = r'^[\w\.-]+@[\w\.-]+\.\w+$'
```
- Rejects valid emails like `user+tag@domain.com`
- Rejects internationalized domains

**Solution:** Pluggable verifier contracts (planned architecture)

---

### 15. No Evidence Versioning

**Current Limitation:**
- Source evidence is passed directly to verifier
- No snapshot or version tracking
- If source changes during verification, behavior is undefined

**Scenario:**
1. Load source: `[INV-101, INV-102, INV-103, INV-104]`
2. Worker executes (takes 10 seconds)
3. Source updated: `[INV-101, INV-102, INV-103, INV-104, INV-105]`
4. Verification compares against **which** source?

**Mitigation:** Snapshot source at verification start, store hash in execution trace

---

## Summary

**Gantry is:**
- ✅ A working prototype with 2-layer verification
- ✅ Capable of detecting deterministic errors
- ✅ Integrated with LLM for semantic checks
- ✅ Traceable (full execution logs)

**Gantry is NOT:**
- ❌ Production-grade (no auth, no multi-tenancy)
- ❌ Complete (invoice reconciliation not implemented)
- ❌ Foolproof (LLM auditor can miss errors)
- ❌ Zero-latency (adds 2-5 seconds per verification)
- ❌ Universally applicable (designed for structured data workflows)

**Honest Assessment:**

Gantry is an **experimental prototype** demonstrating a promising architecture for AI agent verification. The core idea—combining deterministic checks, semantic auditing, bounded repair, and controlled release—addresses real gaps in existing validation approaches.

However, significant engineering work remains to make Gantry production-ready, including:
- Complete invoice reconciliation implementation
- Pluggable verification contracts
- Performance optimization
- Security hardening
- Comprehensive testing
- Production deployment infrastructure

**Timeline:**
- **Current:** Foundation with email demo
- **Hackathon (36 hours):** Invoice reconciliation + controlled release
- **Future:** Production-grade middleware for AI workflows

---

**Transparency Note:**

This document intentionally highlights limitations and gaps. The goal is honest communication with judges, users, and collaborators about what Gantry currently is, what it aims to become, and the technical challenges that remain.

We believe the proposed architecture is valuable even if not fully implemented, and that transparent acknowledgment of limitations is more credible than exaggerated claims.

---

**Last Updated:** December 31, 2026  
**Repository:** https://github.com/Ganesh-0509/gantry-goa-buildathon
