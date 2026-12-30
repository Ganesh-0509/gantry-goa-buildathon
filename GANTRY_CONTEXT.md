# Gantry - Complete Implementation Context

**Project:** Gantry - AI Agent Verification Middleware  
**Event:** Goa Buildathon 2027  
**Tagline:** Stop trusting AI agents. Verify them.  
**Date:** December 30, 2026  
**Est. Time:** 16 hours for complete rebuild

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Problem Statement](#problem-statement)
3. [Solution Architecture](#solution-architecture)
4. [Core Components](#core-components)
5. [Database Schema](#database-schema)
6. [API Interfaces](#api-interfaces)
7. [Implementation Phases](#implementation-phases)
8. [Demo Requirements](#demo-requirements)
9. [Critical Requirements](#critical-requirements)
10. [Testing Strategy](#testing-strategy)
11. [File Structure](#file-structure)

---

## 1. Executive Summary

### What We're Building

Gantry is a **verification middleware** that checks AI agent outputs against **independent source evidence** before authorizing release to production systems.

### Key Innovation

**Before (AgentGuard):** "Does the worker's output look consistent internally?"  
**After (Gantry):** "Does the worker's output match the source documents we independently verified?"

### Critical Difference

```
AgentGuard (Flawed):
PDF → Worker → Output → Verifier checks output internally → VERIFIED ✓
Problem: If worker lies, verifier only sees the lie.

Gantry (Correct):
Source Register (independent) → Worker → Candidate
                                           ↓
                        Deterministic Checks (against SOURCE)
                                           ↓
                        Adversarial Audit (with EVIDENCE)
                                           ↓
                        Release Authorization → Write to Ledger
```

### Success Metrics

- ✅ Catch duplicate + missing records even when totals match
- ✅ Zero writes to ledger without passing ALL checks
- ✅ One repair allowed, full re-verification required
- ✅ SKIP/ERROR/UNVERIFIED = no release (safety first)
- ✅ Idempotent releases (no duplicate writes)

---

## 2. Problem Statement

### Who Cares?

Developers integrating document-processing agents with accounting software, ERP systems, and financial databases.

### The Problem

**Scenario:** Invoice reconciliation agent processes 4 invoices totaling ₹50,000.

| Source Register (Truth) | Worker Output (Candidate) |
|------------------------|---------------------------|
| INV-101: ₹10,000 | INV-101: ₹10,000 ✓ |
| INV-102: ₹15,200 | INV-102: ₹15,200 ✓ |
| INV-103: ₹15,200 | INV-102: ₹15,200 ⚠️ DUPLICATE |
| INV-104: ₹9,600 | INV-104: ₹9,600 ✓ |
| **Total: ₹50,000** | **Total: ₹50,000** ✓ |
| **Count: 4** | **Count: 4** ✓ |

**Current verification:** ✅ Count matches, sum matches → PASS  
**Problem:** INV-103 is missing, INV-102 is duplicated, but internal consistency checks pass!

### Why It Matters

- **Financial impact:** Wrong invoices paid, missing invoices unpaid
- **Audit failure:** No trail of what was checked vs what was written
- **Silent corruption:** Errors only discovered during month-end reconciliation
- **No rollback:** Once written to ERP, manual correction required

### Root Causes in AgentGuard

1. **No independent source:** Verifier only sees worker's claims
2. **Auto-pass on SKIP:** If Layer 2 fails, still returns VERIFIED
3. **No release gate:** Writes happen automatically after "verification"
4. **Single attempt storage:** Repair overwrites original, loses evidence
5. **Mock data fallback:** Frontend shows fake successes when backend fails

---

## 3. Solution Architecture

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. SETUP PHASE                                              │
│                                                             │
│  Host Application                                           │
│      ↓                                                      │
│  Select Contract (invoice_batch@1)                          │
│      ↓                                                      │
│  Load Independent Source (register-A.json)                  │
│      ↓                                                      │
│  Generate Request ID (idempotency key)                      │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. VERIFICATION PHASE                                       │
│                                                             │
│  gate.verify(worker, task, source, request_id)              │
│      ↓                                                      │
│  Worker.propose(task, source) → Candidate                   │
│      ↓                                                      │
│  Contract.check(candidate, source) → Findings               │
│   • Schema validation                                       │
│   • Count check                                             │
│   • Sum check                                               │
│   • Uniqueness check                                        │
│   • Source coverage (every source ID in candidate)          │
│   • Amount match (amounts match source for each ID)         │
│   • Unsupported IDs (no candidate IDs missing from source)  │
│      ↓                                                      │
│  [If deterministic checks pass]                             │
│      ↓                                                      │
│  Auditor.review(task, candidate, evidence, results)         │
│   • Package source excerpts with stable IDs                 │
│   • Send candidate claims + evidence                        │
│   • Require verdict + findings + citations                  │
│   • Validate evidence IDs match source                      │
│      ↓                                                      │
│  [If ANY check fails]                                       │
│      ↓                                                      │
│  Worker.repair(candidate, findings, source) → Corrected     │
│   • ONE repair allowed                                      │
│   • Structured feedback (codes + evidence)                  │
│   • Re-run ALL checks on corrected candidate                │
│      ↓                                                      │
│  Decision Engine                                            │
│   • VERIFIED: All checks pass, attempt 0                    │
│   • REPAIRED_VERIFIED: All checks pass, attempt 1           │
│   • BLOCKED: Checks fail after repair                       │
│   • UNVERIFIED: SKIP/missing evidence/ambiguous             │
│   • ERROR: Worker crash/malformed/internal error            │
│      ↓                                                      │
│  Store.save_decision(execution_id, verdict, attempts)       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. RELEASE PHASE                                            │
│                                                             │
│  gate.release(execution_id, destination)                    │
│      ↓                                                      │
│  Store.load_decision(execution_id) → Decision               │
│   • NEVER trust client-provided decision                    │
│   • Reload from database                                    │
│      ↓                                                      │
│  Check release_allowed                                      │
│   • verdict in [VERIFIED, REPAIRED_VERIFIED]?               │
│   • If not: ReleaseBlockedError                             │
│      ↓                                                      │
│  Check idempotency                                          │
│   • already_released(execution_id, destination)?            │
│   • If yes: return DUPLICATE status, no write               │
│      ↓                                                      │
│  Destination.write(approved_candidate, idempotency_key)     │
│   • Atomic transaction                                      │
│   • Use execution_id as idempotency key                     │
│      ↓                                                      │
│  Store.mark_released(execution_id, destination, outcome)    │
└─────────────────────────────────────────────────────────────┘
```

### Key Architectural Principles

1. **Source Independence:** Source loaded BEFORE worker runs, stored separately
2. **Explicit Release:** Verification != Authorization. Release is a separate, authorized action.
3. **Idempotency:** Same request_id = same result. Same execution_id release = no duplicate write.
4. **Attempt Preservation:** Store attempt 0 and attempt 1 separately. Never overwrite.
5. **Evidence Chain:** Every finding cites source. Every decision cites checks. Full audit trail.

---

## 4. Core Components

### 4.1 Contract System

**Purpose:** Versioned schemas defining verification requirements per task type.

**File:** `backend/contracts.py`

**Interface:**
```python
@dataclass
class Contract:
    id: str
    version: int
    currency: str
    required_fields: List[str]
    identity: List[str]  # Fields that form unique key
    required_checks: List[str]
    max_repairs: int
    on_uncertainty: str  # "hold" or "release"
    
    def check(self, candidate: Candidate, source: Source) -> List[Finding]:
        """Run all required checks against source"""
        pass

class ContractRegistry:
    def register(self, contract: Contract):
        """Register a contract version"""
        pass
    
    def get(self, contract_id: str, version: int) -> Contract:
        """Retrieve a specific contract version"""
        pass
```

**Invoice Batch Contract v1:**
```json
{
  "id": "invoice_batch",
  "version": 1,
  "currency": "INR",
  "required_fields": ["invoice_id", "amount_paise", "description"],
  "identity": ["invoice_id"],
  "required_checks": [
    "schema",
    "count", 
    "sum",
    "uniqueness",
    "source_coverage",
    "amount_match",
    "semantic_audit"
  ],
  "max_repairs": 1,
  "on_uncertainty": "hold"
}
```

**Email Extraction Contract v1:**
```json
{
  "id": "email_extraction",
  "version": 1,
  "required_fields": ["email", "source_line"],
  "identity": ["email"],
  "required_checks": [
    "schema",
    "count",
    "regex_valid",
    "uniqueness",
    "source_coverage"
  ],
  "max_repairs": 1,
  "on_uncertainty": "hold"
}
```

### 4.2 Source Management

**Purpose:** Independent evidence system. Sources are loaded and validated separately from worker output.

**File:** `backend/sources.py`

**Interface:**
```python
@dataclass
class Source:
    source_id: str
    type: str  # "invoice_batch", "email_extraction"
    records: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    
    def find(self, identity_key: Dict[str, Any]) -> Optional[Dict]:
        """Find a record by identity fields"""
        pass
    
    def to_evidence(self) -> List[Evidence]:
        """Convert source records to evidence packages"""
        pass

@dataclass
class Evidence:
    id: str  # Stable reference like "src-INV-101"
    type: str  # "source_record", "document_excerpt"
    content: Dict[str, Any]
    excerpt: str  # Human-readable quote
    reference: Dict[str, Any]  # {"source_id": "register-A", "row": 3}

class SourceLoader:
    def load(self, source_id: str) -> Source:
        """Load approved source from fixtures or storage"""
        pass
    
    def validate(self, source: Source) -> List[str]:
        """Validate source integrity"""
        pass
```

**Example Source (register-A.json):**
```json
{
  "source_id": "register-A",
  "type": "invoice_batch",
  "currency": "INR",
  "records": [
    {
      "invoice_id": "INV-101",
      "amount_paise": 1000000,
      "description": "Office supplies",
      "vendor": "Supplier A",
      "date": "2026-12-01"
    },
    {
      "invoice_id": "INV-102",
      "amount_paise": 1520000,
      "description": "Equipment lease",
      "vendor": "Supplier B",
      "date": "2026-12-05"
    },
    {
      "invoice_id": "INV-103",
      "amount_paise": 1520000,
      "description": "Installation service",
      "vendor": "Supplier B",
      "date": "2026-12-06"
    },
    {
      "invoice_id": "INV-104",
      "amount_paise": 960000,
      "description": "Maintenance contract",
      "vendor": "Supplier C",
      "date": "2026-12-10"
    }
  ],
  "metadata": {
    "total_paise": 5000000,
    "count": 4,
    "date_range": ["2026-12-01", "2026-12-10"]
  }
}
```

### 4.3 Deterministic Verifier (REBUILT)

**Purpose:** Machine-verifiable checks against source. No LLM calls.

**File:** `backend/verifiers/deterministic.py`

**New Checks:**

```python
class DeterministicVerifier:
    def verify(
        self, 
        candidate: Candidate, 
        source: Source, 
        contract: Contract
    ) -> VerificationResult:
        """Run all deterministic checks"""
        findings = []
        
        # 1. Schema validation
        findings.extend(self._check_schema(candidate, contract))
        
        # 2. Count check (claimed vs actual)
        findings.extend(self._check_count(candidate))
        
        # 3. Sum check (if applicable)
        if hasattr(candidate, 'total_paise'):
            findings.extend(self._check_sum(candidate))
        
        # 4. Uniqueness check (no duplicate IDs)
        findings.extend(self._check_uniqueness(candidate, contract))
        
        # 5. Source coverage (every source ID appears in candidate)
        findings.extend(self._check_source_coverage(candidate, source, contract))
        
        # 6. Amount match (amounts match source for each ID)
        findings.extend(self._check_amount_match(candidate, source, contract))
        
        # 7. Unsupported IDs (no candidate IDs missing from source)
        findings.extend(self._check_unsupported_ids(candidate, source, contract))
        
        return VerificationResult(
            passed=len(findings) == 0,
            findings=findings,
            latency_ms=elapsed
        )
    
    def _check_source_coverage(
        self, 
        candidate: Candidate, 
        source: Source, 
        contract: Contract
    ) -> List[Finding]:
        """Every source record must appear in candidate"""
        findings = []
        
        # Extract identity keys from source
        source_ids = {self._extract_key(r, contract.identity) for r in source.records}
        
        # Extract identity keys from candidate
        candidate_ids = {self._extract_key(r, contract.identity) for r in candidate.records}
        
        # Find missing records
        missing = source_ids - candidate_ids
        
        for key in missing:
            source_record = source.find(key)
            source_row = source.records.index(source_record)
            
            findings.append(Finding(
                code="MISSING_RECORD",
                severity="ERROR",
                record_id=key[contract.identity[0]],  # e.g., "INV-103"
                field=contract.identity[0],
                observed_count=0,
                expected_count=1,
                evidence=[{
                    "source_id": source.source_id,
                    "row": source_row,
                    "excerpt": str(source_record)
                }],
                repairable=True,
                action="recover_record_from_source"
            ))
        
        return findings
    
    def _check_uniqueness(
        self, 
        candidate: Candidate, 
        contract: Contract
    ) -> List[Finding]:
        """No duplicate identity keys in candidate"""
        findings = []
        
        # Count occurrences of each identity key
        key_counts = {}
        for record in candidate.records:
            key = self._extract_key(record, contract.identity)
            key_str = str(key)
            key_counts[key_str] = key_counts.get(key_str, 0) + 1
        
        # Find duplicates
        for key_str, count in key_counts.items():
            if count > 1:
                findings.append(Finding(
                    code="DUPLICATE_RECORD",
                    severity="ERROR",
                    record_id=eval(key_str)[contract.identity[0]],
                    field=contract.identity[0],
                    observed_count=count,
                    expected_count=1,
                    evidence=[],
                    repairable=True,
                    action="deduplicate"
                ))
        
        return findings
    
    def _check_amount_match(
        self,
        candidate: Candidate,
        source: Source,
        contract: Contract
    ) -> List[Finding]:
        """Amounts in candidate must match source for each ID"""
        findings = []
        
        for record in candidate.records:
            key = self._extract_key(record, contract.identity)
            source_record = source.find(key)
            
            if source_record and record.get("amount_paise") != source_record.get("amount_paise"):
                findings.append(Finding(
                    code="AMOUNT_MISMATCH",
                    severity="ERROR",
                    record_id=key[contract.identity[0]],
                    field="amount_paise",
                    observed_value=record.get("amount_paise"),
                    expected_value=source_record.get("amount_paise"),
                    evidence=[{
                        "source_id": source.source_id,
                        "excerpt": f"Source: ₹{source_record['amount_paise']/100}"
                    }],
                    repairable=True,
                    action="correct_amount_from_source"
                ))
        
        return findings
```

### 4.4 Adversarial Auditor (REBUILT)

**Purpose:** Semantic verification with evidence citations. Only called if deterministic checks pass.

**File:** `backend/verifiers/adversarial.py`

**Key Changes:**

```python
class AdversarialAuditor:
    def review(
        self,
        task: str,
        candidate: Candidate,
        evidence: List[Evidence],
        rule_results: Dict[str, Any]
    ) -> AuditResult:
        """
        Review semantic claims with evidence.
        
        Args:
            task: Task description
            candidate: Worker's proposed output
            evidence: Source excerpts with stable IDs
            rule_results: Results from deterministic checks
        
        Returns:
            AuditResult with verdict, findings, citations
        """
        
        # Build prompt with evidence
        prompt = self._build_prompt(task, candidate, evidence, rule_results)
        
        # Call LLM
        response = self.client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=2000,
            temperature=0,
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse and validate response
        result = self._parse_response(response.content[0].text)
        
        # Validate evidence references
        self._validate_evidence_refs(result, evidence)
        
        return result
    
    def _build_prompt(
        self,
        task: str,
        candidate: Candidate,
        evidence: List[Evidence],
        rule_results: Dict
    ) -> str:
        """Build prompt with evidence package"""
        
        return f"""You are an adversarial auditor. Review the candidate output against source evidence.

TASK: {task}

CANDIDATE CLAIMS:
{json.dumps(candidate.claims, indent=2)}

CANDIDATE OUTPUT:
{json.dumps(candidate.records, indent=2)}

SOURCE EVIDENCE:
{self._format_evidence(evidence)}

DETERMINISTIC CHECK RESULTS:
{json.dumps(rule_results, indent=2)}

INSTRUCTIONS:
1. For each semantic claim in the candidate, cite evidence by ID
2. If a claim contradicts evidence, provide:
   - Finding code (SEMANTIC_ERROR)
   - Specific claim that failed
   - Evidence ID that contradicts it
   - Exact excerpt from evidence
3. If evidence is ambiguous or missing, return UNCERTAIN
4. Only cite evidence IDs that exist in the evidence list above

REQUIRED RESPONSE FORMAT:
{{
  "verdict": "PASS" | "FAIL" | "UNCERTAIN",
  "findings": [
    {{
      "code": "SEMANTIC_ERROR",
      "claim": "specific claim from candidate",
      "evidence_id": "src-INV-103",
      "excerpt": "exact quote from evidence",
      "explanation": "why this contradicts"
    }}
  ],
  "confidence": 0.0-1.0,
  "reason": "summary of assessment"
}}

Respond ONLY with valid JSON.
"""
    
    def _validate_evidence_refs(
        self,
        result: AuditResult,
        evidence: List[Evidence]
    ):
        """Ensure all cited evidence IDs exist"""
        evidence_ids = {e.id for e in evidence}
        
        for finding in result.findings:
            if finding.evidence_id not in evidence_ids:
                raise ValueError(
                    f"Auditor cited non-existent evidence ID: {finding.evidence_id}"
                )
```

### 4.5 Gate System

**Purpose:** Central orchestrator with release authorization.

**File:** `backend/gate.py`

**Complete Implementation:**

```python
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from contracts import Contract
from sources import Source
from workers import Worker
from verifiers.deterministic import DeterministicVerifier
from verifiers.adversarial import AdversarialAuditor
from database import Database
import uuid
from datetime import datetime, UTC

@dataclass
class Decision:
    execution_id: str
    request_id: str
    verdict: str  # VERIFIED, REPAIRED_VERIFIED, BLOCKED, UNVERIFIED, ERROR
    release_allowed: bool
    findings: List[Dict]
    attempts: List[Dict]
    source_id: str
    contract_id: str
    created_at: float

@dataclass
class ReleaseResult:
    status: str  # RELEASED, DUPLICATE, BLOCKED
    writes: int
    idempotency_key: str
    timestamp: float

class Gantry:
    """Main gate for verification and release authorization"""
    
    def __init__(
        self,
        contract: Contract,
        auditor: AdversarialAuditor,
        store: Database
    ):
        self.contract = contract
        self.auditor = auditor
        self.store = store
        self.deterministic = DeterministicVerifier()
    
    async def verify(
        self,
        worker: Worker,
        task: str,
        source: Source,
        request_id: str
    ) -> Decision:
        """
        Run full verification pipeline.
        
        Returns Decision with verdict and release authorization.
        """
        
        # 1. Check for duplicate request_id
        if self.store.request_exists(request_id):
            raise DuplicateRequestError(
                f"Request ID {request_id} already processed"
            )
        
        # 2. Generate execution ID
        execution_id = str(uuid.uuid4())
        
        # 3. Persist execution record
        self.store.create_execution(
            execution_id=execution_id,
            request_id=request_id,
            contract_id=f"{self.contract.id}@{self.contract.version}",
            source_id=source.source_id,
            task=task
        )
        
        # 4. Run initial attempt
        attempt_0 = await self._run_attempt(
            execution_id=execution_id,
            attempt_number=0,
            worker=worker,
            task=task,
            source=source,
            previous_findings=None
        )
        
        # 5. Decide if repair needed
        if attempt_0["findings"] and self._is_repairable(attempt_0["findings"]):
            # ONE repair allowed
            attempt_1 = await self._run_attempt(
                execution_id=execution_id,
                attempt_number=1,
                worker=worker,
                task=task,
                source=source,
                previous_findings=attempt_0["findings"]
            )
            
            final_attempt = attempt_1
            attempts = [attempt_0, attempt_1]
        else:
            final_attempt = attempt_0
            attempts = [attempt_0]
        
        # 6. Make decision
        decision = self._make_decision(
            execution_id=execution_id,
            request_id=request_id,
            source_id=source.source_id,
            attempts=attempts
        )
        
        # 7. Persist decision (CRITICAL: must succeed before release)
        try:
            self.store.save_decision(decision)
        except Exception as e:
            # Persistence failure = operational error, no release
            decision.verdict = "ERROR"
            decision.release_allowed = False
            raise PersistenceError(f"Failed to save decision: {e}")
        
        return decision
    
    async def _run_attempt(
        self,
        execution_id: str,
        attempt_number: int,
        worker: Worker,
        task: str,
        source: Source,
        previous_findings: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """Run one verification attempt"""
        
        start_time = datetime.now(UTC).timestamp()
        
        # 1. Run worker
        if previous_findings:
            # Repair attempt
            candidate = await worker.repair(
                task=task,
                findings=previous_findings,
                source=source
            )
        else:
            # Initial attempt
            candidate = await worker.propose(task=task, source=source)
        
        # 2. Run deterministic checks
        det_result = self.deterministic.verify(
            candidate=candidate,
            source=source,
            contract=self.contract
        )
        
        findings = det_result.findings
        check_results = {
            "deterministic": {
                "passed": det_result.passed,
                "checks_run": len(self.contract.required_checks) - 1,  # excluding semantic
                "latency_ms": det_result.latency_ms
            }
        }
        
        # 3. If deterministic checks pass, run auditor (if required)
        if det_result.passed and "semantic_audit" in self.contract.required_checks:
            evidence = source.to_evidence()
            
            try:
                audit_result = await self.auditor.review(
                    task=task,
                    candidate=candidate,
                    evidence=evidence,
                    rule_results=check_results
                )
                
                check_results["semantic"] = {
                    "verdict": audit_result.verdict,
                    "confidence": audit_result.confidence,
                    "latency_ms": audit_result.latency_ms,
                    "tokens_used": audit_result.tokens_used,
                    "cost_usd": audit_result.cost_usd
                }
                
                if audit_result.verdict == "FAIL":
                    findings.extend(audit_result.findings)
                elif audit_result.verdict == "UNCERTAIN":
                    findings.append({
                        "code": "UNCERTAIN_EVIDENCE",
                        "severity": "ERROR",
                        "reason": audit_result.reason
                    })
                
            except Exception as e:
                # Auditor error = SKIP, hold for safety
                check_results["semantic"] = {
                    "verdict": "SKIP",
                    "error": str(e)
                }
                findings.append({
                    "code": "AUDITOR_ERROR",
                    "severity": "ERROR",
                    "reason": f"Auditor unavailable: {e}"
                })
        
        # 4. Build attempt record
        attempt = {
            "attempt_number": attempt_number,
            "candidate": candidate.to_dict(),
            "findings": findings,
            "check_results": check_results,
            "latency_ms": int((datetime.now(UTC).timestamp() - start_time) * 1000),
            "tokens_used": check_results.get("semantic", {}).get("tokens_used", 0),
            "cost_usd": check_results.get("semantic", {}).get("cost_usd", 0.0)
        }
        
        # 5. Persist attempt
        self.store.save_attempt(execution_id, attempt)
        
        return attempt
    
    def _is_repairable(self, findings: List[Dict]) -> bool:
        """Check if findings can be repaired"""
        return any(f.get("repairable", False) for f in findings)
    
    def _make_decision(
        self,
        execution_id: str,
        request_id: str,
        source_id: str,
        attempts: List[Dict]
    ) -> Decision:
        """Make release decision based on attempts"""
        
        final_attempt = attempts[-1]
        findings = final_attempt["findings"]
        
        # Decision logic
        if len(findings) == 0:
            if len(attempts) == 1:
                verdict = "VERIFIED"
            else:
                verdict = "REPAIRED_VERIFIED"
            release_allowed = True
        else:
            # Check if any SKIP/UNCERTAIN/ERROR
            critical_codes = ["AUDITOR_ERROR", "UNCERTAIN_EVIDENCE", "SKIP"]
            has_critical = any(f.get("code") in critical_codes for f in findings)
            
            if has_critical:
                verdict = "UNVERIFIED"
            else:
                verdict = "BLOCKED"
            
            release_allowed = False
        
        return Decision(
            execution_id=execution_id,
            request_id=request_id,
            verdict=verdict,
            release_allowed=release_allowed,
            findings=findings,
            attempts=attempts,
            source_id=source_id,
            contract_id=f"{self.contract.id}@{self.contract.version}",
            created_at=datetime.now(UTC).timestamp()
        )
    
    async def release(
        self,
        execution_id: str,
        destination: 'Ledger'
    ) -> ReleaseResult:
        """
        Authorize and execute release to destination.
        
        CRITICAL: Reloads decision from database, enforces authorization,
        checks idempotency, writes atomically.
        """
        
        # 1. Reload decision from database (NEVER trust client)
        decision = self.store.load_decision(execution_id)
        
        if not decision:
            raise NotFoundError(f"Execution {execution_id} not found")
        
        # 2. Check release allowed
        if not decision.release_allowed:
            raise ReleaseBlockedError(
                f"Release blocked: verdict={decision.verdict}"
            )
        
        # 3. Check idempotency
        if self.store.already_released(execution_id, destination.name):
            return ReleaseResult(
                status="DUPLICATE",
                writes=0,
                idempotency_key=execution_id,
                timestamp=datetime.now(UTC).timestamp()
            )
        
        # 4. Get approved candidate from final attempt
        final_attempt = decision.attempts[-1]
        approved_candidate = final_attempt["candidate"]
        
        # 5. Write to destination (atomic)
        try:
            write_result = await destination.write(
                records=approved_candidate["records"],
                idempotency_key=execution_id,
                metadata={
                    "execution_id": execution_id,
                    "request_id": decision.request_id,
                    "verdict": decision.verdict,
                    "timestamp": datetime.now(UTC).isoformat()
                }
            )
        except Exception as e:
            # Write failed, record but don't mark as released
            self.store.record_release_failure(
                execution_id=execution_id,
                destination=destination.name,
                error=str(e)
            )
            raise ReleaseError(f"Write to {destination.name} failed: {e}")
        
        # 6. Mark as released
        self.store.mark_released(
            execution_id=execution_id,
            destination=destination.name,
            writes=write_result.count,
            timestamp=datetime.now(UTC).timestamp()
        )
        
        return ReleaseResult(
            status="RELEASED",
            writes=write_result.count,
            idempotency_key=execution_id,
            timestamp=datetime.now(UTC).timestamp()
        )
```

### 4.6 Worker Adapter

**Purpose:** Proposal and repair interface.

**File:** `backend/workers/invoice_worker.py`

**Interface:**

```python
from dataclasses import dataclass
from typing import List, Dict, Any
from sources import Source

@dataclass
class Candidate:
    claims: Dict[str, Any]
    records: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        return {
            "claims": self.claims,
            "records": self.records,
            "metadata": self.metadata
        }

class InvoiceWorker:
    """Worker for invoice extraction and reconciliation"""
    
    async def propose(self, task: str, source: Source) -> Candidate:
        """
        Generate candidate output with no side effects.
        
        Args:
            task: Task description
            source: Independent source with document references
        
        Returns:
            Candidate with claims and records
        """
        
        # Extract invoices from source document references
        records = await self._extract_invoices(source.metadata.get("document_refs", []))
        
        # Calculate claims
        total_paise = sum(r["amount_paise"] for r in records)
        count = len(records)
        
        return Candidate(
            claims={
                "count": count,
                "total_paise": total_paise,
                "currency": "INR"
            },
            records=records,
            metadata={
                "model": "claude-3.5-sonnet",
                "extraction_method": "structured_pdf_parsing",
                "timestamp": datetime.now(UTC).isoformat()
            }
        )
    
    async def repair(
        self,
        task: str,
        findings: List[Dict],
        source: Source
    ) -> Candidate:
        """
        Generate ONE corrected candidate based on structured findings.
        
        Args:
            task: Original task
            findings: Structured findings with codes and evidence
            source: Independent source (for recovery)
        
        Returns:
            Corrected candidate
        """
        
        # Load original candidate (from findings metadata)
        original_records = self._get_original_records(findings)
        
        # Apply corrections
        corrected_records = original_records.copy()
        
        for finding in findings:
            if finding["code"] == "MISSING_RECORD":
                # Recover from source
                record_id = finding["record_id"]
                source_record = source.find({"invoice_id": record_id})
                if source_record:
                    corrected_records.append(source_record)
            
            elif finding["code"] == "DUPLICATE_RECORD":
                # Deduplicate
                record_id = finding["record_id"]
                corrected_records = self._deduplicate(corrected_records, record_id)
            
            elif finding["code"] == "AMOUNT_MISMATCH":
                # Correct amount from source
                record_id = finding["record_id"]
                source_record = source.find({"invoice_id": record_id})
                if source_record:
                    for record in corrected_records:
                        if record["invoice_id"] == record_id:
                            record["amount_paise"] = source_record["amount_paise"]
        
        # Recompute claims
        total_paise = sum(r["amount_paise"] for r in corrected_records)
        count = len(corrected_records)
        
        return Candidate(
            claims={
                "count": count,
                "total_paise": total_paise,
                "currency": "INR"
            },
            records=corrected_records,
            metadata={
                "model": "claude-3.5-sonnet",
                "repair_applied": True,
                "timestamp": datetime.now(UTC).isoformat()
            }
        )
    
    def _deduplicate(self, records: List[Dict], record_id: str) -> List[Dict]:
        """Keep only first occurrence of duplicate ID"""
        seen = set()
        result = []
        
        for record in records:
            if record["invoice_id"] == record_id:
                if record["invoice_id"] not in seen:
                    result.append(record)
                    seen.add(record["invoice_id"])
            else:
                result.append(record)
        
        return result
```

---

## 5. Database Schema

**File:** `backend/database.py`

**New Schema:**

```sql
-- Executions table (one per request)
CREATE TABLE executions (
    execution_id TEXT PRIMARY KEY,
    request_id TEXT UNIQUE NOT NULL,
    contract_id TEXT NOT NULL,
    contract_version INTEGER NOT NULL,
    source_id TEXT NOT NULL,
    task TEXT NOT NULL,
    mode TEXT NOT NULL,  -- 'live' or 'synthetic'
    created_at INTEGER NOT NULL,
    final_verdict TEXT NOT NULL,
    release_allowed INTEGER NOT NULL,  -- 0 or 1 (boolean)
    delivery_state TEXT  -- NULL, 'RELEASED', 'FAILED'
);

CREATE INDEX idx_executions_request ON executions(request_id);
CREATE INDEX idx_executions_created ON executions(created_at DESC);

-- Attempts table (multiple per execution)
CREATE TABLE attempts (
    execution_id TEXT NOT NULL,
    attempt_number INTEGER NOT NULL,
    worker_claims TEXT NOT NULL,  -- JSON
    candidate_snapshot TEXT NOT NULL,  -- JSON
    findings TEXT NOT NULL,  -- JSON array
    check_results TEXT NOT NULL,  -- JSON
    tokens_used INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0.0,
    latency_ms INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (execution_id, attempt_number),
    FOREIGN KEY (execution_id) REFERENCES executions(execution_id)
);

-- Deliveries table (release tracking)
CREATE TABLE deliveries (
    execution_id TEXT PRIMARY KEY,
    destination TEXT NOT NULL,
    idempotency_key TEXT UNIQUE NOT NULL,
    approved_attempt INTEGER NOT NULL,
    writes_count INTEGER NOT NULL,
    write_outcome TEXT NOT NULL,  -- 'SUCCESS' or 'FAILED'
    delivered_at INTEGER NOT NULL,
    FOREIGN KEY (execution_id) REFERENCES executions(execution_id)
);

CREATE INDEX idx_deliveries_destination ON deliveries(destination);
CREATE INDEX idx_deliveries_delivered_at ON deliveries(delivered_at DESC);
```

**Migration from AgentGuard Schema:**

```python
def migrate_v1_to_v2(db_path: str):
    """
    Migrate from AgentGuard schema to Gantry schema.
    
    Preserves existing execution_traces as historical data.
    Creates new tables with additive schema.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create new tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS executions (
            execution_id TEXT PRIMARY KEY,
            request_id TEXT UNIQUE NOT NULL,
            contract_id TEXT NOT NULL,
            contract_version INTEGER NOT NULL,
            source_id TEXT NOT NULL,
            task TEXT NOT NULL,
            mode TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            final_verdict TEXT NOT NULL,
            release_allowed INTEGER NOT NULL,
            delivery_state TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            execution_id TEXT NOT NULL,
            attempt_number INTEGER NOT NULL,
            worker_claims TEXT NOT NULL,
            candidate_snapshot TEXT NOT NULL,
            findings TEXT NOT NULL,
            check_results TEXT NOT NULL,
            tokens_used INTEGER DEFAULT 0,
            cost_usd REAL DEFAULT 0.0,
            latency_ms INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            PRIMARY KEY (execution_id, attempt_number),
            FOREIGN KEY (execution_id) REFERENCES executions(execution_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS deliveries (
            execution_id TEXT PRIMARY KEY,
            destination TEXT NOT NULL,
            idempotency_key TEXT UNIQUE NOT NULL,
            approved_attempt INTEGER NOT NULL,
            writes_count INTEGER NOT NULL,
            write_outcome TEXT NOT NULL,
            delivered_at INTEGER NOT NULL,
            FOREIGN KEY (execution_id) REFERENCES executions(execution_id)
        )
    """)
    
    # Create indices
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_executions_request ON executions(request_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_executions_created ON executions(created_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_deliveries_destination ON deliveries(destination)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_deliveries_delivered_at ON deliveries(delivered_at DESC)")
    
    conn.commit()
    conn.close()
    
    print("✓ Migration complete. Old execution_traces table preserved.")
```

---

## 6. API Interfaces

**File:** `backend/main.py`

**New Endpoints:**

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from gate import Gantry, Decision, ReleaseResult
from contracts import ContractRegistry
from sources import SourceLoader
from workers.invoice_worker import InvoiceWorker
from workers.email_worker import EmailWorker
from database import Database

app = FastAPI(title="Gantry API", version="2.0.0")

db = Database("gantry.db")
contract_registry = ContractRegistry()
source_loader = SourceLoader()

# Request models
class ExecuteRequest(BaseModel):
    contract_id: str  # e.g., "invoice_batch@1"
    source_id: str  # e.g., "register-A"
    task: str
    request_id: str

class ReleaseRequest(BaseModel):
    destination: str  # e.g., "sandbox_ledger"

# Execute endpoint
@app.post("/execute")
async def execute_task(request: ExecuteRequest):
    """
    Execute task with verification.
    
    Returns:
        execution_id, verdict, release_allowed, findings
    """
    
    # Parse contract ID
    contract_name, version = request.contract_id.split("@")
    contract = contract_registry.get(contract_name, int(version))
    
    # Load source
    source = source_loader.load(request.source_id)
    
    # Get worker for contract type
    if contract.id == "invoice_batch":
        worker = InvoiceWorker()
    elif contract.id == "email_extraction":
        worker = EmailWorker()
    else:
        raise HTTPException(400, f"Unknown contract type: {contract.id}")
    
    # Create gate
    gate = Gantry(
        contract=contract,
        auditor=get_auditor(),
        store=db
    )
    
    # Run verification
    try:
        decision = await gate.verify(
            worker=worker,
            task=request.task,
            source=source,
            request_id=request.request_id
        )
    except DuplicateRequestError as e:
        raise HTTPException(409, str(e))
    except Exception as e:
        raise HTTPException(500, f"Verification failed: {e}")
    
    return {
        "execution_id": decision.execution_id,
        "verdict": decision.verdict,
        "release_allowed": decision.release_allowed,
        "findings": decision.findings,
        "attempts": len(decision.attempts),
        "source_id": decision.source_id,
        "contract_id": f"{contract.id}@{contract.version}"
    }

# Release endpoint
@app.post("/release/{execution_id}")
async def release_to_destination(execution_id: str, request: ReleaseRequest):
    """
    Release approved candidate to destination.
    
    Validates decision, checks idempotency, writes atomically.
    """
    
    # Create gate (only needs store)
    gate = Gantry(contract=None, auditor=None, store=db)
    
    # Get destination ledger
    destination = get_ledger(request.destination)
    
    # Execute release
    try:
        result = await gate.release(
            execution_id=execution_id,
            destination=destination
        )
    except ReleaseBlockedError as e:
        raise HTTPException(403, str(e))
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(500, f"Release failed: {e}")
    
    return {
        "status": result.status,
        "writes": result.writes,
        "idempotency_key": result.idempotency_key,
        "timestamp": result.timestamp
    }

# Get execution detail
@app.get("/executions/{execution_id}")
async def get_execution_detail(execution_id: str):
    """
    Return full execution details with both attempts, evidence, delivery state.
    """
    
    execution = db.get_execution(execution_id)
    if not execution:
        raise HTTPException(404, "Execution not found")
    
    attempts = db.get_attempts(execution_id)
    delivery = db.get_delivery(execution_id)
    
    # Load source for evidence display
    source = source_loader.load(execution["source_id"])
    
    return {
        "execution": execution,
        "attempts": attempts,
        "delivery": delivery,
        "source": source.to_dict(),
        "evidence": source.to_evidence()
    }

# List executions
@app.get("/executions")
async def list_executions(limit: int = 50, mode: str = None):
    """
    List recent executions with mode filter.
    
    Args:
        limit: Max results
        mode: Filter by 'live' or 'synthetic'
    """
    
    executions = db.get_recent_executions(limit=limit, mode=mode)
    
    return {
        "executions": executions,
        "count": len(executions)
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check with component status"""
    
    health = {
        "status": "healthy",
        "service": "Gantry API",
        "version": "2.0.0"
    }
    
    # Check database
    try:
        db.get_recent_executions(limit=1)
        health["database"] = "ok"
    except:
        health["database"] = "error"
        health["status"] = "degraded"
    
    # Check auditor
    if os.getenv("ANTHROPIC_API_KEY"):
        health["auditor"] = "enabled"
    else:
        health["auditor"] = "disabled"
    
    return health
```

---

## 7. Implementation Phases

### Phase 1: Core Gate System (4 hours)

**Goal:** Deterministic verification working end-to-end.

**Files to Create:**
- `backend/contracts.py`
- `backend/sources.py`
- `backend/gate.py`
- `backend/fixtures/invoice_register_A.json`

**Files to Modify:**
- `backend/verifiers/deterministic.py` (rebuild with source reconciliation)

**Tests:**
```python
# test_gate_core.py
def test_equal_totals_wrong_records():
    """Fixture A: Duplicate + missing, equal totals"""
    source = load_fixture("invoice_register_A.json")
    candidate = create_candidate_with_duplicate_and_missing()
    
    findings = deterministic.verify(candidate, source, contract)
    
    assert len(findings) == 2
    assert any(f["code"] == "DUPLICATE_RECORD" and f["record_id"] == "INV-102" for f in findings)
    assert any(f["code"] == "MISSING_RECORD" and f["record_id"] == "INV-103" for f in findings)
```

**Verification:**
- Run pytest: `pytest backend/test_gate_core.py -v`
- All deterministic checks working
- Findings include evidence references

### Phase 2: Repair & Release (3 hours)

**Goal:** Full flow with release authorization.

**Files to Create:**
- `backend/workers/invoice_worker.py`
- `backend/ledger.py` (sandbox ledger)

**Files to Modify:**
- `backend/gate.py` (add release method)
- `backend/database.py` (add deliveries table)

**Tests:**
```python
# test_repair_release.py
def test_repair_then_release():
    """Full flow: detect → repair → reverify → release"""
    gate = Gantry(contract, auditor, db)
    ledger = SandboxLedger()
    
    # Initial verification
    decision = await gate.verify(worker, task, source, "req-001")
    
    assert decision.verdict == "REPAIRED_VERIFIED"
    assert decision.release_allowed == True
    assert len(decision.attempts) == 2
    
    # Release
    result = await gate.release(decision.execution_id, ledger)
    
    assert result.status == "RELEASED"
    assert result.writes == 4
    assert ledger.count() == 4
    
    # Duplicate release attempt
    result2 = await gate.release(decision.execution_id, ledger)
    
    assert result2.status == "DUPLICATE"
    assert result2.writes == 0
    assert ledger.count() == 4  # Still 4, no duplicate
```

**Verification:**
- Repair fixes issues
- Re-verification runs all checks
- Release only happens after persisted decision
- Idempotency prevents duplicate writes

### Phase 3: Evidence System (2 hours)

**Goal:** Adversarial audit with evidence citations.

**Files to Create:**
- `backend/fixtures/semantic_fixture.json`

**Files to Modify:**
- `backend/verifiers/adversarial.py` (rebuild with evidence)

**Tests:**
```python
# test_auditor_evidence.py
def test_semantic_with_evidence_citation():
    """Auditor must cite evidence for semantic findings"""
    candidate = create_candidate_with_wrong_semantic_claim()
    evidence = source.to_evidence()
    
    result = await auditor.review(task, candidate, evidence, {})
    
    assert result.verdict == "FAIL"
    assert len(result.findings) > 0
    
    finding = result.findings[0]
    assert finding["code"] == "SEMANTIC_ERROR"
    assert finding["evidence_id"] in [e.id for e in evidence]
    assert finding["excerpt"] is not None
```

**Verification:**
- Evidence package sent to LLM
- Citations validated against source
- UNCERTAIN verdict on ambiguous evidence

### Phase 4: Database & API (2 hours)

**Goal:** HTTP endpoints with proper persistence.

**Files to Modify:**
- `backend/main.py` (rebuild endpoints)
- `backend/database.py` (new schema)
- `backend/models.py` (new models)

**Tests:**
```bash
# Integration tests
curl -X POST /execute \
  -H "Content-Type: application/json" \
  -d '{"contract_id":"invoice_batch@1","source_id":"register-A","task":"Prepare import","request_id":"req-001"}'

# Should return: execution_id, verdict, release_allowed

curl -X POST /release/{execution_id} \
  -d '{"destination":"sandbox_ledger"}'

# Should return: status=RELEASED, writes=4

curl -X POST /release/{execution_id} \
  -d '{"destination":"sandbox_ledger"}'

# Should return: status=DUPLICATE, writes=0
```

**Verification:**
- Both attempts stored separately
- Delivery tracking works
- Idempotency enforced

### Phase 5: Frontend (3 hours)

**Goal:** UI showing source vs candidate, evidence, delivery.

**Files to Create:**
- `frontend/src/components/SourceComparison.tsx`
- `frontend/src/components/ExecutionDetail.tsx`
- `frontend/src/components/DeliveryState.tsx`

**Files to Modify:**
- `frontend/src/components/ExecutionList.tsx` (remove mock data)
- `frontend/src/App.tsx` (add new views)

**Visual Requirements:**
- Side-by-side: source register vs candidate output
- Findings highlighted with evidence links
- Attempt 0 vs Attempt 1 comparison
- Delivery state indicator
- "Release" button (enabled only if release_allowed)

**Verification:**
- Dashboard shows real data
- No mock data anywhere
- Evidence citations clickable
- Delivery state accurate

### Phase 6: Demo & Testing (2 hours)

**Goal:** Polished demo with honest results.

**Files to Create:**
- `demo_gantry.py` (demo script)
- `docs/RESULTS.md` (measurement report)

**Demo Script:**
```python
#!/usr/bin/env python3
"""Gantry Demo - Invoice Reconciliation"""

print("="*60)
print("  GANTRY DEMO: Invoice Reconciliation")
print("="*60)

# 1. Show source
print("\n[SOURCE REGISTER]")
source = load_source("register-A")
print(f"  4 invoices, Total: ₹{source.total_paise/100:,.2f}")
for record in source.records:
    print(f"  • {record['invoice_id']}: ₹{record['amount_paise']/100:,.2f}")

# 2. Show candidate
print("\n[WORKER CANDIDATE]")
print(f"  Claims: 4 invoices, Total: ₹50,000.00 ✓")
print("  Everything matches... or does it?")

# 3. Run verification
print("\n[RUNNING GANTRY VERIFICATION...]")
decision = await gate.verify(worker, task, source, "demo-001")

print(f"\n[FINDINGS]")
for finding in decision.findings:
    print(f"  ⚠️  {finding['code']}: {finding['record_id']}")

print(f"\n[LEDGER STATUS]")
print(f"  Records written: 0 (release blocked)")

# 4. Show repair
if decision.verdict == "REPAIRED_VERIFIED":
    print(f"\n[REPAIR APPLIED]")
    print(f"  • Removed duplicate INV-102")
    print(f"  • Recovered missing INV-103")
    print(f"  • Re-verified all checks: PASS ✓")

# 5. Release
print(f"\n[RELEASING TO LEDGER...]")
result = await gate.release(decision.execution_id, ledger)
print(f"  Status: {result.status}")
print(f"  Records written: {result.writes}")

# 6. Show SKIP scenario
print(f"\n[TESTING SAFETY NET: Auditor SKIP]")
# Simulate SKIP
decision2 = await gate.verify(worker_with_skip, task, source, "demo-002")
print(f"  Verdict: {decision2.verdict}")
print(f"  Release allowed: {decision2.release_allowed}")
print(f"  Ledger writes: 0 (held for safety)")

print("\n" + "="*60)
print("  DEMO COMPLETE")
print("="*60)
```

**Verification:**
- Demo runs end-to-end
- Results documented honestly
- Limitations stated clearly

---

## 8. Demo Requirements

### The Killer Demo (3 minutes)

**0:00-0:30 | THE SETUP**
```
"Four invoices. Total: ₹50,000. Count: 4."
→ Show source register (4 rows)
→ Show worker output (4 rows)
→ Highlight: count ✓, total ✓
"Everything matches, right?"
```

**0:30-1:20 | THE REVEAL**
```
"Let's ask Gantry to verify against the SOURCE."
→ Run verification
→ Show findings:
  • DUPLICATE: INV-102 appears twice
  • MISSING: INV-103 not in candidate
→ Show ledger: 0 writes
"Even though totals matched, Gantry caught it by checking against 
the independent source register."
```

**1:20-2:30 | THE FIX**
```
"Gantry requests ONE repair."
→ Show repair:
  • Remove duplicate INV-102
  • Recover INV-103 from source
→ Show re-verification:
  • All checks pass ✓
→ Show decision: REPAIRED_VERIFIED
→ Click "Release to Ledger"
→ Show ledger: 4 records written (correct ones)
```

**2:30-3:00 | THE SAFETY NET**
```
"What if the auditor is unavailable?"
→ Rerun with SKIP
→ Show verdict: UNVERIFIED
→ Show ledger: Still 4 records (no duplicate write)
"Nothing ships without passing EVERY required check."
```

### Visual Requirements

**Source vs Candidate Comparison:**
```
┌─────────────────────────────────────────────────────────┐
│ SOURCE REGISTER (Truth)   │   WORKER CANDIDATE          │
├─────────────────────────────────────────────────────────┤
│ INV-101  ₹10,000  ✓       │   INV-101  ₹10,000  ✓      │
│ INV-102  ₹15,200  ⚠️       │   INV-102  ₹15,200  ⚠️ DUP │
│ INV-103  ₹15,200  ⚠️ MISS  │   INV-102  ₹15,200  ⚠️ DUP │
│ INV-104  ₹9,600   ✓       │   INV-104  ₹9,600   ✓      │
├─────────────────────────────────────────────────────────┤
│ Total: ₹50,000 ✓          │   Total: ₹50,000 ✓         │
│ Count: 4 ✓                │   Count: 4 ✓               │
└─────────────────────────────────────────────────────────┘

FINDINGS:
⚠️  DUPLICATE_RECORD: INV-102 (observed: 2, expected: 1)
    Evidence: register-A, row 2
    Action: deduplicate

⚠️  MISSING_RECORD: INV-103 (observed: 0, expected: 1)
    Evidence: register-A, row 3
    Action: recover_record_from_source

LEDGER: 0 writes (release blocked)
```

---

## 9. Critical Requirements

### P0 (Showstoppers - Must Fix)

1. **✅ Skipped audit produces VERIFIED**
   - **Fix:** Only PASS/REPAIRED_VERIFIED allows release
   - **Test:** Simulate SKIP → verify no writes

2. **✅ Auditor sees only worker's story**
   - **Fix:** Send independent source excerpts with stable IDs
   - **Test:** Verify evidence IDs in audit request

3. **✅ Rerunning same regex ignores missing records**
   - **Fix:** Source reconciliation checks every source ID in candidate
   - **Test:** Fixture A must detect missing INV-103

4. **✅ Retry overwrites evidence**
   - **Fix:** Store attempt 0 and attempt 1 separately
   - **Test:** Query database, verify both attempts exist

5. **✅ Client supplies local server path**
   - **Fix:** Only accept approved source IDs from fixtures
   - **Test:** Try arbitrary path → 400 error

6. **✅ Backend failure shows fabricated successes**
   - **Fix:** Remove all mock data, show error state
   - **Test:** Stop backend, verify frontend shows error

### P1 (Must Have - Core Functionality)

1. **✅ Validation assumes email fields**
   - **Fix:** Contract-based verification, versioned schemas
   - **Test:** Run invoice and email through same engine

2. **✅ Live provider compatibility unproven**
   - **Fix:** Pin tested SDK version, validate responses
   - **Test:** One known pass, one known fail with real API

3. **✅ Concurrent requests share mutable state**
   - **Fix:** Isolated connections, unique execution IDs
   - **Test:** Run 2 executions simultaneously, verify no cross-contamination

4. **✅ Hardcoded UI selection, static graph**
   - **Fix:** Bind to real execution IDs, show repair path only if occurred
   - **Test:** Execute task, verify UI updates with real execution

### Decision Rules (Non-Negotiable)

```python
# ONLY these verdicts allow release:
RELEASE_ALLOWED = ["VERIFIED", "REPAIRED_VERIFIED"]

# ALL of these block release:
RELEASE_BLOCKED = [
    "BLOCKED",      # Checks failed after repair
    "UNVERIFIED",   # SKIP/missing evidence/ambiguous
    "ERROR",        # Worker crash/malformed/internal error
    "PENDING"       # Still running checks
]

# Release logic:
if decision.verdict in RELEASE_ALLOWED:
    # Check idempotency
    if not already_released(execution_id, destination):
        # Write atomically
        destination.write(approved_candidate)
        mark_released(execution_id, destination)
else:
    raise ReleaseBlockedError(decision.verdict)
```

---

## 10. Testing Strategy

### Unit Tests

```python
# test_deterministic.py
def test_missing_record_detection()
def test_duplicate_record_detection()
def test_amount_mismatch_detection()
def test_unsupported_id_detection()
def test_source_coverage_complete()

# test_auditor.py
def test_evidence_citation_required()
def test_evidence_id_validation()
def test_uncertain_verdict_on_ambiguous()
def test_skip_on_api_error()

# test_gate.py
def test_verified_on_first_attempt()
def test_repaired_verified_after_repair()
def test_blocked_on_failed_repair()
def test_unverified_on_skip()
def test_error_on_worker_crash()

# test_release.py
def test_release_requires_persisted_decision()
def test_idempotency_prevents_duplicate_writes()
def test_release_blocked_on_unverified()
def test_concurrent_releases_handled()
```

### Integration Tests

```python
# test_end_to_end.py
def test_full_flow_fixture_a():
    """End-to-end: duplicate+missing → repair → release"""
    
    # Setup
    gate = Gantry(contract, auditor, db)
    worker = InvoiceWorker()
    source = load_fixture("register-A")
    ledger = SandboxLedger()
    
    # Inject duplicate+missing into worker
    worker.inject_error("duplicate_and_missing")
    
    # Verify
    decision = await gate.verify(worker, "Import invoices", source, "test-001")
    
    # Assertions
    assert decision.verdict == "REPAIRED_VERIFIED"
    assert len(decision.attempts) == 2
    assert any(f["code"] == "DUPLICATE_RECORD" for f in decision.attempts[0]["findings"])
    assert any(f["code"] == "MISSING_RECORD" for f in decision.attempts[0]["findings"])
    assert len(decision.attempts[1]["findings"]) == 0  # Repair fixed issues
    
    # Release
    result = await gate.release(decision.execution_id, ledger)
    
    assert result.status == "RELEASED"
    assert result.writes == 4
    assert ledger.has_record("INV-103")  # Missing one recovered
    assert ledger.count_id("INV-102") == 1  # Duplicate removed

def test_skip_blocks_release():
    """SKIP verdict prevents any writes"""
    
    # Setup with mock auditor that returns SKIP
    gate = Gantry(contract, mock_auditor_skip, db)
    
    # Verify
    decision = await gate.verify(worker, task, source, "test-002")
    
    assert decision.verdict == "UNVERIFIED"
    assert decision.release_allowed == False
    
    # Attempt release
    with pytest.raises(ReleaseBlockedError):
        await gate.release(decision.execution_id, ledger)
    
    assert ledger.count() == 0  # Nothing written

def test_duplicate_request_id():
    """Same request_id returns cached result"""
    
    decision1 = await gate.verify(worker, task, source, "test-003")
    
    with pytest.raises(DuplicateRequestError):
        decision2 = await gate.verify(worker, task, source, "test-003")
```

### Acceptance Tests (From Guide)

| Test | Expected Result |
|------|-----------------|
| Valid complete batch | VERIFIED, one approved delivery, no repair |
| Duplicate + omission with equal totals | Both IDs identified before LLM call. One repair releases complete batch. |
| Wrong amount with compensating error | Both field mismatches found even when sum agrees |
| Valid format but invented ID | Unsupported ID identified against source |
| Wrong semantic claim with valid numbers | Source excerpt cited. Corrected claim passes fresh review. |
| Ambiguous or unreadable evidence | UNVERIFIED, no write |
| SKIP/timeout/unavailable service | UNVERIFIED on either attempt, no write, no repair for outage |
| Invalid JSON/contradictory pass | ERROR or UNVERIFIED, no write |
| Worker crash/invalid types | Controlled failure, no accidental pass |
| Retry repeats error | BLOCKED, max 2 attempts, no write |
| Persistence failure | No release, visible error |
| Duplicate requests | No duplicate batch, no mixed traces |
| Restart after repair | Both attempts still visible |
| API down | Explicit offline state, no invented rows |

---

## 11. File Structure

```
C:\goa buildathon\
│
├── backend/
│   ├── contracts.py                    # NEW - Contract system
│   ├── sources.py                      # NEW - Source management
│   ├── gate.py                         # NEW - Gantry gate
│   ├── ledger.py                       # NEW - Sandbox ledger
│   │
│   ├── workers/
│   │   ├── invoice_worker.py           # NEW - Invoice worker
│   │   └── email_worker.py             # MODIFY - Keep for compatibility
│   │
│   ├── verifiers/
│   │   ├── deterministic.py            # REBUILD - Source reconciliation
│   │   └── adversarial.py              # REBUILD - Evidence-based
│   │
│   ├── database.py                     # REBUILD - New schema
│   ├── models.py                       # REBUILD - New models
│   ├── main.py                         # REBUILD - New endpoints
│   │
│   ├── fixtures/
│   │   ├── invoice_register_A.json     # NEW - Source register
│   │   ├── invoice_documents/          # NEW - PDF invoices
│   │   └── email_source.json           # NEW - Email source
│   │
│   ├── test_contracts.py               # NEW
│   ├── test_sources.py                 # NEW
│   ├── test_gate.py                    # NEW
│   ├── test_deterministic.py           # REBUILD
│   ├── test_adversarial.py             # REBUILD
│   ├── test_release.py                 # NEW
│   └── test_end_to_end.py              # NEW
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SourceComparison.tsx    # NEW
│   │   │   ├── ExecutionDetail.tsx     # NEW
│   │   │   ├── DeliveryState.tsx       # NEW
│   │   │   ├── ExecutionList.tsx       # MODIFY - Remove mocks
│   │   │   └── ExecutionGraph.tsx      # MODIFY - Show repair path
│   │   │
│   │   ├── api.ts                      # MODIFY - New endpoints
│   │   ├── App.tsx                     # MODIFY - New views
│   │   └── index.css                   # MODIFY - Goa branding
│   │
│   └── package.json                    # Same
│
├── docs/
│   ├── GANTRY_CONTEXT.md               # This file
│   ├── RESULTS.md                      # NEW - Measurement results
│   └── SCREENSHOT_GUIDE.md             # Update for new UI
│
├── demo_gantry.py                      # NEW - Demo script
├── QUICKSTART.md                       # Update for Gantry
└── README.md                           # Update for Gantry

PRESERVE (Don't Delete):
- .git/
- docs/superpowers/
- AgentGuard-*.md (historical reference)
- Existing PPT files (may reuse slides)
```

---

## 12. Success Criteria

After implementation, verify:

**Core Functionality:**
- ✅ Fixture A detected: DUPLICATE INV-102, MISSING INV-103
- ✅ One repair fixes both issues
- ✅ Re-verification passes all checks
- ✅ Release writes exactly 4 records
- ✅ Second release attempt returns DUPLICATE, writes 0

**Safety:**
- ✅ SKIP verdict → no writes
- ✅ Persistence failure → no release
- ✅ Same request_id → DuplicateRequestError
- ✅ Concurrent executions → no cross-contamination

**Evidence:**
- ✅ Auditor cites evidence IDs
- ✅ Evidence IDs validated against source
- ✅ Findings include source row references

**UI:**
- ✅ Dashboard shows real data only
- ✅ Source vs candidate comparison visible
- ✅ Both attempts displayed
- ✅ Delivery state accurate
- ✅ No mock data anywhere

**Testing:**
- ✅ All unit tests pass
- ✅ All integration tests pass
- ✅ All acceptance tests pass
- ✅ Demo runs end-to-end

**Documentation:**
- ✅ README updated with Gantry identity
- ✅ Results documented honestly
- ✅ Limitations stated clearly
- ✅ Setup commands tested

---

## 13. Next Steps

**Ready to implement?**

1. Read this context file thoroughly
2. Set up development environment
3. Start with Phase 1: Core Gate System
4. Test after each phase
5. Commit atomically to GitHub
6. Push after each completed phase

**Commands to start:**
```bash
cd "C:\goa buildathon"

# Create new branch for Gantry rebuild
git checkout -b gantry-rebuild

# Start Phase 1
mkdir -p backend/contracts backend/sources backend/fixtures
touch backend/contracts.py
touch backend/sources.py
touch backend/gate.py

# Run tests after each component
pytest backend/test_gate.py -v
```

---

## 14. Critical Reminders

1. **Source Independence:** Load source BEFORE worker runs
2. **Explicit Release:** Verification ≠ Authorization
3. **Idempotency:** Use execution_id as write key
4. **Attempt Preservation:** Never overwrite attempt 0
5. **Evidence Chain:** Every finding cites source
6. **Decision Rules:** Only PASS verdicts allow release
7. **Honest Results:** Measure, don't invent
8. **Safety First:** SKIP/ERROR/UNVERIFIED = hold

---

**This is Gantry. Let's build it right.**

---

*Last Updated: 2026-12-30*  
*Version: 2.0*  
*Status: Ready for Implementation*
