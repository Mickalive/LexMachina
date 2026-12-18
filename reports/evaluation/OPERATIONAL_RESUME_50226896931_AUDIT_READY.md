# Operational Resume 50229837146 — Audit-Ready (snapshot 50226896931)

- Lane: `evaluation` (core)
- Mode: `OPERATIONAL_RESUME` (no new same-question evidence cycle)
- Run: `50229837146` (this resume) resumed persisted producer snapshot run `50226896931`
  (team ref `7a20fb1e3d44ff771122056fc06b789d537c8a91`, also
  `origin/cycle/core/evaluation/50226896931/team(+team-attempt-1)`).
- Direction: v68 (`state/factory_direction.json` sha256 pinned in the freeze record).
- Verdict: `SNAPSHOT_50226896931_VERIFIED_AUDIT_READY` (pre-update exit 0,
  `failed_hypotheses=[]`; post-update exit 0, `failed_checks=[]`, 19/19 checks).
- Audit status: `PENDING_INDEPENDENT_AUDIT` / `accepted_as_evidence=false`. This pack satisfies
  **neither** half of factory-wide requirement 4 for `50226896931` or `50229837146`.
- Freeze-first integrity: the frozen V1 pre-update instrument ran cleanly (no amendment needed);
  hypothesis and instrument are pinned in `OPERATIONAL_RESUME_50229837146_FREEZE_V1.json`
  (47 pinned inputs).

## 1. Orchestration / validation failure diagnosed

Source: unauthenticated public GitHub REST captures under
`results/evaluation/orchestration/50229837146_github_api/` (manifest `n_files` 62, including the
manifest itself; `MANIFEST.json` records every capture limitation and `reused_from` provenance
for sweep rows and prior annotation captures copied byte-identically).

- Run `50226896931` (`Core evaluation dirV68 repair0`, attempt 1, head
  `583f2129655c1522f78e34b72af4bdddc11d34fe`) concluded **failure**.
- Team job `154907485316`: **success** (1325 s). Every step succeeded, including
  `Run lane cycle` (1277 s), `Validate active MVP producer state`, `Clean generated junk`,
  `Enforce lane write scope` and `Persist team snapshot` (≤4 s), pushing snapshot `7a20fb1e`
  to `cycle/core/evaluation/50226896931/team` (+`-attempt-1`).
- **Spurious-annotation disclosure:** the team job carries 6 failure-level check-run
  annotations at path `.github` (lines 4910, 4909, 4879, 4877, 4865, 4864) whose messages
  quote source-text fragments of an rc-78/work-quantum template, including the literal string
  `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2323`. These are log-parser/source-text artifacts,
  **not** a work-quantum failure: all 12 team step conclusions are `success`, the job concluded
  `success`, and its duration was 1325 s (`Run lane cycle` 1277 s), far below the 2700 s
  quantum. The team job's success and the snapshot push are therefore genuine.
- Audit job `154916407440`: **failure** (59 s). The **only** failing step is
  `Independent audit` (16 s, 05:07:34Z→05:07:50Z) with annotation failure
  `Process completed with exit code 1.`; the following steps
  `Enforce audit scope and read gate` and `Persist audit snapshot` were **skipped**.
- `integrate` job `154916930070`: **skipped**. `resilience` job `154916928467`: **success**
  (9 s) — dispatched this resume (`resume_from_run_id=50226896931`, `repair_round=0`).
- No `cycle/core/evaluation/50226896931/audit` ref exists; no
  `results/audit/evaluation/CYCLE_50226896931_GATE.json` exists.

**Diagnosis: `AUDIT_LEG_FAILURE_EXIT_1`** at the independent-audit step, confidence
**`API_AND_ANNOTATION_PROVEN`**. Not team work-quantum expiry (no real rc 78 / 2700 s), not
write-scope failure (exit 3), not MVP-state validation failure (exit 69, the validate step
succeeded), not zero-delta repair (rc 67), and not a product/benchmark/human-gate or
evaluation-lane defect. Agent-internal log bytes are **not** retrievable unauthenticated:
job/run logs endpoints returned HTTP `403 Must have admin rights to Repository.` (captured
under the manifest's `capture_limitations`); the exit code, failed step and job conclusions
are API/annotation-proven, and no log bytes are claimed.

### Cross-lane control sweep (audit-leg class distinct from work-quantum and zero-delta classes)

`audit_leg_control_sweep.json` — the 12 most recent completed core-lane runs in the public API
listing at capture time, including `50226896931`. This is a **sample, not a complete census**.

| run | lane | team | audit | failure class | team s |
|---|---|---|---|---|---|
| 50226896931 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1325 |
| 50226453430 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 781 |
| 50225896581 | product | failure | skipped | ZERO_DELTA_REPAIR_EXIT_67 | 237 |
| 50223668766 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 936 |
| 50223369084 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1607 |
| 50217791825 | product | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2800 |
| 50217553813 | evaluation | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2763 |
| 50215773229 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 797 |
| 50214784018 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1183 |
| 50213336481 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 985 |
| 50213053153 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 697 |
| 50209752502 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1526 |

**Class counts:** `AUDIT_LEG_FAILURE_EXIT_1`: 9 (both lanes, including `50226896931`, team
green); `WORK_QUANTUM_EXPIRED_EXIT_78`: 2 (`50217791825` product, `50217553813` evaluation,
both with rc 78 and 2700 s quantum markers); `ZERO_DELTA_REPAIR_EXIT_67`: 1
(`50225896581`). Rows `50226896931` and `50226453430` were captured fresh; other rows reuse
prior committed captures with `reused_from` provenance, and row `50217553813`'s
work-quantum classification is read from the committed predecessor team annotation
(`annotations_sweep_team_50217553813_154895906414.json`) copied byte-identically into the
new capture directory with provenance. The audit-leg failure of `50226896931` belongs to the
systemic audit-leg class observed in both lanes, distinct from the work-quantum and
zero-delta classes. Not a product defect, not a benchmark defect, not a human-gate problem,
not an evaluation-lane defect.

## 2. Snapshot deliverable verified from committed bytes

`results/evaluation/operational_resume_50226896931/verification_50229837146.json` (pre-update)
and `verification_post_update_50229837146.json` (post-update), both exit 0.

- HEAD is the snapshot (`7a20fb1e…`); state twins `state/evaluation.json` and
  `evaluation/state/evaluation.json` **byte-identical**.
- `evidence_refs_n == len(evidence_refs)`: **918 at snapshot freeze -> 946 after this run's
  additive folds** (+28 refs); **0 duplicates**; **0 missing**; all freeze `pinned_inputs`
  sha256s match (pre-update; post-update every pin except the two sanctioned state twins,
  which are recorded before/after as EXPECTED-TO-CHANGE).
- Workflow MVP-state validation condition holds: `direction_version == 68` and
  `cycle_status == COMPLETE` (not INITIALIZED), and the validate step itself succeeded on the
  predecessor team job.
- `state_integrity_gate` -> `ALL_CHECKS_PASS` (11/11), pre-update and post-update.
- `nested_evidence_refs_guard` -> **6 unresolved / 0 top-level**, identical to baseline and
  unchanged after this report artifact exists (all 6 are the long-disclosed 50174415589 pack
  files).
- v68 item-(1) correction note
  `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` present, referenced
  in `evidence_refs`, sha256 `b10eeb3a…5dc48d` — **preserved, not re-derived**.
- Accepted gate `results/audit/evaluation/CYCLE_40258497460_GATE.json` still
  `gate=PASS`, `safe_to_integrate=true`, sha256 unchanged.
- Predecessor pack (run `50226896931` resuming `50223369084`) records all verify: pre-update,
  post-update and summary verdicts are `SNAPSHOT_50223369084_VERIFIED_AUDIT_READY`; its
  post-update checks are 19/19 with `failed_checks=[]`; its final state-integrity gate is
  11/11; its nested guard is 6/0; its write-scope check is `SCOPE_CHECK_PASS` with only the
  state twins changed; its attempt-1 typebug disclosure is preserved unedited; its report
  exists. **Its summary's eight claimed self-hashes ALL match committed bytes (0 stale
  fields)** — verified and preserved unedited.
- Scope: vs snapshot head `7a20fb1e` the **only** tracked changes are the two state twins; all
  other additions are new evaluation-namespaced files.
- `accepted_run_id` stays `40258497460`; `accepted_as_evidence=false`;
  `audit_status=PENDING_INDEPENDENT_AUDIT`; `continue_recommended=false`; **all posture flags
  false**; no serve verdict.

## 3. Test reuse — and preserved negatives

`results/evaluation/orchestration/50229837146_reused_tests_multiling_prov.json`.
Runner: `evaluation/no_pytest_runner.py` — **pytest is absent in this image** (standing
disclosure; the shim is an UPPER BOUND and counts unsupported constructs as NOT-RUN, never
passed). No benchmark/falsifier/D2 probe/174k rerun. The capture step used read-only public
GitHub REST metadata calls only; the verification/test instruments make zero network calls.

- **Multilingual / provenance / boilerplate suites (executed unchanged): 43 pass, 1 fail,
  4 unsupported.** Per-file outcome tuples match predecessor run `50226896931` **exactly**,
  including the standing pre-existing `tests/evaluation/test_mount_provenance_gate.py`
  (8 pass / 1 fail / 4 unsupported), which has reproduced identically since run `48875118218`.
- **Disclosure-clobber restore proven:** `test_disclosure_provenance_crosscheck.py` writes over
  `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` as a side effect;
  it was restored to its committed bytes (`07dff416…fbd3ca0`,
  `restored_to_committed_bytes=true`) and the live re-exec was re-homed to
  `50229837146_local_reexec.json` per F-3B append-only.
- **Operational-resume contract suites: 69 pass, 6 fail.** The new contract file
  `tests/evaluation/test_operational_resume_50229837146.py` passes **14/14** (pre-update and
  post-update); the predecessor contract file `tests/evaluation/test_operational_resume_50226896931.py`
  passes 13/14 (its one failure is a historical snapshot-diff fixture). All six failures are
  **PRE-EXISTING at snapshot head `7a20fb1e`**, proven executably:

  `preexisting_state_test_failures_50229837146.json` -> `PRE_EXISTING_FAILURES_CONFIRMED`,
  arm A (current worktree) 55 passed / 6 failed, arm B (throwaway `git worktree --detach` of
  `7a20fb1e`) 55 passed / 6 failed, **regressions introduced by this cycle: none**, exit 0.
  Instrument adapted from `run_preexisting_state_test_check_50226896931.py`.

  | failing test | class |
  |---|---|
  | `test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity` | stale hardcoded run-identity block (`github_run == 50206893193`) left behind by later state advances |
  | `test_operational_resume_50206893193.py::test_state_is_stamped_for_this_run_and_refs_resolve` | run-bound stamp assertion of a historical pack; cannot hold after later sanctioned advances |
  | `test_operational_resume_50214784018.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `6f3c922d` predates committed packs |
  | `test_operational_resume_50217553813.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `13ba6735` predates committed packs |
  | `test_operational_resume_50223369084.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `2dd60162` predates its own commit `3876d167` |
  | `test_operational_resume_50226896931.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `3876d167` predates its own commit `7a20fb1e` |

  **No test, freeze, bar, rubric or threshold was edited.** The stale guard is recorded as a
  control-plane/fixture gap for the cycle that next owns the state advance.

## 4. v68 ordered work

- **Item (1) — correction of record: DELIVERED, preserved, not re-derived.** See §2.
- **Item (2) — conditional re-measure: `NOT_YET_DISCRIMINATING`, not executed.** The accepted
  product mount `/tmp/lex_accepted/product` is unchanged at `fe3e1030`. No accepted product
  evidence proves the rejection/incumbent leg landed on the full flagship family **and** the
  full family was regenerated, so the precondition stays unmet: no conditional re-measure and
  no synthetic stand-in.
- **Items (3)–(5):** no new same-question cycle; no frozen bar, rubric, threshold or
  verdict-contract edit; no serve verdict; no owner-session/human-gate action.

Standing negatives unchanged: `LABEL_SOUND 5/65` unmet, `GEOMETRY_SOUND 0/3` unmet, both
DO-NOT-SERVE orders stand, comparative map-vs-ranked-list half vacuous.

## 5. Claim ceiling (what this pack is NOT)

Operational-verification pack for the persisted producer snapshot of run `50226896931`. It
diagnoses the audit-leg orchestration failure from captured API/annotation metadata, discloses
and rejects the spurious rc-78 annotations on the successful team job, publishes a cross-lane
control sweep, verifies the snapshot deliverable from committed bytes, reuses the committed
multilingual/provenance suites, and makes the snapshot audit-ready.

It is **NOT** new benchmark evidence; it scores **no** frozen bar; it issues **no** serve
verdict; it does **not** re-run any falsifier/probe/174k benchmark; it does **not** claim
agent-internal log bytes were retrieved; it does **not** claim the control sweep is a complete
census; and it **never** satisfies requirement 4.

## 6. Control-plane gaps recorded (never edited from this lane)

No `.github/**` file was modified; `git diff` against the snapshot head shows only the two state
twins.

1. **Audit-leg exit-1 failure recurs across both lanes.** In the 12-run sample, 9 audit jobs
   failed at `Independent audit` while their team jobs succeeded, 2 team jobs died at
   `Run lane cycle` with rc 78 / `LEX_WORK_QUANTUM_EXPIRED` at 2700 s (both lanes), and 1
   repaired a zero-delta failure (rc 67). Unauthenticated logs remain HTTP 403; the exact
   agent-internal trace is unavailable. Suggested owner action: persist the failing command's
   stderr/checkpoint as an artifact so resumes are diagnosable without public-log rights.
2. **Spurious rc-78 annotations on successful team jobs.** The team job of `50226896931`
   carries 6 failure-level `.github` annotations quoting an rc-78 template while every step
   succeeded; alert/annotation tooling should not parse workflow source fragments as errors.
3. **Stale durable state guard and run-bound contract fixtures.** The six pre-existing
   contract failures above; repair belongs to the cycle that owns the state advance.
4. **Manifest/reuse note:** row `50217553813`'s work-quantum class required the predecessor's
   committed annotation capture (copied byte-identically with `reused_from` provenance); the
   audit-leg sweep is a 12-run public API sample, not a census.

## 7. Reproduction

```bash
cd <repo>
# frozen pre-update verification
python3 evaluation/operational_resume_50229837146.py \
  --out results/evaluation/operational_resume_50226896931/verification_50229837146.json
# reused suites (pytest absent) and pre-existing-failure proof
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_reused_multiling_prov_tests_50229837146.py
# state update (idempotent, passes fold late refs) and post-update verification
python3 evaluation/state_update_50229837146.py
python3 evaluation/operational_resume_50229837146_post_update.py \
  --out results/evaluation/operational_resume_50226896931/verification_post_update_50229837146.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_preexisting_state_test_check_50229837146.py
# final gates
python3 evaluation/state_integrity_gate.py --run-id 50229837146 \
  --out results/evaluation/operational_resume_50226896931/state_integrity_gate_50229837146_final.json
```

## 8. Artifact index

| artifact | purpose |
|---|---|
| `evaluation/OPERATIONAL_RESUME_50229837146_HYPOTHESIS_V1.json` | freeze-first hypotheses H1–H4 + success rule |
| `evaluation/OPERATIONAL_RESUME_50229837146_FREEZE_V1.json` | pins (47 inputs), frozen before execution |
| `evaluation/operational_resume_50229837146.py` | frozen pre-update instrument |
| `evaluation/operational_resume_50229837146_post_update.py` | post-update verification (separately pinned) |
| `evaluation/state_update_50229837146.py` | additive, idempotent twin state update |
| `evaluation/write_scope_50229837146.py` | write-scope classifier for this run |
| `evaluation/run_reused_multiling_prov_tests_50229837146.py` | reused-suite runner + disclosure restore |
| `evaluation/run_preexisting_state_test_check_50229837146.py` | arm-A / arm-B pre-existing-failure proof |
| `evaluation/orchestration_capture_50229837146.py` | fresh public-API capture (descriptive) |
| `evaluation/orchestration_sweep_50229837146.py` | cross-lane control sweep builder |
| `tests/evaluation/test_operational_resume_50229837146.py` | contract tests (14/14 pass) |
| `results/evaluation/orchestration/50229837146_github_api/` | captured run/jobs/annotations/log probes + sweep |
| `results/evaluation/operational_resume_50226896931/` | verification, post-update, gates, pre-existing proof, write-scope, summary |
