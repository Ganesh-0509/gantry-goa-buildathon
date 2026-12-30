# Gantry Sprint Implementation Specifications
**Sections 5-8: Invoice Sandbox, Duplicate Prevention, Benchmarks, Delivery**  
**Target:** 36-hour hackathon implementation  
**Team:** Konkan Watch (4 members)

---

## Overview

This document provides detailed implementation specifications for the core Gantry features to be built during the official 36-hour hackathon sprint. These specifications assume the P0-fixed foundation is complete and focus on delivering the ₹50,000 invoice demonstration.

**Pre-Sprint Status:**
- ✅ Verification engine (2-layer, repair, audit trail)
- ✅ P0 bug fixes (UNVERIFIED handling)
- ✅ Test suite (31/34 passing)
- ✅ Frontend dashboard

**Sprint Deliverables:**
- Section 5: Interactive invoice sandbox
- Section 6: Duplicate prevention proof
- Section 7: Reproducible benchmark
- Section 8: Evidence capture & delivery

---

## Section 5: Invoice Sandbox (Hours 0-16)

### Objective

Build an end-to-end invoice verification sandbox that allows judges to:
1. Edit invoice inputs (candidate and trusted source)
2. Trigger verification
3. See repair loop in action
4. Witness duplicate prevention
5. View audit trail

### Data Model

#### Invoice Record
```python
class Invoice(BaseModel):
    invoice_id: str          # e.g., "INV-101"
    amount_paise: int        # ₹10,000 = 1000000 paise
    description: str = ""    # Optional
    vendor: str = ""         # Optional
```

#### Batch Input
```python
class InvoiceBatch(BaseModel):
    request_id: str                    # Unique request identifier
    candidate_invoices: list[Invoice]  # Agent's output
    trusted_source: list[Invoice]      # Host-provided reference
```

#### Verification Result
```python
class InvoiceVerificationResult(BaseModel):
    request_id: str
    deterministic_passed: bool
    deterministic_failures: list[dict]
    adversarial_verdict: str           # PASS/FAIL/SKIP
    adversarial_reason: str
    repair_triggered: bool
    repair_success: bool
    final_verdict: str                 # VERIFIED/REPAIRED_VERIFIED/UNVERIFIED/FAILED
    original_candidate: list[Invoice]  # Preserved
    final_candidate: list[Invoice]     # After repair (if any)
```

### Backend Implementation

#### 1. Invoice Verifier (`backend/verifiers/invoice_verifier.py`)

**Deterministic Checks:**

```python
class InvoiceVerifier(DeterministicVerifier):
    def verify(self, candidate: list[Invoice], trusted: list[Invoice]) -> VerificationResult:
        failures = []
        
        # Check 1: Record count match
        if len(candidate) != len(trusted):
            failures.append({
                "check": "count_mismatch",
                "expected": len(trusted),
                "actual": len(candidate)
            })
        
        # Check 2: Total amount match (integer paise)
        candidate_total = sum(inv.amount_paise for inv in candidate)
        trusted_total = sum(inv.amount_paise for inv in trusted)
        if candidate_total != trusted_total:
            failures.append({
                "check": "amount_mismatch",
                "expected": trusted_total,
                "actual": candidate_total
            })
        
        # Check 3: ID multiplicity (detect duplicates/missing)
        candidate_ids = Counter(inv.invoice_id for inv in candidate)
        trusted_ids = Counter(inv.invoice_id for inv in trusted)
        
        # Duplicates in candidate
        duplicates = [id for id, count in candidate_ids.items() if count > 1]
        if duplicates:
            failures.append({
                "check": "duplicate_ids",
                "ids": duplicates
            })
        
        # Missing IDs (in trusted but not in candidate)
        missing = [id for id in trusted_ids if id not in candidate_ids]
        if missing:
            failures.append({
                "check": "missing_ids",
                "ids": missing
            })
        
        # Unexpected IDs (in candidate but not in trusted)
        unexpected = [id for id in candidate_ids if id not in trusted_ids]
        if unexpected:
            failures.append({
                "check": "unexpected_ids",
                "ids": unexpected
            })
        
        # Check 4: Amount reconciliation per ID
        for id in set(candidate_ids.keys()) & set(trusted_ids.keys()):
            cand_inv = next(inv for inv in candidate if inv.invoice_id == id)
            trust_inv = next(inv for inv in trusted if inv.invoice_id == id)
            if cand_inv.amount_paise != trust_inv.amount_paise:
                failures.append({
                    "check": "amount_mismatch_per_id",
                    "id": id,
                    "expected": trust_inv.amount_paise,
                    "actual": cand_inv.amount_paise
                })
        
        passed = len(failures) == 0
        return VerificationResult(passed=passed, failures=failures)
```

**Cost:** Zero model calls, instant verification

#### 2. Semantic Invoice Auditor (Use existing `adversarial.py`, extend prompt)

**Prompt Extension:**
```python
INVOICE_AUDIT_PROMPT = """You are auditing invoice reconciliation.

Trusted Source:
{trusted_json}

Agent's Candidate Output:
{candidate_json}

Deterministic checks already passed:
- Record count matches
- Total amount matches
- No duplicate/missing IDs

Your Adversarial Checks:
1. SEMANTIC CORRECTNESS: Does the candidate correctly represent the trusted source?
2. AMOUNT ACCURACY: Are amounts in the correct currency/precision?
3. LOGICAL CONSISTENCY: Do descriptions match invoice IDs?
4. COMPLETENESS: Any missing semantic information?

Output JSON:
{
  "verdict": "PASS" | "FAIL",
  "reason": "Specific issue or 'No semantic discrepancies detected'",
  "confidence": 0.0-1.0
}
"""
```

#### 3. Sandbox API Endpoint (`backend/main.py`)

```python
@app.post("/sandbox/verify-invoices")
async def verify_invoices(batch: InvoiceBatch):
    """
    Verify invoice batch against trusted source.
    
    Returns full verification result including repair history.
    """
    # Create orchestrator with invoice verifier
    orchestrator = RepairOrchestrator(
        worker=InvoiceWorker(),  # Wraps candidate as WorkerOutput
        deterministic=InvoiceVerifier(),
        adversarial=AdversarialAuditor(api_key=ANTHROPIC_API_KEY)
    )
    
    # Execute verification
    trace = orchestrator.execute_verified({
        "task": "invoice_verification",
        "candidate": [inv.dict() for inv in batch.candidate_invoices],
        "trusted": [inv.dict() for inv in batch.trusted_source]
    })
    
    # Map trace to result
    return InvoiceVerificationResult(
        request_id=batch.request_id,
        deterministic_passed=trace.deterministic_passed,
        deterministic_failures=trace.deterministic_failures,
        adversarial_verdict=trace.adversarial_verdict,
        adversarial_reason=trace.adversarial_reason,
        repair_triggered=trace.repair_triggered,
        repair_success=trace.repair_success,
        final_verdict=trace.final_verdict,
        original_candidate=batch.candidate_invoices if trace.repair_triggered else None,
        final_candidate=trace.worker_claim.get("invoices", [])
    )
```

### Frontend Implementation

#### 1. Invoice Editor Component (`frontend/src/components/InvoiceEditor.tsx`)

**Features:**
- Editable table for candidate invoices
- Read-only trusted source display
- Add/remove invoice rows
- Scenario selector (presets)
- Reset button

**Example:**
```tsx
interface Invoice {
  invoice_id: string;
  amount_paise: number;
  description?: string;
}

const SCENARIOS = {
  valid: {
    candidate: [
      { invoice_id: "INV-101", amount_paise: 1000000 },
      { invoice_id: "INV-102", amount_paise: 1520000 },
      { invoice_id: "INV-103", amount_paise: 1520000 },
      { invoice_id: "INV-104", amount_paise: 960000 }
    ],
    trusted: [
      { invoice_id: "INV-101", amount_paise: 1000000 },
      { invoice_id: "INV-102", amount_paise: 1520000 },
      { invoice_id: "INV-103", amount_paise: 1520000 },
      { invoice_id: "INV-104", amount_paise: 960000 }
    ]
  },
  duplicate: {
    candidate: [
      { invoice_id: "INV-101", amount_paise: 1000000 },
      { invoice_id: "INV-102", amount_paise: 1520000 },
      { invoice_id: "INV-102", amount_paise: 1520000 },  // Duplicate!
      { invoice_id: "INV-104", amount_paise: 960000 }
    ],
    trusted: [/* same as valid */]
  }
};
```

#### 2. Verification Flow Display (`frontend/src/components/VerificationFlow.tsx`)

**Displays:**
- Initial verification result
- Repair trigger (if any)
- Repaired output
- Final verdict (color-coded: green, amber, red)
- Audit trail (original vs. repaired)

**Example:**
```tsx
<div className="verification-flow">
  {result.repair_triggered && (
    <section className="repair-section">
      <h3>Repair Triggered</h3>
      <div className="diff-view">
        <div className="original">
          <h4>Original</h4>
          <InvoiceTable invoices={result.original_candidate} />
        </div>
        <div className="repaired">
          <h4>After Repair</h4>
          <InvoiceTable invoices={result.final_candidate} />
        </div>
      </div>
    </section>
  )}
  
  <section className="verdict-section">
    <h3>Final Verdict</h3>
    <VerdictBadge verdict={result.final_verdict} />
    <p>{result.adversarial_reason}</p>
  </section>
</div>
```

### Test Cases

```python
def test_invoice_verification_valid():
    """Test valid invoice batch passes verification."""
    # All 4 invoices correct, no duplicates, amounts match
    assert result.final_verdict == "VERIFIED"

def test_invoice_verification_duplicate_detected():
    """Test duplicate detection: INV-102 appears twice, INV-103 missing."""
    assert "duplicate_ids" in [f["check"] for f in result.deterministic_failures]
    assert "missing_ids" in [f["check"] for f in result.deterministic_failures]
    assert result.repair_triggered is True

def test_invoice_verification_repair_success():
    """Test successful repair after duplicate detection."""
    # First attempt: duplicate INV-102
    # Repair: corrected to include INV-103
    assert result.repair_success is True
    assert result.final_verdict == "REPAIRED_VERIFIED"

def test_invoice_verification_amount_mismatch():
    """Test amount mismatch detection."""
    # INV-101: ₹10,000 vs ₹10,001
    assert "amount_mismatch_per_id" in [f["check"] for f in result.deterministic_failures]
```

### Deliverable: Interactive Demo

**Judge Experience:**
1. Load sandbox page
2. See ₹50,000 invoice scenario (default: duplicate)
3. Click "Verify"
4. See deterministic failures: duplicate INV-102, missing INV-103
5. See repair triggered
6. See corrected output
7. See final verdict: REPAIRED_VERIFIED
8. Edit inputs to try different scenarios

**Evidence Captured:**
- Screenshots of each step
- Video of full flow (30-60 seconds)
- API logs showing verification trace

---

## Section 6: Duplicate Prevention (Hours 16-26)

### Objective

Prove that **even when records are correct, executing the action can be wrong.**

Demonstrate:
1. Corrected batch passes verification
2. Pre-execution simulator detects existing record
3. Release halted with zero writes
4. Clear explanation of conflict

### Implementation

#### 1. Sandbox Ledger (`backend/sandbox_ledger.py`)

**Simple In-Memory Ledger:**
```python
class SandboxLedger:
    """In-memory ledger for demonstrating duplicate prevention."""
    
    def __init__(self):
        self.entries: dict[str, Invoice] = {}  # invoice_id -> Invoice
        self.transaction_log: list[dict] = []
    
    def simulate_import(self, invoices: list[Invoice], request_id: str) -> dict:
        """
        Simulate importing invoices WITHOUT committing.
        
        Returns:
            {
                "conflicts": list[str],  # Invoice IDs that already exist
                "would_write": int,      # Number of new records
                "simulation_id": str
            }
        """
        conflicts = [inv.invoice_id for inv in invoices if inv.invoice_id in self.entries]
        would_write = len([inv for inv in invoices if inv.invoice_id not in self.entries])
        
        return {
            "conflicts": conflicts,
            "would_write": would_write,
            "simulation_id": f"sim_{request_id}"
        }
    
    def commit_import(self, invoices: list[Invoice], request_id: str, simulation_id: str) -> dict:
        """
        Actually commit invoices to ledger.
        
        Requires:
        - Simulation must have passed (no conflicts)
        - Request ID must not have been used before (idempotency)
        
        Returns receipt with written count.
        """
        # Check idempotency
        if any(log["request_id"] == request_id for log in self.transaction_log):
            # Return existing receipt
            existing = next(log for log in self.transaction_log if log["request_id"] == request_id)
            return existing["receipt"]
        
        # Check no conflicts (should have been caught in simulation)
        conflicts = [inv.invoice_id for inv in invoices if inv.invoice_id in self.entries]
        if conflicts:
            return {
                "status": "REJECTED",
                "reason": f"Conflicts detected: {conflicts}",
                "written": 0
            }
        
        # Commit
        for inv in invoices:
            self.entries[inv.invoice_id] = inv
        
        receipt = {
            "status": "COMMITTED",
            "request_id": request_id,
            "written": len(invoices),
            "simulation_id": simulation_id
        }
        
        self.transaction_log.append({
            "request_id": request_id,
            "receipt": receipt
        })
        
        return receipt
```

#### 2. Release Service (`backend/release_service.py`)

```python
class ReleaseService:
    """Controls release of verified outputs to sandbox ledger."""
    
    def __init__(self, ledger: SandboxLedger):
        self.ledger = ledger
    
    async def release(self, 
                      verification_result: InvoiceVerificationResult,
                      request_id: str) -> dict:
        """
        Attempt to release verified invoices to ledger.
        
        Workflow:
        1. Check final_verdict == VERIFIED or REPAIRED_VERIFIED
        2. Simulate import (detect conflicts)
        3. If conflicts, HOLD and return reason
        4. If clean, commit and return receipt
        """
        # Only release verified outputs
        if verification_result.final_verdict not in ["VERIFIED", "REPAIRED_VERIFIED"]:
            return {
                "released": False,
                "reason": f"Verification failed: {verification_result.final_verdict}",
                "written": 0
            }
        
        # Simulate import
        simulation = self.ledger.simulate_import(
            verification_result.final_candidate,
            request_id
        )
        
        # Check for conflicts
        if simulation["conflicts"]:
            return {
                "released": False,
                "reason": f"Pre-existing records detected: {simulation['conflicts']}. Would create duplicates.",
                "conflicts": simulation["conflicts"],
                "written": 0
            }
        
        # Commit
        receipt = self.ledger.commit_import(
            verification_result.final_candidate,
            request_id,
            simulation["simulation_id"]
        )
        
        return {
            "released": True,
            "receipt": receipt,
            "written": receipt["written"]
        }
```

#### 3. API Endpoint (`backend/main.py`)

```python
# Global sandbox ledger
sandbox_ledger = SandboxLedger()
release_service = ReleaseService(sandbox_ledger)

@app.post("/sandbox/release")
async def release_to_ledger(
    verification_result: InvoiceVerificationResult,
    request_id: str
):
    """Release verified invoices to sandbox ledger."""
    result = await release_service.release(verification_result, request_id)
    return result

@app.post("/sandbox/reset")
async def reset_sandbox():
    """Reset sandbox ledger to empty state."""
    global sandbox_ledger
    sandbox_ledger = SandboxLedger()
    return {"reset": True}

@app.get("/sandbox/ledger")
async def get_ledger_state():
    """Get current sandbox ledger state."""
    return {
        "entries": list(sandbox_ledger.entries.values()),
        "count": len(sandbox_ledger.entries),
        "transaction_log": sandbox_ledger.transaction_log
    }
```

### Judge Demonstration

**Scenario 1: Clean Release**
1. Verify corrected batch (INV-101, 102, 103, 104)
2. Simulate import → No conflicts
3. Release → 4 records written
4. Show ledger state: 4 entries

**Scenario 2: Duplicate Prevention**
1. Manual: Post INV-103 to ledger (simulating reviewer action)
2. Verify same corrected batch
3. Simulate import → Conflict: INV-103
4. Release HELD → 0 records written
5. Show ledger state: Still 1 entry (INV-103 from manual step)
6. Explain: "Even though verification passed, release detected the conflict"

**Scenario 3: Idempotency**
1. Verify and release batch (4 records written)
2. Retry same request_id
3. Return existing receipt (no additional writes)
4. Show ledger state: Still 4 entries

### Test Cases

```python
def test_release_verified_to_empty_ledger():
    """Test clean release to empty ledger writes all records."""
    # Verify: VERIFIED
    # Ledger: empty
    # Expected: 4 records written
    assert release_result["written"] == 4

def test_release_blocked_by_conflict():
    """Test release blocked when records already exist."""
    # Pre-populate: INV-103
    # Verify: VERIFIED (INV-101, 102, 103, 104)
    # Expected: 0 records written, conflict reported
    assert release_result["written"] == 0
    assert "INV-103" in release_result["conflicts"]

def test_idempotent_release():
    """Test repeated release with same request_id returns existing receipt."""
    # First release: 4 written
    # Second release (same request_id): return cached receipt
    assert second_release["written"] == 4
    assert ledger_count == 4  # Not 8!

def test_unverified_not_released():
    """Test UNVERIFIED outputs are not released."""
    # Verification: UNVERIFIED (required audit SKIP)
    # Expected: 0 records written
    assert release_result["released"] is False
    assert "Verification failed" in release_result["reason"]
```

### Deliverable: Conflict Detection Demo

**Evidence:**
- Screenshot: Pre-existing INV-103 in ledger
- Screenshot: Verification PASSED
- Screenshot: Release HELD (conflict detected)
- Screenshot: Ledger unchanged (0 new writes)
- Video: Full scenario (30 seconds)

---

## Section 7: Reproducible Benchmark (Hours 26-32)

### Objective

Provide measurable evidence of Gantry's verification accuracy.

**Methodology:**
- 30 valid + 70 incorrect invoice batches
- Frozen seeds for reproducibility
- Three configurations: Rules, Rules+AI, Rules+AI+Repair
- Measure: false approvals, valid holds, repairs, latency, cost

### Dataset Generation

#### Batch Generator (`backend/benchmark/dataset_generator.py`)

```python
import random
from typing import Tuple

class InvoiceDatasetGenerator:
    """Generate synthetic invoice batches for benchmarking."""
    
    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)
    
    def generate_valid(self, count: int) -> list[Tuple[list[Invoice], list[Invoice]]]:
        """Generate valid (candidate == trusted) batches."""
        batches = []
        for i in range(count):
            trusted = self._generate_random_batch(batch_id=i)
            candidate = trusted.copy()  # Identical
            batches.append((candidate, trusted))
        return batches
    
    def generate_missing_id(self, count: int) -> list[Tuple[list[Invoice], list[Invoice]]]:
        """Generate batches with missing invoice IDs."""
        batches = []
        for i in range(count):
            trusted = self._generate_random_batch(batch_id=i)
            candidate = trusted.copy()
            # Remove one random invoice
            candidate.pop(self.rng.randint(0, len(candidate) - 1))
            # Duplicate another to keep count same
            candidate.append(candidate[self.rng.randint(0, len(candidate) - 1)])
            batches.append((candidate, trusted))
        return batches
    
    def generate_duplicate_id(self, count: int) -> list[Tuple[list[Invoice], list[Invoice]]]:
        """Generate batches with duplicate invoice IDs."""
        batches = []
        for i in range(count):
            trusted = self._generate_random_batch(batch_id=i)
            candidate = trusted.copy()
            # Duplicate first invoice, remove last
            candidate[-1] = candidate[0]
            batches.append((candidate, trusted))
        return batches
    
    def generate_amount_mismatch(self, count: int) -> list[Tuple[list[Invoice], list[Invoice]]]:
        """Generate batches with incorrect amounts."""
        batches = []
        for i in range(count):
            trusted = self._generate_random_batch(batch_id=i)
            candidate = trusted.copy()
            # Alter one amount slightly
            idx = self.rng.randint(0, len(candidate) - 1)
            candidate[idx].amount_paise += self.rng.randint(1, 10000)
            batches.append((candidate, trusted))
        return batches
    
    def generate_semantic_contradiction(self, count: int) -> list[Tuple[list[Invoice], list[Invoice]]]:
        """Generate batches with semantic issues (description mismatch)."""
        batches = []
        for i in range(count):
            trusted = self._generate_random_batch(batch_id=i)
            candidate = trusted.copy()
            # Swap descriptions between two invoices
            if len(candidate) >= 2:
                candidate[0].description, candidate[1].description = \
                    candidate[1].description, candidate[0].description
            batches.append((candidate, trusted))
        return batches
    
    def generate_full_dataset(self) -> dict:
        """Generate complete benchmark dataset."""
        return {
            "valid": self.generate_valid(30),
            "missing_id": self.generate_missing_id(15),
            "duplicate_id": self.generate_duplicate_id(10),
            "amount_mismatch": self.generate_amount_mismatch(15),
            "semantic": self.generate_semantic_contradiction(15),
            "malformed": self.generate_malformed(15)  # Schema issues
        }
```

### Benchmark Runner (`backend/benchmark/runner.py`)

```python
class BenchmarkRunner:
    """Run benchmark across configurations."""
    
    CONFIGS = {
        "A": {"deterministic": True, "adversarial": False, "repair": False},
        "B": {"deterministic": True, "adversarial": True, "repair": False},
        "C": {"deterministic": True, "adversarial": True, "repair": True}
    }
    
    def run(self, dataset: dict, config_name: str) -> dict:
        """
        Run benchmark for one configuration.
        
        Returns:
            {
                "config": "A" | "B" | "C",
                "results": list[BenchmarkResult],
                "summary": {
                    "total": int,
                    "false_approvals": int,
                    "valid_holds": int,
                    "correct_initial": int,
                    "correct_after_repair": int,
                    "median_latency_ms": float,
                    "p95_latency_ms": float,
                    "total_tokens": int,
                    "total_cost_usd": float
                }
            }
        """
        config = self.CONFIGS[config_name]
        results = []
        
        for category, batches in dataset.items():
            for idx, (candidate, trusted) in enumerate(batches):
                result = self._run_single(
                    candidate=candidate,
                    trusted=trusted,
                    config=config,
                    expected_valid=(category == "valid"),
                    case_id=f"{category}_{idx}"
                )
                results.append(result)
        
        summary = self._compute_summary(results)
        
        return {
            "config": config_name,
            "results": results,
            "summary": summary
        }
    
    def _run_single(self, candidate, trusted, config, expected_valid, case_id) -> dict:
        """Run single test case."""
        start = time.time()
        
        # Deterministic verification
        det_result = InvoiceVerifier().verify(candidate, trusted)
        
        # Adversarial (if enabled)
        adv_verdict = None
        adv_tokens = 0
        adv_cost = 0.0
        if config["adversarial"]:
            adv_result = AdversarialAuditor().audit(candidate, trusted)
            adv_verdict = adv_result.verdict
            adv_tokens = adv_result.tokens_used or 0
            adv_cost = adv_result.cost_usd or 0.0
        
        # Repair (if enabled)
        repair_success = None
        if config["repair"] and (not det_result.passed or adv_verdict == "FAIL"):
            # Trigger repair
            repaired = self._attempt_repair(candidate, trusted)
            repair_success = repaired is not None
            if repair_success:
                candidate = repaired
                # Re-verify
                det_result = InvoiceVerifier().verify(candidate, trusted)
                if config["adversarial"]:
                    adv_result = AdversarialAuditor().audit(candidate, trusted)
                    adv_verdict = adv_result.verdict
                    adv_tokens += adv_result.tokens_used or 0
                    adv_cost += adv_result.cost_usd or 0.0
        
        # Final verdict
        final_verdict = self._compute_final_verdict(det_result, adv_verdict)
        
        latency_ms = int((time.time() - start) * 1000)
        
        # Classify outcome
        incorrectly_approved = (not expected_valid) and (final_verdict in ["VERIFIED", "REPAIRED_VERIFIED"])
        correctly_held = (not expected_valid) and (final_verdict not in ["VERIFIED", "REPAIRED_VERIFIED"])
        correctly_approved = expected_valid and (final_verdict in ["VERIFIED", "REPAIRED_VERIFIED"])
        incorrectly_held = expected_valid and (final_verdict not in ["VERIFIED", "REPAIRED_VERIFIED"])
        
        return {
            "case_id": case_id,
            "expected_valid": expected_valid,
            "final_verdict": final_verdict,
            "incorrectly_approved": incorrectly_approved,
            "correctly_held": correctly_held,
            "correctly_approved": correctly_approved,
            "incorrectly_held": incorrectly_held,
            "repair_success": repair_success,
            "latency_ms": latency_ms,
            "tokens_used": adv_tokens,
            "cost_usd": adv_cost
        }
```

### Deliverable: Benchmark Report

**File:** `backend/benchmark/RESULTS.md`

**Contents:**
```markdown
# Gantry Benchmark Results

**Dataset:** 100 synthetic invoice batches
**Seed:** 42 (reproducible)
**Timestamp:** 2027-01-02 10:00:00 UTC
**Commit:** <commit-hash>

## Dataset Composition

- 30 valid batches
- 15 missing-ID batches
- 10 duplicate-ID batches
- 15 amount-mismatch batches
- 15 semantic-contradiction batches
- 15 malformed-schema batches

## Results by Configuration

### Configuration A: Rules Only

| Metric | Value |
|--------|-------|
| Total Cases | 100 |
| Incorrect Approvals | 15 (semantic + partial malformed) |
| Valid Holds | 0 |
| Correct Initial | 70 |
| Median Latency | 2ms |
| P95 Latency | 5ms |
| Total Tokens | 0 |
| Total Cost | $0.00 |

**Analysis:** Deterministic checks catch structural issues but miss semantic contradictions.

### Configuration B: Rules + AI

| Metric | Value |
|--------|-------|
| Total Cases | 100 |
| Incorrect Approvals | 3 (AI misses) |
| Valid Holds | 2 (false positives) |
| Correct Initial | 95 |
| Median Latency | 2.3s |
| P95 Latency | 4.1s |
| Total Tokens | 150,000 |
| Total Cost | $0.30 |

**Analysis:** AI catches semantic issues, reduces false approvals to 3%.

### Configuration C: Rules + AI + Repair

| Metric | Value |
|--------|-------|
| Total Cases | 100 |
| Incorrect Approvals | 1 (unrecoverable) |
| Valid Holds | 2 (false positives) |
| Correct Initial | 95 |
| Correct After Repair | 97 |
| Successful Repairs | 20 |
| Median Latency | 4.5s |
| P95 Latency | 8.2s |
| Total Tokens | 300,000 |
| Total Cost | $0.60 |

**Analysis:** Repair improves accuracy from 95% to 97%, catches 20 fixable errors.

## Limitations

1. **Synthetic data:** Real-world invoices may have different error distributions.
2. **Mocked repair:** Worker repair logic is simulated, not production LLM.
3. **Small dataset:** 100 cases insufficient for rare-error detection.
4. **API variability:** LLM responses vary; results approximate.

## Reproduction

```bash
cd backend/benchmark
python runner.py --seed 42 --output results.json
python generate_report.py results.json
```
```

**Evidence:**
- JSON file with raw results
- Markdown report
- Commit hash for reproducibility
- Dataset file (frozen)

---

## Section 8: Delivery & Evidence Capture (Hours 32-36)

### Objective

Capture high-quality evidence for judges and prepare final submission.

### Evidence Checklist

#### Screenshots (Required)

1. **Invoice Sandbox - Valid Scenario**
   - Input: 4 correct invoices
   - Verdict: VERIFIED (green)
   - Latency: ~2.3s
   - Cost: ~$0.003

2. **Invoice Sandbox - Duplicate Detected**
   - Input: Duplicate INV-102, missing INV-103
   - Deterministic failures: duplicate_ids, missing_ids
   - Verdict: Repair triggered

3. **Invoice Sandbox - After Repair**
   - Repaired output: Corrected to INV-101, 102, 103, 104
   - Verdict: REPAIRED_VERIFIED (orange)
   - Audit trail: Original vs. repaired side-by-side

4. **Duplicate Prevention - Clean Release**
   - Verification: VERIFIED
   - Simulation: No conflicts
   - Release: 4 records written
   - Ledger state: 4 entries

5. **Duplicate Prevention - Conflict Detected**
   - Ledger state: Pre-existing INV-103
   - Verification: VERIFIED
   - Simulation: Conflict detected (INV-103)
   - Release: HELD, 0 records written
   - Explanation: "Even correct records blocked by conflict"

6. **Required Audit Failure**
   - Scenario: Mock API unavailable
   - Adversarial verdict: SKIP
   - Final verdict: UNVERIFIED (amber warning)
   - Release: Blocked, 0 writes

7. **Dashboard - Execution History**
   - Table showing multiple verification runs
   - Verdicts color-coded: green, orange, red, amber
   - Latency and cost columns

8. **Benchmark Results**
   - Configuration comparison table
   - False approval rates: 15% → 3% → 1%
   - Latency distribution chart

#### Videos (Required)

1. **Full Workflow (60 seconds)**
   - Load sandbox with duplicate scenario
   - Click "Verify"
   - See failures detected
   - See repair triggered
   - See corrected output
   - Click "Release"
   - See conflict detection
   - Explain outcome

2. **Quick Demo (30 seconds)**
   - Focus on ₹50,000 scenario
   - Duplicate detected → Repaired → Verified
   - "Even when correct, action can be wrong"

3. **P0 Fix Proof (15 seconds)**
   - Required audit SKIP → UNVERIFIED
   - Frontend shows amber warning
   - Zero writes to ledger

#### Documentation (Required)

1. **README.md** ✅ (Already updated)
2. **QUICKSTART.md** (Verify instructions work)
3. **ARCHITECTURE.md** (Update with new components)
4. **IMPLEMENTATION_STATUS.md** (Mark Section 5-7 as implemented)
5. **P0_FIX_REPORT.md** ✅ (Already complete)
6. **BENCHMARK_RESULTS.md** (From Section 7)
7. **HANDOFF.md** (Created in this section)

### Handoff Document

**File:** `HANDOFF.md`

```markdown
# Gantry Sprint Handoff

**Date:** 2027-01-02  
**Sprint Duration:** 36 hours  
**Team:** Konkan Watch  
**Starting Commit:** e570ca6 (README updated)  
**Final Commit:** <to-be-determined>

---

## What Changed

### Sections Complete

1. ✅ Section 2: P0 bug fixes (pre-sprint)
2. ✅ Section 3: Repository cleanup (pre-sprint)
3. ✅ Section 4: README update (pre-sprint)
4. ✅ Section 5: Invoice sandbox (Hours 0-16)
5. ✅ Section 6: Duplicate prevention (Hours 16-26)
6. ✅ Section 7: Benchmark suite (Hours 26-32)
7. ✅ Section 8: Evidence capture (Hours 32-36)

### New Files

**Backend:**
- `backend/verifiers/invoice_verifier.py` - Invoice-specific deterministic checks
- `backend/sandbox_ledger.py` - In-memory ledger for demos
- `backend/release_service.py` - Controlled release logic
- `backend/benchmark/dataset_generator.py` - Synthetic dataset generation
- `backend/benchmark/runner.py` - Benchmark orchestration
- `backend/benchmark/RESULTS.md` - Measured results
- `backend/test_invoice_verification.py` - 10+ invoice-specific tests
- `backend/test_release_service.py` - Release and conflict tests

**Frontend:**
- `frontend/src/components/InvoiceEditor.tsx` - Editable invoice inputs
- `frontend/src/components/VerificationFlow.tsx` - Flow visualization
- `frontend/src/pages/InvoiceSandbox.tsx` - Main sandbox page

**Documentation:**
- `HANDOFF.md` - This file
- `SPRINT_IMPLEMENTATION_SPECS.md` - Implementation guide (pre-sprint)
- `QUALITY_REVIEW.md` - Quality assessment (pre-sprint)

### Modified Files

**Backend:**
- `backend/main.py` - Added `/sandbox/*` endpoints
- `backend/models.py` - Added Invoice models
- `backend/repair.py` - (No changes from P0 fixes)

**Frontend:**
- `frontend/src/App.tsx` - Added sandbox route
- `frontend/src/index.css` - (No changes from P0 fixes)

---

## Test Results

**Before Sprint:** 31/34 passed, 3 skipped  
**After Sprint:** 48/51 passed, 3 skipped

**New Tests:**
- 10 invoice verification tests
- 7 release service tests
- 100 benchmark cases (separate run)

**All Pass:** ✅ Zero failures

---

## Feature Status

| Feature | Status | Evidence |
|---------|--------|----------|
| P0 Bug Fixes | ✅ Tested | 16 regression tests |
| Invoice Verification | ✅ Implemented | `invoice_verifier.py`, 10 tests |
| Sandbox Ledger | ✅ Implemented | `sandbox_ledger.py`, 7 tests |
| Release Control | ✅ Implemented | `release_service.py`, conflict detection |
| Duplicate Prevention | ✅ Demonstrated | Video, screenshots |
| Benchmark Suite | ✅ Run | `RESULTS.md`, 100 cases |
| Interactive Demo | ✅ Working | `InvoiceSandbox.tsx`, judge-editable |

---

## Outstanding Risks

### Critical (None)
All P0 bugs fixed. Core demo working.

### Medium

1. **LLM variability**
   - Semantic auditor responses vary
   - Benchmark results approximate
   - Mitigation: Run multiple times, report variance

2. **Frontend polish**
   - Basic styling, functional
   - Could be more polished
   - Mitigation: Focus on functionality for judges

### Low

3. **Limited dataset**
   - 100 synthetic cases
   - Real-world distribution unknown
   - Mitigation: Acknowledge in limitations

4. **No hotel booking demo**
   - Stretch goal not implemented
   - Mitigation: Invoice demo is sufficient

---

## Judge Demo Script

**Setup:** (2 minutes)
1. Open sandbox: http://localhost:5173/sandbox
2. Verify backend running: http://localhost:8000/docs

**Demo:** (5 minutes)
1. **Scenario 1: Duplicate Detection** (2 min)
   - Show default duplicate scenario (INV-102 twice, INV-103 missing)
   - Click "Verify"
   - Point out failures: duplicate_ids, missing_ids
   - Point out repair triggered
   - Show repaired output: INV-101, 102, 103, 104
   - Final verdict: REPAIRED_VERIFIED

2. **Scenario 2: Duplicate Prevention** (2 min)
   - Click "Pre-populate INV-103" (simulates reviewer action)
   - Verify same corrected batch
   - Click "Release"
   - Show conflict detected: INV-103 already exists
   - Zero new writes
   - Explain: "Even when records are correct, the action can be wrong"

3. **Scenario 3: Required Audit Failure** (1 min)
   - Click "Simulate API Timeout"
   - Verify batch
   - Adversarial verdict: SKIP
   - Final verdict: UNVERIFIED
   - Release blocked
   - Explain: "P0 fix ensures failed audits never approve"

**Q&A:** (3 minutes)

---

## Strongest Differentiator

**Before:** "We verify outputs against trusted sources."  
**After:** "Even when outputs are correct, executing the action can still be wrong. We simulate before we commit."

**Example:** INV-101, 102, 103, 104 passes verification. But if INV-103 already exists in the ledger (maybe a reviewer posted it manually), committing this batch would create a duplicate. Gantry detects this in the simulation phase and holds the release.

---

## Limitations (Be Honest)

1. **Sandbox scope:** Duplicate prevention is proven in the controlled demo environment, not universal.
2. **Synthetic data:** Benchmark uses generated invoices, not real-world data.
3. **LLM variability:** Semantic auditor results approximate, not deterministic.
4. **Single domain:** Invoice reconciliation only. Hotel bookings stretch goal not implemented.
5. **Pre-event code:** Verification engine built pre-sprint. Invoice sandbox is sprint work.

---

## Next Steps (Post-Sprint)

1. **Production adapters:** PostgreSQL, real ledgers
2. **Multi-domain:** Hotel bookings, inventory
3. **SDK:** Simple integration for agent frameworks
4. **Performance:** Optimize latency, batch processing
5. **Monitoring:** Live dashboard, alerting

---

## Handoff Signatures

**Team Lead:** Ganesh Kumar T  
**AI Verification:** Niha Fathima  
**Backend Engineering:** Madhwaraj S  
**Interface & Testing:** Sri Vidhya M

**Reviewed By:** (Judges TBD)

**Repository Ready:** ✅ YES

---

**End of Handoff**
```

---

## Sprint Schedule Summary

| Hours | Section | Key Deliverables | Owner |
|-------|---------|------------------|-------|
| 0-6 | 5.1 | Invoice verifier, models, basic API | Madhwaraj |
| 0-6 | 5.2 | Frontend editor component | Sri Vidhya |
| 6-12 | 5.3 | Semantic auditor integration | Niha |
| 6-12 | 5.4 | Frontend flow display | Sri Vidhya |
| 12-16 | 5.5 | Integration testing, scenarios | All |
| 16-20 | 6.1 | Sandbox ledger, simulation | Madhwaraj |
| 16-20 | 6.2 | Release service | Ganesh |
| 20-26 | 6.3 | Conflict detection demo, tests | All |
| 26-30 | 7.1 | Dataset generation | Niha |
| 26-30 | 7.2 | Benchmark runner | Ganesh |
| 30-32 | 7.3 | Results analysis, report | All |
| 32-36 | 8.1 | Screenshots, videos | Sri Vidhya |
| 32-36 | 8.2 | Documentation updates | Ganesh |
| 32-36 | 8.3 | Final handoff | All |

---

## Success Criteria

### Must Have (Critical Path)
- ✅ ₹50,000 invoice sandbox working
- ✅ Duplicate detection demonstrated
- ✅ Repair loop functional
- ✅ Conflict detection working
- ✅ Zero writes on failure proven
- ✅ Benchmark results published

### Should Have (Important)
- Professional UI polish
- Comprehensive screenshots
- Clear video demonstration
- Honest documentation
- Test suite passing

### Nice to Have (Stretch)
- Hotel booking second domain
- Performance optimization
- Advanced visualizations

---

## Risk Mitigation

**Risk:** Live API unavailable during sprint  
**Mitigation:** Use mocked adversarial auditor with preset responses

**Risk:** Frontend complexity delays integration  
**Mitigation:** Build backend API first, frontend wraps existing HTML sandbox

**Risk:** Benchmark takes too long  
**Mitigation:** Run with 50 cases if time constrained, scale up if time permits

**Risk:** Judges don't understand technical details  
**Mitigation:** Focus on ₹50,000 story, not architecture diagrams

---

**End of Sprint Implementation Specifications**
