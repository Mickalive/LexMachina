# OPERATIONAL RESUME — run 51881282084 (direction v68, lane `evaluation`)

**Mode:** OPERATIONAL RESUME from persisted producer snapshot of run **51880814588**.
**Snapshot resumed:** `8b78f4216b4c02d244e02a1004c6f1334d198936` = `cycle/core/evaluation/51880814588/team`
(parent snapshot `71d14f10`, accepted base `ad2568e6` = current `lab/evaluation` head).
**Machine record:** `results/evaluation/operational_resume/51881282084.json`
— verdict `OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY`, **32/32 checks, 0 failed, exit 0**.
**No restart, no re-derivation of closed work, no new measurement** (direction v68 ordered item 5).

---

## 1. Diagnosis of the orchestration/validation failure (run 51880814588)

Evidence (committed this run, read-only GitHub GETs, raw bytes + sha256):
`results/evaluation/orchestration/51881282084_{run_51880814588,jobs_51880814588,team_step_raw_51880814588,resilience_raw_51880814588}.json`.

| Step | Conclusion |
|---|---|
| Run lane cycle | **failure — exit 67, `##[error]LEX_ZERO_DELTA_REPAIR`** |
| Validate active MVP producer state | skipped (no producer validation verdict exists) |
| Enforce lane write scope | skipped (no write-scope verdict exists) |
| Persist team snapshot | success — `nothing to commit, working tree clean`, force-pushed parent head |
| audit / integrate | skipped (no `/audit` ref for 51880814588) |
| resilience | success — `Operational recovery dispatched from snapshot cycle/core/evaluation/51880814588/team` (this run) |

**Classification: `ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE`.**
The control-plane wrapper exports `LEX_REQUIRE_DELTA=1` for *every* evaluation run, which sets
`REPAIR_INTENT=true`; after a clean agent exit it compares `HEAD` and `git status --porcelain`
with their values at step start (`origin/main:.github/scripts/run-ox-with-retry.sh`, guard at
lines 213–216). Both were unchanged **because the resumed snapshot already contained the
complete deliverable committed by run 51879788899** — the resume had nothing left to write.
Persist then reported `nothing to commit, working tree clean` and force-pushed the *same parent
head*, so **no producer work was discarded** (check D5, D6).

It is **not** a model/provider failure, **not** an evidence failure, **not** a validation or
write-scope failure (both guards were skipped, so no such verdict exists for that run), **not**
a frozen-bar problem and **not** a human-gate decision.

## 2. The coupled audit-leg failure (run 51879788899) — why the snapshot is still unaudited

The producer side of this stall is already *done*: run 51879788899's **team job succeeded** and
committed `8b78f421` at 01:57:27Z. Its **`Independent audit` step failed** instead:

```
Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.
OpenCode failed without transient/auth signature (rc=1)
```

* neither `AUTH_RE` nor `NETWORK_RE` (read from `origin/main:.github/scripts/run-ox-with-retry.sh`
  inside the resume instrument, check A3) matches that string, so the wrapper **neither rotated
  the model nor retried** — the audit job died in ~11 s;
* no `results/audit/evaluation/CYCLE_51879788899_GATE.json`, no `/audit` ref, `integrate` skipped;
* `git ls-remote origin refs/heads/lab/evaluation` = `ad2568e6` — **the accepted branch has not
  moved**, so neither failed run promoted anything (check A5).

**Together the two legs are the whole stall: producer complete and audit-ready, audit never ran,
resumes of an already-complete snapshot are structurally zero-delta.**

### Control-plane hardening items (recorded, **not** edited — `.github/**` is control-plane scope)

1. `LEX_REQUIRE_DELTA=1` is exported for all evaluation runs, so the rc-67 *repair* guard also
   fires on **operational resumes** whose correct outcome is verification of an already-complete
   snapshot. Intended fix: exclude resume mode from the guard, or treat "resume of a snapshot
   whose head already carries the deliverable" as satisfying the delta requirement.
2. `AUTH_RE`/`NETWORK_RE` do not cover the provider **free-usage-limit** string, so an independent
   audit of a healthy snapshot dies with `rc=1` and no rotation. Intended fix: add the quota
   string to the rotation-triggering class (or classify it as a retryable provider failure).

## 3. Preserved valid work / snapshot audit-readiness

* `71d14f10..8b78f421` (parent → snapshot): **18 paths, 0 out-of-scope** (check D8).
* `ad2568e6..8b78f421` (accepted base → snapshot): 61 paths, out-of-scope = **exactly** the two
  previously quarantined producer-minted auditor-namespace files
  (`results/audit/evaluation/CYCLE_51873947997_GATE.json`, `reports/audit/evaluation/CYCLE_51873947997.md`),
  preserved verbatim, **never cited as an audit gate** (state gate-key scan: 0 citations, check Q1).
* Prior resume instruments still pass: resume record **25/25**, `state_integrity_gate`
  **ALL_CHECKS_PASS 11/11**, `lane_suite` **88/88**, nested refs `NESTED_REFS_RESOLVED`,
  write-scope preflight `SCOPE_CLEAN` (checks S1–S6).
* This run: `lane_suite` **PASS 88/89 (1 disclosed skip: pytest absent)** →
  `results/evaluation/lane_suite/51881282084.json`; `state_integrity_gate` **ALL_CHECKS_PASS 11/11**
  (pre-state and post-state both recorded); live `write_scope_preflight` **SCOPE_CLEAN**.

### 3b. Test-environment disclosure — a negative result, preserved (check N3)

The producer image ships **without pytest**, so `lane_suite`'s pytest sub-check has been a
disclosed SKIP for many cycles and the 13-file CI list in `lane_suite.py::run_pytest` had not
executed in this image. While diagnosing this resume, **pytest was temporarily installed**
(`pip install pytest`, run 9.2.0) for an unrelated check — which suddenly made that sub-check
executable. Executing the exact CI list revealed:

```
6 failed, 291 passed in 132.27s
```

* `tests/evaluation/test_audit_correction_verification.py::test_state_file_has_mandatory_fields` (`assert 68 == 62`)
* `tests/evaluation/test_packet_admission_conformance.py` — 3 failures (admission block absent from shipped packet; product own-gate black-box `ERROR` vs `EXECUTED`; historical falsification mount set)
* `tests/evaluation/test_rebuild_preflight.py` — 2 failures (`evaluation/frozen_bars/run_bar_gates.py drifted from the freeze`, and the overwrite-refusal message)

Rather than leave the mutation in place (which would silently change the lane gate's behaviour)
or drop the result (which would discard a negative result), the probe
`evaluation/ci_pytest_list_probe_51881282084.py` re-ran **only the failing files in a pristine
detached worktree of the snapshot commit `8b78f421`** — the exact bytes this resume starts from:

* **classification `ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT`**: the identical 6 failing test IDs
  reproduce on the unmodified snapshot, so **none was introduced by run 51881282084**;
* pytest was then **uninstalled**, restoring the contracted image (verified by the resume check
  N3 and by the regression test);
* record: `results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json`.

**Action: disclosed, not fixed.** Repairing pre-existing test failures is new work outside an
operational resume (and would touch a frozen-bar freeze record), so no fix is attempted here;
no frozen bar, rubric, threshold or verdict contract was touched by the probe and no product
measurement was taken.

## 4. v68 lane deliverable verification (re-hash only — nothing re-executed)

Ordered work of the lane question, item by item:

1. **Correction of record (closed):** `results/evaluation/v68_correction_of_record/51871290330.json`
   sha256 `f57bbb11…` and report `f4bd0ef8…` unchanged; `CORRECTION_AND_RESUME_CONFIRMED`,
   claims 8/8, controls 6/6, `falsifier_reexecuted=false`. **CONFIRMED** (V2).
2. **Conditional re-measure:** `NOT_YET_DISCRIMINATING`, carried forward, **not re-executed**.
   Gate `results/evaluation/v68_item2_precondition_gate/50370939399.json` sha256 `d44dd694…`
   unchanged; product mount head observed == pinned == `fe3e1030…` (same commit ⇒ same tree ⇒
   same bytes); **P1=true, P2=false** (full flagship family not regenerated), **P3=false**
   (packet-of-record still counter-vacuous). No synthetic stand-in substituted (V3).
3. **Standing falsification record:** `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`
   sha256 `fd25345b…`, verdict `SOUND_COUNTER_ROW_PRESENT` on packet-of-record `39319405429` —
   unchanged, **not re-run**. No falsifier / d2-probe / item-2 / retrieval-benchmark artifact
   exists for 51880814588, 51879788899 or 51881282084 (V4).
4. **Three non-blocking required fixes of `CYCLE_39965089504_GATE.json`** (sha256 `f915bac8…`)
   are recoverable and quoted here so they are never silently dropped — all three are
   `NON-BLOCKING`:
   * **(D1, wording)** `reports/product/CYCLE_39965089504.md` §6 says the state-cycle test suite
     passes 6/6 while the committed file has 7 tests; `state/product.json` says both
     "7-test re-derivation suite" and "(6 tests)". All 7 pass.
   * **(D2, wording)** the resume-diagnosis record calls `product/tests/test_counter_surface_known.py`
     "(new, 90 lines)" although the file existed on accepted base `b48d6f3`; that cycle appended
     2 D1 tests (90 inserted lines). Inventory wording only.
   * **(D3, environment disclosure)** producer suite 172/1309/20 → 171/1325/20; an auditor
     environment reproduces 172/1308/21 → 171/1324/21 — one mount/data-dependent skip-to-pass
     variance present on **both** trees, so FAILED sets and the 0-new/1-fixed conclusion are
     unaffected. Worth one disclosing sentence when suite counts are published.
5. **No re-derivation:** no frozen bar, rubric, threshold or verdict contract was edited; no
   universal-174k benchmark was rerun; no serve verdict was issued (V1, V4, `no_frozen_edits`).

## 5. Posture and claim ceiling (fail-closed)

`packet_admitted = false`, `machine_gate_ready = false`, `human_gate_ready = false`,
`ready_for_owner_session = false`, `owner_decision_required = false`. No serve verdict.
`accepted_run_id` stays **40258497460**; `direction_version` 68; `continue_recommended=false`
for this question stands (no same-question successor until Product lands the rejection/incumbent
full-family regeneration or the director resolves the standing `PIVOT_WITHIN_MISSION` choice).
`audit_status = PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence = false`.

> **Claim ceiling:** operational-resume diagnosis of two orchestration legs (producer rc-67
> zero-delta guard; audit-leg provider free-usage limit rc-1), snapshot completeness
> verification, write-scope preflight, and re-hash confirmation of already-accepted/closed
> deliverables. **No product measurement, no bar movement, no serve verdict, no acceptance.**
> This cycle is OPERATIONAL evidence, not claim-bearing measurement (direction v68 item 5).
> The quarantined producer-minted audit pair from run 51873947997 confers nothing.

**Artifacts:** `evaluation/fetch_orchestration_evidence_51881282084.py`,
`evaluation/operational_resume_51881282084.py`, `evaluation/ci_pytest_list_probe_51881282084.py`,
`evaluation/state_update_51881282084.py`,
`tests/evaluation/test_operational_resume_51881282084.py`,
`results/evaluation/orchestration/51881282084_*` (9 files incl. the CI-list probe),
`results/evaluation/operational_resume/51881282084.json`,
`results/evaluation/lane_suite/51881282084.json`,
`results/evaluation/state_integrity_gate/51881282084{,_prestate}.json`,
`state/evaluation.json` (+ lane mirror, append-only).
Network: 8 read-only GitHub API calls for platform evidence; no product/corpus network use.
