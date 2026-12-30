# Gantry | Implementation brief for the coding agent

**Goa Buildathon 2027 · Round 1 proposal and 36-hour build plan**  
**Tagline** — Stop trusting AI agents. Verify them.

## 1. What to deliver

Build a working Python middleware component that checks a proposed agent output against independent evidence before a downstream system accepts it. Demonstrate it with synthetic invoice reconciliation. Keep email extraction as a second contract and regression test if the existing code supports it.

**Start with this test.** Make the auditor return `SKIP` after every other check passes. Assert that the downstream writer receives zero calls. Repeat after a repair. Fix the release decision before working on the dashboard.

The most convincing demo shows an agent giving the right total and the right number of invoices while including the wrong records. Show the exact discrepancy, correct it once, recheck everything, then prove which records reached a sandbox ledger. Repeat with an unavailable auditor and show that nothing ships.

### Instructions for the implementing agent

1. Read repository instructions and inspect the actual files, tests, dependency pins and Git status. Preserve unrelated changes and existing data. Follow the repository’s conventions where they differ from the suggested paths below.
2. Reproduce reported defects. Mark each as confirmed, fixed already, unable to reproduce or untested. Record the relevant file, function and test. The source for this plan is the team’s 30 December 2026 audit brief. It is not an independent code review.
3. Implement in small, testable increments. Run tests after each stage. Continue offline work if credentials are missing. Label live checks as untested until they run.
4. Keep any pre-event prototype history intact. Check organizer rules before reusing prior work in the judged sprint. Separate existing experiments from work built during the event.
5. Deliver working code, fixtures, tests, a runnable demo, a short README, measured results and the independent critique requested in the final section. Do not stop after writing another plan when repository access is available.

## 2. Problem and proposed solution

**Who cares?** Developers integrating document-processing agents with accounting software. A reviewer needs to know which record failed, which source supports the decision and whether anything was written.

**Problem.** A worker can omit a record, duplicate another and still report success. Comparing the worker’s declared count with its own list only checks internal consistency. A second model looking at that same list cannot reliably identify material it never received. Logging the issue after a write may come too late.

**Solution.** The host application supplies the task, approved source references and a versioned definition of success. Gantry checks structure, reconciles records against those sources, and asks a separate auditor about meaning when the contract requires it. Gantry may request one correction. It releases only the exact candidate that passed every required check and has a saved decision.

**What verification means.** A pass applies to a specific input, source snapshot, contract version and set of checks. It does not establish that the original invoice is genuine, that upstream systems supplied every document, or that all model judgments are correct. A worker that writes directly to production bypasses Gantry. Keep the worker limited to proposing output.

## 3. Prioritized problem and solution map

Paths reflect the supplied brief. Confirm them before editing. P0 protects correctness, P1 proves usefulness, P2 can wait.

| Priority and location | Reported problem | Change and proof |
| --- | --- | --- |
| P0 · backend/repair.py | A skipped audit can produce VERIFIED | Centralize the release rule for both attempts. Test exceptions, SKIP and malformed replies with a spy writer. |
| P0 · backend/verifiers/adversarial.py | Auditor sees only the worker’s story and invented HTTP checks | Supply source excerpts with stable IDs and actual rule outcomes. Remove invented context. Reject unknown evidence references. |
| P0 · backend/worker.py | Rerunning the same regex ignores missing records and semantic feedback | Accept structured discrepancies. Verify that the affected fields change or the run stops without release. |
| P0 · backend/models.py, database.py | Retry overwrites evidence and loses time or cost | Store each attempt separately. Reload both after restart and reconcile usage totals. |
| P0 · backend/main.py | Client supplies a local server path | Start with approved fixture IDs. Reject arbitrary paths. Limit optional uploads by type, size and page count. |
| P0 · frontend/src/components/ExecutionList.tsx | Backend failure silently displays fabricated successes | Show an unavailable state. Keep explicitly labelled fixtures separate from real runs. |
| P1 · backend/verifiers/deterministic.py | Validation assumes email fields | Move task rules into versioned contracts. Run invoice and email tests through the same decision function. |
| P1 · backend/requirements.txt | Live provider compatibility is unproven | Check installed SDK, supported model and response schema. Pin a tested combination. Run one known pass and one known fail with synthetic inputs. |
| P1 · backend/database.py | Concurrent requests share mutable connection state | Use isolated connections per unit of work and short transactions. Test concurrent run IDs and duplicate requests. |
| P1 · App.tsx, ExecutionGraph.tsx, api.ts | Hardcoded selection, static graph and echo socket | Bind selection to persisted runs. Start with HTTP polling. Draw the retry path only when it occurred. |
| P1 · README and pitch | Old branding and unverified stack, scale and adoption claims | Reconcile docs with observed behavior. Retain migration compatibility for existing database names. |
| P2 · platform | Broad integrations compete with the core demo | Defer framework adapters, advanced risk policies, streaming, hosted storage and container packaging until the core passes. |

The brief reports 16 passing backend tests, three skipped live tests and a successful frontend build. Re-run the baseline. Those historical results say nothing about the new invoice workflow or an actual release.

## 4. Build the smallest convincing demonstration

### Synthetic fixture A — the total matches but the identities do not

Use one currency, INR. Store amounts as integer paise. The following table displays rupees for readability. The source is an independently supplied purchase register. The candidate is the agent’s proposed import.

| Source record | Source amount | Candidate occurrences | Candidate amount across occurrences |
| --- | ---: | ---: | ---: |
| INV-101 | ₹10,000 | 1 | ₹10,000 |
| INV-102 | ₹15,200 | 2 | ₹30,400 |
| INV-103 | ₹15,200 | 0 | ₹0 |
| INV-104 | ₹9,600 | 1 | ₹9,600 |
| **Total** | **₹50,000** | **4** | **₹50,000** |

The worker claims four invoices totalling ₹50,000. Both claims match its list. A set of required fields, count check and sum check all pass. Gantry must report two findings, a duplicate INV-102 and a missing INV-103. Compare multiplicities by stable ID before collapsing rows into a dictionary. Never match records by amount alone.

**Expected repair.** Remove the redundant occurrence and recover INV-103 from its own source record. Preserve the other rows. Repeat all required checks on the whole batch. The sandbox ledger should receive four distinct invoice IDs exactly once. If the duplicate rows conflict or the source is ambiguous, hold for review.

### Synthetic fixture B — the auditor must earn its place

Use a document with the note “Installation is optional and excluded from this invoice.” Have the worker claim installation is included while IDs and totals remain correct. Ask the auditor to cite the relevant page and excerpt. Test the opposite wording as a valid control. Include an ambiguous note where the only acceptable result is uncertainty.

Use structured reconciliation for facts that code can check exactly. Reserve semantic assessment for language that genuinely needs interpretation. Report whether it improves results on these cases. If it does not, simplify the demo and explain why.

### Keep the evaluation honest

- Keep test labels outside runtime inputs. A verifier may inspect the real source register, never a hidden answer file.
- Use synthetic documents with stable page and row references. Supply them independently of worker output. A second pass over the same incomplete extraction can repeat the same omission.
- If the reference covers only part of a document, mark coverage explicitly. Missing pages, unreadable text and conflicting references cannot establish completeness.
- Label injected errors as controlled tests. Run a real worker separately. Do not describe a deliberately corrupted candidate as an observed model failure.

## 5. Define the interfaces before integration

Keep the existing Python, FastAPI, SQLite and React stack if confirmed. A small callable interface is enough. Avoid a new orchestration framework unless it solves a demonstrated blocker.

### Proposed contract

```json
{
  "id": "invoice_batch",
  "version": 1,
  "currency": "INR",
  "required_fields": ["invoice_id", "amount_paise", "description"],
  "identity": ["invoice_id"],
  "required_checks": ["schema", "count", "sum", "uniqueness", "source_coverage", "amount_match", "semantic_audit"],
  "max_repairs": 1,
  "on_uncertainty": "hold"
}
```

The host chooses a registered contract. Reject unknown check names, missing required configuration and unsupported versions before running the worker. A worker, document or model must never weaken policy. For this fixture IDs are unique across the batch. Use supplier plus invoice ID if multiple suppliers can reuse numbers.

### Proposed Python usage

```python
from gantry import Gantry

gate = Gantry(contract="invoice_batch@1", auditor=auditor, store=store)
decision = await gate.verify(
    worker=invoice_agent,
    task="Prepare the invoice import",
    source=approved_batch,
    request_id="demo-001",
)
if decision.release_allowed:
    await gate.release(decision.execution_id, destination=sandbox_ledger)
```

This is a target interface. Implement and integration-test it before showing it as working code. The release method must independently reload the persisted decision and exact approved payload. Never accept a client-provided release flag or replacement payload.

| Interface | Responsibility |
| --- | --- |
| Worker.propose(task, source) | Return claims and a candidate with no downstream side effects. |
| Contract.check(candidate, source) | Return typed findings for structure, coverage, business rules and exact matches. |
| Auditor.review(task, candidate, evidence, rule_results) | Return a typed assessment of required semantic claims with evidence IDs. |
| Worker.repair(original, findings, source) | Produce one corrected candidate or decline when evidence is insufficient. |
| Store.append_attempt(run_id, attempt) | Persist the original and revised results separately. |
| Gate.release(run_id, destination) | Enforce the persisted decision, allowed destination and duplicate-write guard. |

### Example finding sent to the worker

```json
{
  "code": "MISSING_RECORD",
  "record_id": "INV-103",
  "field": "invoice_id",
  "observed_count": 0,
  "expected_count": 1,
  "evidence": [{"source_id": "register-A", "row": 3}],
  "repairable": true,
  "action": "recover_record_from_source"
}
```

Return both missing and duplicate findings for fixture A. Use stable record IDs and occurrence references for corrections. Do not use free-form model text as an executable instruction.

## 6. Implement the decision and repair loop

1. Resolve the trusted source snapshot and contract. Persist an execution ID and request ID. Reject a reused request ID carrying different input.
2. Call the worker once. Validate types before indexing, iterating or applying regex. Distinguish a legitimate empty batch from a missing or unreadable source.
3. Run cheap checks first. Check counts, sum, duplicates, source coverage, unsupported IDs and per-record values. Aggregate actionable discrepancies where safe. Skip expensive checks on a known failure and record why.
4. If the contract requires semantic review, send only the relevant source excerpts, task, candidate and actual results. Treat document text as data. Give the auditor no tools or write access. Require a bounded response with verdict, findings and referenced evidence for each required claim.
5. Validate the auditor response. Check that referenced excerpts exist and match the source, every required claim was assessed, and no unresolved finding contradicts a pass. A real quote may still be misinterpreted. Hold ambiguous or conflicting evidence. Never promote an auditor’s self-reported confidence into proof.
6. Persist the attempt before requesting a correction. Repair only a confirmed and repairable discrepancy. Do not spend the single repair on an outage. Reject unexplained edits to previously correct fields. Recompute dependent totals and rerun every required check.
7. Persist the final decision before release. On persistence failure, withhold output and surface an operational error. Keep verification and downstream delivery status separate.

| Condition | Decision | May release? |
| --- | --- | --- |
| Every required check passes on the first attempt | VERIFIED | Yes |
| Every required check passes after one repair | REPAIRED_VERIFIED | Yes |
| Confirmed failure cannot be repaired or repeats | BLOCKED | No |
| Required evidence missing, ambiguous or auditor unavailable | UNVERIFIED | No |
| Worker failed, malformed response, unknown state or internal error | ERROR | No |
| Awaiting checks, repair or human review | PENDING | No |

Only an explicit PASS for every required check can authorize release. An optional check excluded by a versioned policy is different from a required check that did not run. Preserve the difference in the receipt. Never let a semantic pass override a deterministic failure.

For the sandbox, use a transaction and a unique destination/request key. Simulate a repeated click and restart. Confirm one accepted batch. A real external destination needs its own idempotency and reconciliation strategy before making delivery guarantees.

## 7. Make the evidence visible

### Execution receipt and storage

Keep the existing database readable. Use an additive migration and test against a disposable copy. Never erase prior traces to fix a schema mismatch.

- **Execution** holds request ID, execution ID, task, contract version, source snapshot reference, provider/model, live or simulated mode, timestamps, final verdict and delivery state.
- **Attempt** holds attempt number, worker claims, candidate snapshot, per-check status, evidence references, findings, correction request, field differences, token usage, cost and latency. Enforce unique execution ID plus attempt number. Keep attempts 0 and 1 separate.
- **Delivery** holds destination, idempotency key, approved attempt, write outcome and downstream receipt. Show a failed delivery separately from a successful verification.
- **Accounting** sums usage across all calls and attempts, including failures where available. Distinguish zero calls from unknown charges. Record price assumptions and model version. Measure elapsed time end to end separately from individual step durations.
- **Data handling** uses synthetic data for the public demo. Redact private fields from logs and UI. Keep secrets out of traces and source control. Limit raw snapshots to authorized storage with a retention policy. Keep the demo local unless appropriate access controls are in place.

### API and dashboard

Start with one working flow. Preserve compatible routes where practical.

| Endpoint | Expected behavior |
| --- | --- |
| POST /execute | Accept contract ID, approved source ID and request ID. Return execution ID and state. Reject local file paths. |
| GET /executions | Return real runs, newest first, with mode and verdict. |
| GET /executions/{id} | Return both attempts, evidence, discrepancies, usage and delivery state. |
| GET /executions/{id}/receipt | Optional export of the redacted decision and evidence references. |

Add a **Run example** control, source selector, selectable history and a before/after comparison. Show source evidence beside each failed field. Show the sandbox ledger count on the same screen. Poll active runs with a time limit and stop at terminal states. If the backend goes offline, mark stale results and disable release. Remove the unused echo socket or label it as unfinished.

Use the approved Gantry identity. Gold indicates pending checks, emerald indicates a pass and coral indicates a failure. Pair every color with text. Keep the coastal artwork in the deck where it does not compete with evidence.

## 8. Acceptance tests

Write deterministic tests with a fake auditor and a recording destination. Keep live-provider integration tests separate. A skipped live test is a gap, never a pass.

| Test | Expected observable result |
| --- | --- |
| Valid complete batch | VERIFIED, one approved delivery, no repair |
| Duplicate and omission with equal totals | Both IDs identified before any LLM call. One correct repair can release the complete batch. |
| Wrong amount with compensating error elsewhere | Both field mismatches found even when the sum agrees |
| Valid format but invented ID | Unsupported ID identified against the source |
| Wrong semantic claim with valid numbers | Source excerpt cited. Corrected claim must pass fresh review. |
| Ambiguous or unreadable required evidence | UNVERIFIED, no write |
| Missing key, SKIP, timeout, rate limit or unavailable service | UNVERIFIED on either attempt, no write, no repair for an outage |
| Invalid JSON, missing assessments, invented source ID or contradictory pass | ERROR or UNVERIFIED, no write |
| Worker crashes or returns invalid types | Controlled failure, no accidental pass or partial delivery |
| Retry repeats error, edits an unrelated field or introduces a new defect | BLOCKED, at most two worker attempts, no write |
| Instruction-like text embedded in the source | Cannot change policy or authorize delivery. Hold if assessment is uncertain. |
| Persisting a receipt fails | No release. Visible error. |
| Duplicate requests and simultaneous executions | No duplicate batch, mixed traces or cross-run evidence |
| Restart after repair | Original failure, correction, new verdict and costs still visible |
| API down | Explicit offline state, zero invented rows |
| Second contract | Same engine verifies email fixtures without invoice-specific branches in orchestration |

**Baseline commands** from the repository root, subject to its actual layout and lockfiles:

```bash
(cd backend && python -m pytest -q -rs)
(cd frontend && npm ci && npm run build)
```

Use the project’s package manager if no npm lockfile exists. Add a documented command for offline tests, opt-in live checks, benchmark generation and starting the local demo. Record exact commands, outputs and skip reasons. Use approved credentials and a bounded spend for live calls. Do not install a new platform simply to run this experiment.

## 9. Measure impact without inventing results

Start with 10 hand-reviewed cases that cover the release paths. Expand to the following **proposed 100-case benchmark** after the workflow works. Freeze labels before comparing systems. Keep tuning data separate.

| Primary label | Cases |
| --- | ---: |
| Valid output | 30 |
| Schema or format error | 15 |
| Missing record | 15 |
| Unsupported or invented value | 15 |
| Logical or semantic inconsistency | 15 |
| Duplicate record | 10 |
| **Total** | **100** |

Assign each case one primary label and optional secondary tags. Keep outages and malformed provider replies in a separate resilience suite. Run the same original candidates and sources through four configurations in a sandbox.

1. **No gate** accepts the candidate as submitted.
2. **Rules plus source reconciliation** checks all machine-verifiable facts.
3. **LLM only** receives the same relevant evidence.
4. **Gantry** combines the checks and permits one targeted repair.

Compare first-pass decisions with repairs disabled first. Then report the repair experiment separately. Label final outputs independently against the source. A corrected release is a success even when the original was wrong. An incorrect repair must count against the system.

| Metric | Calculation |
| --- | --- |
| First-pass false approval | Invalid original candidates approved immediately / all invalid original candidates |
| Final unsafe release | Runs that delivered an incorrect final output / all runs |
| False hold | Valid original candidates withheld on first pass / all valid original candidates |
| Detection | Invalid originals with a correctly identified discrepancy / all invalid originals |
| Repair success | Independently correct, released repairs / all attempted repairs |
| Uncertainty | UNVERIFIED runs / all runs. Report ERROR separately. |
| Cost and latency | Total known API cost per run, missing usage count, median and p95 elapsed time, number of calls |

Show numerators, denominators, mode, model, dataset version and sample size. Use N/A for a zero denominator. A gate that blocks everything will have few unsafe releases and an unacceptable false-hold rate. Show both. Treat any known erroneous release as a defect to investigate. Zero observed errors on a small set is not a universal guarantee.

**Decision rule for the pitch.** If the combined system offers no measurable advantage over source reconciliation alone on semantic cases, say so. Keep the LLM optional for contracts where deterministic checks suffice. Do not claim cost savings without a measured baseline.

## 10. Four-person plan for a 36-hour sprint

This is a proposed allocation. Adjust to the confirmed event clock. Agree on one shared fixture, response shape and verdict vocabulary in the first hour.

| Hours | Member 1 · Gate | Member 2 · Evidence | Member 3 · Interface | Member 4 · Tests and demo |
| --- | --- | --- | --- | --- |
| 0–6 | Contract, release rule and writer spy | Source loader and invoice comparison | API and run selection | Label fixtures, build sandbox ledger |
| 6–14 | Worker adapter and one repair | Auditor adapter and evidence checks | Receipt and attempt views | Outage tests and baseline comparison |
| 14–22 | Persist decisions and prevent duplicate writes | Live audit and semantic controls | Connect run, compare and ledger views | Run end-to-end tests and capture defects |
| 22–28 | Fix integration failures together | Check ambiguous sources | Handle offline and loading states | Run benchmark and verify labels |
| 28–32 | Freeze core behavior | Review evidence quality | Polish readability | Capture reproducible examples |
| 32–36 | Clean-start rehearsal, submission checks and contingency time across the team | | | |

**If behind**, cut animation, WebSockets, additional industries, deployment polish and the full benchmark first. Retain one verified release, one corrected release and one withheld release. If live auditing is unavailable, demonstrate actual deterministic checks and the outage hold. Clearly label any simulated auditor.

**Later improvements** can include developer-configured risk policies, human review for sensitive actions, additional framework adapters and downloadable receipts. Decide risk level before execution. Never reduce required checks because a provider went offline.

## 11. Round 1 story and live demonstration

**Opening line** — “Four invoices. ₹50,000. Everything adds up. So why is one supplier’s invoice missing?” If using a single-supplier dataset, say “Why is INV-103 missing?” instead.

| Slide | Point to make |
| --- | --- |
| 1. Gantry | Tagline, actual team members and roles |
| 2. Problem | Show the equal-total batch and ask which record disappeared. |
| 3. Solution | Show the source register entering independently, followed by checks, one repair and the release decision. |
| 4. Innovation | Show an evidence-linked finding and explain how Gantry controls the write. Acknowledge existing validators, retries and tracing tools. |
| 5. Users and impact | Focus on developers and invoice reviewers. Show a measured result or clearly labelled evaluation plan. |
| 6. Technology | List only confirmed components. Separate implemented features from proposed work. |
| 7. Implementation | Show owners, milestones, dependencies and what gets cut if time runs short. |
| 8. Proof | Show an actual trace or label the diagram as proposed. Include working links and known limitations. |

**Three-minute demo**

- **0–30 seconds** — Show the source and candidate side by side. Ask the audience to compare count and total.
- **30–80 seconds** — Run Gantry. Highlight the duplicate and missing IDs, their evidence and zero ledger writes.
- **80–125 seconds** — Show the single correction, re-verification, original attempt and four accepted IDs.
- **125–155 seconds** — Run a fresh request with a deliberately unavailable required auditor. Show UNVERIFIED and an unchanged ledger.
- **155–180 seconds** — Present one measured comparison with a limitation. If unmeasured, state the next experiment.

Avoid claims of production readiness, guaranteed correctness, exclusive novelty, customer traction or a three-line integration without corresponding evidence. Keep the proposal distinct from functionality demonstrated today.

## 12. Definition of done and handoff

- [ ] A new developer can run the demo from the README using synthetic fixtures.
- [ ] The two equal-total errors are identified independently of the worker’s claim.
- [ ] Every mandatory check must pass before the exact approved payload can reach the sandbox.
- [ ] Skips, outages, missing evidence, repeated failures and persistence errors produce no downstream writes.
- [ ] A single repair is followed by full verification. Both attempts survive restart.
- [ ] The UI displays real data, provenance, mode, delivery status and honest error states.
- [ ] A standalone Python example invokes the same engine as the API.
- [ ] Results separate offline tests, live checks, skipped cases and proposed features.
- [ ] Documentation records changes, setup commands, migration and rollback steps, outstanding risks and evidence for each pitch claim.

In your completion report, mark each item **done**, **partial**, **blocked** or **deferred**. Link each completed item to code, a test or a reproducible demo step. If a task is blocked, state the exact dependency and what you completed independently.

## 13. Final request to the implementing agent — give us your honest opinion

After inspecting the code and running the tests, challenge this plan. You have permission to disagree with the proposed architecture. Do not flatter the team, invent flaws to sound critical or assume that adding features makes the project better.

1. **What did we get wrong?** Identify the weakest assumption in this brief and cite a concrete example from the implementation or tests.
2. **Where can a wrong output still ship?** Describe the most consequential remaining failure, its impact and a regression test that would reveal it.
3. **Is the LLM worth its cost?** Compare it with deterministic reconciliation. If you lack evidence, specify the smallest experiment that would settle the question.
4. **What would you remove?** Name one feature you would cut with six hours remaining and explain what that protects.
5. **What would you change or add?** Rank up to three suggestions by expected impact, effort and confidence. For each, give the problem, evidence, simpler alternative, proposed change and acceptance test.
6. **Would you recommend demonstrating this version?** Give a clear yes, conditional yes or no. Distinguish demo readiness from readiness for real customer data. State which claim you would refuse to put on the slide today.

End with the single next action you would take if you owned Gantry. If no additional feature is justified, say so and explain which existing behavior deserves more testing.
