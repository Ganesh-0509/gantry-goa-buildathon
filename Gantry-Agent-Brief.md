# Gantry | Konkan Watch engineering assignment

Act as the repository maintainer and a skeptical reviewer. Work directly in [Ganesh-0509/gantry-goa-buildathon](https://github.com/Ganesh-0509/gantry-goa-buildathon). Deliver tested changes, not just recommendations. Preserve the team’s original work and history. Start with the smallest reproducible failure and make it impossible for an incomplete required audit to count as approval.

## 1. Establish which work to do now

Read repository instructions, current branch, status, latest commits and the actual implementation before editing. Record the starting commit. Preserve unrelated changes, use a dedicated branch or clean worktree and keep fixes, cleanup and new functionality separate. Do not force-push, rewrite history, delete unrelated files, expose private data, spend API credits, publish or merge without authorization. Prepare reviewable commits and a PR description. If pushing a branch or opening a PR was separately authorized, follow that scope.

Read the [event code of conduct](https://www.goabuilds.com/coc) and [Unstop listing](https://unstop.com/hackathons/goa-buildathon-27-goa-buildathon-1789849). The current code of conduct says judged projects must be built during the official 36-hour sprint. Public availability or an early prototype alone does not establish permission to reuse custom code.

- **Before the sprint:** complete sections 2–4 on the existing pre-event prototype. Prepare the test specification, architecture, risk list and schedule for sections 5–8. Do not pass this prototype off as sprint work. Document exactly what predates the event.
- **During the sprint or with explicit organizer clearance:** implement sections 5–8 within the permitted scope. If reuse is not allowed, use a fresh competition workspace and build the competition implementation during the sprint. Keep the earlier work disclosed and accessible. Never backdate work or remove history to imply eligibility.
- If a feature already exists, verify it instead of duplicating it. If permissions are unclear, proceed with independent maintenance and documentation, record the specific remaining eligibility question and keep competition feature development separate.

Use the final eight-slide Gantry deck for proposed behavior and current code/tests for implementation claims. Team lead and primary developer Ganesh Kumar T owns architecture, verification and integration. Niha Fathima owns semantic verification, Madhwaraj S owns backend and release, and Sri Vidhya M owns interface and testing.

## 2. P0 — Reproduce and fix the audit decision bug

Inspect backend/repair.py, especially RepairOrchestrator.execute_verified and _handle_repair. Also inspect backend/models.py, backend/verifiers/adversarial.py, backend/main.py, persistence, tests, UI verdict handling and any release or export callers. Line references below are clues from public main. Recheck current HEAD.

The initial path near lines 102–111 returns UNVERIFIED for SKIP but otherwise falls through to VERIFIED after handling FAIL. The retry path near lines 183–186 accepts PASS **or SKIP** and sets repair_success and REPAIRED_VERIFIED. The README says incomplete required audits already return UNVERIFIED. Fix the behavior before retaining that claim.

### First produce a failing regression test

Use the actual orchestrator and scripted worker/auditor doubles without network calls. Simulate a repairable first discrepancy, a corrected worker response that passes deterministic checks, then a required semantic SKIP. Assert exactly UNVERIFIED, repair attempted once, repair_success false, no approval and no release call. Exercise both entry paths to repair, one from a deterministic mismatch and one from a semantic FAIL. Capture the failure before changing code. If already fixed, report the passing baseline and do not manufacture a failure.

### Implement one decision policy for both attempts

Only explicit, well-formed PASS from every required check may lead to approval. Use the same result classification on both paths. Validate auditor output before reading optional fields. A missing or unknown result must never fall through to success. Keep the public verdict vocabulary compatible. Never treat an outage as an agent error that consumes a repair.

| Condition | Required result |
|---|---|
| All required checks pass initially | VERIFIED, no repair |
| Confirmed, repairable mismatch on first attempt | Give precise feedback and allow one retry |
| Full recheck passes after repair | REPAIRED_VERIFIED, repair_success true |
| Confirmed mismatch remains or a new one appears | FAILED or existing blocked equivalent, no second retry |
| SKIP, missing credentials, provider timeout, unavailable audit, malformed response, missing or unknown verdict on either attempt | UNVERIFIED, no approval, no additional repair |
| Ambiguous or insufficient evidence | Hold for review using a supported non-approval status |
| Explicitly optional check omitted | Only allow if independently configured by the host and logged. Never silently downgrade a required check |

Handle expected provider errors at the correct boundary. Preserve a useful sanitized reason. Do not hide unrelated programming failures under a broad exception or convert them into passes. A failed request must never produce an approval. Clamp automatic worker retries to one even if configuration requests more. Rerun all required checks on the corrected output. Preserve original and repaired snapshots independently, including nested fields. Keep attempt-specific reasons, timing and usage accurate. Unknown cost is not a measured zero.

Review backend/models.py for the missing UNVERIFIED documentation, serialized API responses, stored traces and UI colors. Avoid success checks based on truthiness or string suffixes because UNVERIFIED also ends in VERIFIED. Use an explicit allowlist. If no release service exists, test the actual returned decision and mark release enforcement as planned. Do not invent a passing write test.

### Regression suite and acceptance gate

- Parametrize first attempt and retry with PASS, FAIL, SKIP, timeout, invalid output, unknown verdict and no response. Add missing credentials at the provider adapter boundary.
- Assert exact outcomes, call counts, absence of extra retries and original-output preservation. In backend/test_repair.py replace broad multiple-verdict assertions with deterministic scenarios.
- Check a repair that fixes one field but breaks another. Verify a held trace survives persistence and API serialization. Ensure the UI never shows green approval for a held result.
- Run focused tests, full offline suite, type checks and build commands actually defined in the repo. Separate external integration tests. Record exact passed, failed, skipped and blocked counts. Remove stale 16/19 claims unless reproduced and accurately explained.
- Provide before/after test output, code references and a concise root-cause explanation. If the P0 tests still fail, state that prominently and continue independent cleanup.

## 3. P1 — Clean the public repository without destroying work

Inventory tracked files, file sizes, existing links, duplicate content and references before moving anything. Inspect these candidates individually.

- 27383_TG10_Presentation Round.pptx.pptx and 57.pptx
- Old AgentGuard templates, explanation PDFs and Gantry draft decks
- Conflicting README variants, completion reports, design notes and implementation guides
- Local agent settings, generated output, databases, caches, logs and environment files

Create a keep/move/untrack/review manifest with rationale. Retain one canonical README and one clear documentation entry point. Use git mv for verified project assets and update references. Keep original or ambiguous materials safe. For confirmed unrelated public reference presentations, preserve local copies and stage removal from tracking on the review branch only. Flag questionable ownership, private information and any historical exposure. Moving files to a tracked archive does not make them private. Do not purge history, destroy originals or remove valid attribution.

Keep backend and frontend paths stable. Use docs/ for architecture, current status, benchmark and demo instructions, and assets/ for approved media. Consolidate duplicate documentation. Avoid empty directories, cosmetic churn and unnecessary dependencies. Keep .env.example with dummy values. Never print secrets. Validate every relative link, asset path and setup command from a clean checkout. Verify startup and tests do not depend on untracked local files.

## 4. P1 — Make the first minute of repository review credible

Preserve the improved Gantry branding and tagline. Open with the ₹50,000 example and a concise distinction between the existing email-verification prototype, the simulated invoice walkthrough and the intended sprint implementation. Explain that the trusted register comes from the host, not the worker. Link tested features to code and tests. Mark each item tested, implemented but unverified, partial, simulated, sprint goal or future work.

Resolve contradictions about required audit failures and duplicate-write protection. The deck makes duplicate prevention a sprint goal for the sandbox. Broader production adapters are future work. Do not call the planned 100-case study a result. Label the [30-second walkthrough](https://drive.google.com/file/d/1on8XsoZSSLbhq9QN3MfeFLhOFdsbrQhu/view?usp=sharing) as a simulation. Do not claim awards, production readiness or universal correctness.

## 5. Sprint priority — Make the judge able to change the input

Build an end-to-end invoice sandbox before adding unrelated features. Use the existing proposed Python, FastAPI, SQLite and React/TypeScript stack where permitted. Keep the Goa coastal theme. No real payments, production database writes or private customer records.

| Trusted register | Agent output | Amount |
|---|---|---:|
| INV-101 | INV-101 | ₹10,000 |
| INV-102 | INV-102 | ₹15,200 |
| INV-103 | INV-102 | ₹15,200 |
| INV-104 | INV-104 | ₹9,600 |

Both totals are ₹50,000. Verify by ID multiplicity and amount in integer paise, independent of order. Require valid source IDs, reject ambiguous trusted inputs and identify unexpected IDs. Never infer the expected set from the candidate. A simple ID diff should cost zero model calls.

Provide editable candidate rows, a read-only trusted source, scenario selector, reset, check, repair once, trial and release controls. Return actual backend decisions. Display expected versus observed values, precise evidence, retry history, projected changes and actual row counts. A preset changes inputs, never the answer. A disconnected backend must display unavailable. Clearly label mock providers. Keep the static concept sandbox separate.

## 6. Sprint differentiator — Correct records can still cause a bad action

Support a repeatable judge demonstration with independent resettable fixtures.

1. Compare the batch above. Detect missing INV-103 and duplicate INV-102. Show four rows, matching total, three distinct IDs and zero writes.
2. Give the worker the exact discrepancy and trusted reference. Preserve both attempts and rerun every required check after one repair.
3. On a clean ledger, simulate and then approve the corrected batch. Commit four records only through the release service. Repeat the same request and show zero additional rows.
4. Reset. Let a simulated reviewer post INV-103 between verification and release. Even though the corrected output matches the source, hold the batch. Show the pre-existing reviewer entry and zero **new** rows from Gantry.
5. Separately force a required audit timeout after repair. Show UNVERIFIED, no success receipt and zero new rows. Show a second confirmed mismatch getting blocked.

The worker must not have write access. The host owns the destination, trusted snapshot and policy. Bind approval to the exact saved payload, source version, destination and request ID. Do not accept a client-supplied approval flag or replacement payload. Recheck destination state in the commit transaction. Enforce uniqueness for request IDs and invoice identities within their proper scope. Return the prior receipt on identical retries. Reject reuse of a key for a changed payload. Roll back partial writes. Test concurrent requests, changes after simulation and a mid-transaction failure. Do not promise exactly-once behavior outside this sandbox.

For a separate semantic case, compare “Payment is due within 30 days of delivery” with an agent claiming 30 days from invoice date. Show the relevant passage, why the trigger differs and the proposed correction. Check citation existence and relevance. Hold unclear cases. Distinguish a deterministic rule from an actual model call.

## 7. Sprint evidence — Publish reproducible measurements

Build independently labeled synthetic fixtures with 30 valid and 70 incorrect batches. Use 15 missing, 10 duplicate, 15 amount, 15 semantic and 15 schema cases. Include reordered valid rows and equal-value substitutions. Keep expected answers out of worker inputs. Freeze seeds and persist the dataset version. Separate tuning examples from the final evaluation.

Compare the same cases under A, rules only, B, rules plus semantic audit, and C, rules plus audit and one repair. Keep release conditions identical. Report counts and denominators for initial false approvals, valid holds, independently correct repairs per attempt, wrong repairs, unresolved audits and incorrect final writes. Include median and p95 latency and known provider usage. Separate mocks from live results. Do not treat 100 mocked cases as live model performance.

Run outage, state-change and replay cases separately from invoice accuracy. Publish a runnable command, configuration, commit, raw sanitized results and at least one meaningful limitation. If live calls are unavailable, publish only what actually ran and leave the rest explicitly unmeasured.

Targets for defined fixtures only: detect all seeded duplicate and missing IDs, zero writes on incomplete required audits, zero additional rows on repeat requests and no more than one automatic repair. If a target is missed, report it.

## 8. Delivery order and handoff

- Hours 0–6: agree on host inputs, decisions, fixtures and tests. Build a minimal end-to-end path.
- Hours 6–16: run real record comparisons, semantic checks and read-only trials. Connect the editable interface.
- Hours 16–26: integrate repair, release and receipts. Demonstrate both success and timeout by hour 26.
- Hours 26–36: run the benchmark, test conflicts, rehearse and capture evidence. Prioritize correctness over adding a second domain.
- Stretch only after the core works: a Goa hotel booking import with equal-price substitutions and a room already booked. Reuse the same verification engine.

Finish with a concise handoff covering the starting and final commit, changed files, regression proof, cleanup manifest, test results, feature status, outstanding risks, exact reproduction commands and the strongest reason a judge might reject us. Give an honest verdict on whether the public repo matches the pitch. Identify the single next improvement with the best return. Challenge this plan if the evidence warrants it. Never report work as completed unless it actually ran.
