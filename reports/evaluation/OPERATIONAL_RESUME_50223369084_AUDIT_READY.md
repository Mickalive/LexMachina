# Operational Resume 50226896931 — Audit-Ready (snapshot 50223369084)

- Lane: `evaluation` (core)
- Mode: `OPERATIONAL_RESUME` (no new same-question evidence cycle)
- Run: `50226896931` (this resume) resumed persisted producer snapshot run `50223369084`
  (team ref `3876d1670ab7c6e38ec7aa57d54c4cd66850b00f`, also
  `origin/cycle/core/evaluation/50223369084/team(+team-attempt-1)`).
- Direction: v68 (`state/factory_direction.json` sha256 pinned in the freeze record).
- Verdict: `SNAPSHOT_50223369084_VERIFIED_AUDIT_READY` (pre-update exit 0,
  `failed_hypotheses=[]`; post-update exit 0, `failed_checks=[]`, 19/19 checks).
- Audit status: `PENDING_INDEPENDENT_AUDIT` / `accepted_as_evidence=false`. This pack satisfies
  **neither** half of factory-wide requirement 4 for `50223369084` or `50226896931`.
- Freeze-first integrity note: the frozen v1 pre-update instrument had a pure Python int-vs-str
  run-id comparison defect; its raw attempt-1 output is preserved at
  `results/evaluation/operational_resume_50223369084/verification_50226896931_attempt1_typebug.json`,
  the v1 instrument is preserved unchanged, and `FREEZE_AMENDMENT_V1` pins a separately-hashed v2
  instrument that changed ONLY that comparison (no hypothesis, success rule, threshold or pin).

## 1. Orchestration / validation failure diagnosed

Source: unauthenticated public GitHub REST captures under
`results/evaluation/orchestration/50226896931_github_api/` (manifest `n_files` 41: 40 captured
files plus the manifest itself, with `control_sweep_file`/sha recorded and the additive
supplement recorded alongside; `MANIFEST.json` records every capture limitation).

- Run `50223369084` (`Core evaluation dirV68 repair0`, attempt 1, head
  `dad1de9112b1cf232dc7197dce2023bd270eb02e`) concluded **failure**.
- Team job `154895982205`: **success** (1607 s). Every step succeeded, including
  `Run lane cycle` (1547 s), `Validate active MVP producer state`, `Clean generated junk`,
  `Enforce lane write scope` and `Persist team snapshot`, pushing snapshot `3876d167` to
  `cycle/core/evaluation/50223369084/team` (+`-attempt-1`). Team annotations are empty.
- Audit job `154906921547`: **failure** (59 s). The **only** failing step is
  `Independent audit` (16 s, 04:43:50Z→04:44:06Z) with annotation failure
  `Process completed with exit code 1.`; the following steps
  `Enforce audit scope and read gate` and `Persist audit snapshot` were **skipped**.
- `integrate` job `154907362095`: **skipped**. `resilience` job `154907360470`: **success** —
  dispatched this resume (`resume_from_run_id=50223369084`, `repair_round=0`).
- No `cycle/core/evaluation/50223369084/audit` ref exists; no
  `results/audit/evaluation/CYCLE_50223369084_GATE.json` exists.

**Diagnosis: `AUDIT_LEG_FAILURE_EXIT_1`** at the independent-audit step, confidence
**`API_AND_ANNOTATION_PROVEN`**. Not team work-quantum expiry (no rc 78 / 2700 s), not
write-scope failure (exit 3), not MVP-state validation failure (exit 69, the validate step
succeeded), not zero-delta repair (rc 67), and not a product/benchmark/human-gate or
evaluation-lane defect. Agent-internal log bytes are **not** retrievable unauthenticated:
job/run logs endpoints returned HTTP `403 Must have admin rights to Repository.` (captured
under the manifest's `capture_limitations`); the exit code, failed step and job conclusions
are API/annotation-proven, and no log bytes are claimed.

### Cross-lane control sweep (audit-leg class distinct from work-quantum and zero-delta classes)

`audit_leg_control_sweep.json` — the 12 most recent completed core-lane runs in the public API
listing at capture time, including `50223369084`. This is a **sample, not a complete census**.

| run | lane | team | audit | failure class | team s |
|---|---|---|---|---|---|
| 50225896581 | product | failure | skipped | ZERO_DELTA_REPAIR_EXIT_67 | 237 |
| 50223668766 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 936 |
| 50223369084 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1607 |
| 50217791825 | product | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2800 |
| 50217553813 | evaluation | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78* | 2763 |
| 50215773229 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 797 |
| 50214784018 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1183 |
| 50213336481 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 985 |
| 50213053153 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 697 |
| 50209752502 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1526 |
| 50207346275 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 914 |
| 50206893193 | evaluation | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2765 |

\*The frozen sweep bytes classify `50217553813` conservatively as `OTHER_OR_UNCLASSIFIED`
because its helper looked only for a sweep-named annotation capture for that run; the
predecessor pack's committed team annotation (`annotations_team_154876976627.json`) carries
the rc 78 / `LEX_WORK_QUANTUM_EXPIRED seconds=2700` messages and its own sweep classified the
row `WORK_QUANTUM_EXPIRED_EXIT_78`. The frozen sweep is preserved unchanged (and stays
freeze-pinned); the additive supplement
`audit_leg_control_sweep_supplement_v1.json` records the recovered classification from that
committed annotation.

**Class counts as frozen:** `AUDIT_LEG_FAILURE_EXIT_1`: 8 (both lanes, including
`50223369084`, team green); `WORK_QUANTUM_EXPIRED_EXIT_78`: 2; `ZERO_DELTA_REPAIR_EXIT_67`:
1. **Corrected via supplement:** audit-leg 8, work-quantum 3
  (`50217791825` product, `50217553813` evaluation, `50206893193` evaluation), zero-delta 1.
The audit-leg failure of `50223369084` belongs to the systemic audit-leg class observed in
both lanes, distinct from the work-quantum class the predecessor pack diagnosed.

Not a product defect, not a benchmark defect, not a human-gate problem, not an
evaluation-lane defect.

## 2. Snapshot deliverable verified from committed bytes

`results/evaluation/operational_resume_50223369084/verification_50226896931.json` (pre-update)
and `verification_post_update_50226896931.json` (post-update), both exit 0.

- HEAD is the snapshot (`3876d167…`); state twins `state/evaluation.json` and
  `evaluation/state/evaluation.json` **byte-identical**.
- `evidence_refs_n == len(evidence_refs)`: **887 at snapshot freeze -> 918 after this run's
  additive folds** (+31 refs); **0 duplicates**; **0 missing**; all freeze `pinned_inputs`
  sha256s match (pre-update; post-update every pin except the two sanctioned state twins,
  which are recorded before/after as EXPECTED-TO-CHANGE).
- Workflow MVP-state validation condition holds: `direction_version == 68` and
  `cycle_status == COMPLETE` (not INITIALIZED), and the validate step itself succeeded on the
  predecessor team job.
- `state_integrity_gate` -> `ALL_CHECKS_PASS` (11/11), pre-update and post-update.
- `nested_evidence_refs_guard` -> **6 unresolved / 0 top-level**, identical to baseline and
  unchanged after the report artifact exists (all 6 are the long-disclosed 50174415589 pack
  files).
- v68 item-(1) correction note
  `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` present, referenced
  in `evidence_refs`, sha256 `b10eeb3a…5dc48d` — **preserved, not re-derived**.
- Accepted gate `results/audit/evaluation/CYCLE_40258497460_GATE.json` still
  `gate=PASS`, `safe_to_integrate=true`, sha256 unchanged.
- Predecessor pack (`50223369084` resuming `50217553813`) records all verify: pre-update,
  post-update and summary verdicts are `SNAPSHOT_50217553813_VERIFIED_AUDIT_READY`; its
  post-update checks are 17/17 with `failed_checks=[]`; its final state-integrity gate is
  11/11; its nested guard is 6/0; its report exists. **Its summary's seven claimed self-hashes
  ALL match committed bytes (0 stale fields)** — verified and preserved unedited; the prior
  pack's self-hash staleness was repaired in that cycle before its snapshot was committed.
- Scope: vs snapshot head `3876d167` the **only** tracked changes are the two state twins; all
  other additions are new evaluation-namespaced files.
- `accepted_run_id` stays `40258497460`; `accepted_as_evidence=false`;
  `audit_status=PENDING_INDEPENDENT_AUDIT`; `continue_recommended=false`; **all posture flags
  false**; no serve verdict.

## 3. Test reuse — and preserved negatives

`results/evaluation/orchestration/50226896931_reused_tests_multiling_prov.json`.
Runner: `evaluation/no_pytest_runner.py` — **pytest is absent in this image** (standing
disclosure; the shim is an UPPER BOUND and counts unsupported constructs as NOT-RUN, never
passed). No benchmark/falsifier/D2 probe/174k rerun. The capture step used read-only public
GitHub REST metadata calls only; the verification/test instruments make zero network calls.

- **Multilingual / provenance / boilerplate suites (executed unchanged): 43 pass, 1 fail,
  4 unsupported.** Per-file outcome tuples match predecessor run `50223369084` **exactly**,
  including the standing pre-existing `tests/evaluation/test_mount_provenance_gate.py`
  (8 pass / 1 fail / 4 unsupported), which has reproduced identically since run `48875118218`.
- **Disclosure-clobber restore proven:** `test_disclosure_provenance_crosscheck.py` writes over
  `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` as a side effect;
  it was restored to its committed bytes (`07dff416…fbd3ca0`,
  `restored_to_committed_bytes=true`) and the live re-exec was re-homed to
  `50226896931_local_reexec.json` per F-3B append-only.
- **Operational-resume contract suites: 56 pass, 5 fail.** The new contract file
  `tests/evaluation/test_operational_resume_50226896931.py` passes **14/14**; the predecessor
  contract file `tests/evaluation/test_operational_resume_50223369084.py` passes 12/13 (its one
  failure is a historical snapshot-diff fixture). All five failures are **PRE-EXISTING at
  snapshot head `3876d167`**, proven executably:

  `preexisting_state_test_failures_50226896931.json` -> `PRE_EXISTING_FAILURES_CONFIRMED`,
  arm A (current worktree) 42 passed / 5 failed, arm B (throwaway `git worktree --detach` of
  `3876d167`) 42 passed / 5 failed, **regressions introduced by this cycle: none**, exit 0.
  Instrument adapted from `run_preexisting_state_test_check_50223369084.py`.

  | failing test | class |
  |---|---|
  | `test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity` | stale hardcoded run-identity block (`github_run == 50206893193`) left behind by later state advances |
  | `test_operational_resume_50206893193.py::test_state_is_stamped_for_this_run_and_refs_resolve` | run-bound stamp assertion of a historical pack; cannot hold after later sanctioned advances |
  | `test_operational_resume_50214784018.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `6f3c922d` predates committed packs |
  | `test_operational_resume_50217553813.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `13ba6735` predates committed packs |
  | `test_operational_resume_50223369084.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `2dd60162` predates its own commit `3876d167` |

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

Operational-verification pack for the persisted producer snapshot of run `50223369084`. It
diagnoses the audit-leg orchestration failure from captured API/annotation metadata, publishes
a cross-lane control sweep plus a supplementary correction recovered from committed predecessor
annotations, verifies the snapshot deliverable from committed bytes, reuses the committed
multilingual/provenance suites, and makes the snapshot audit-ready.

It is **NOT** new benchmark evidence; it scores **no** frozen bar; it issues **no** serve
verdict; it does **not** re-run any falsifier/probe/174k benchmark; it does **not** claim
agent-internal log bytes were retrieved; it does **not** claim the control sweep is a complete
census; and it **never** satisfies requirement 4.

## 6. Control-plane gaps recorded (never edited from this lane)

No `.github/**` file was modified; `git diff` against the snapshot head shows only the two state
twins.

1. **Audit-leg exit-1 failure recurs across both lanes.** In the 12-run sample, 8 audit jobs
   failed at `Independent audit` (59–124 s) while their team jobs succeeded, 3 team jobs died
   at `Run lane cycle` with rc 78 / `LEX_WORK_QUANTUM_EXPIRED` at 2700 s (both lanes), and 1
   repaired a zero-delta failure (rc 67). Unauthenticated logs remain HTTP 403; the exact
   agent-internal trace is unavailable. Suggested owner action: persist the failing command's
   stderr/checkpoint as an artifact so resumes are diagnosable without public-log rights.
2. **Stale durable state guard and run-bound contract fixtures.** The five pre-existing
   contract failures above; repair belongs to the cycle that owns the state advance.
3. **Annotation reuse gap in the frozen sweep builder.** The frozen sweep helper did not look
   up the predecessor's committed annotation for the resumed run `50217553813`; preserved as
   frozen bytes and corrected additively in the supplement from committed provenance.

## 7. Reproduction

```bash
cd <repo>
# frozen pre-update verification (v2 corrected instrument, FREEZE_AMENDMENT_V1;
# v1 instrument and raw attempt-1 output are preserved)
python3 evaluation/operational_resume_50226896931_v2.py \
  --out results/evaluation/operational_resume_50223369084/verification_50226896931.json
# reused suites (pytest absent) and pre-existing-failure proof
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_reused_multiling_prov_tests_50226896931.py
# state update (idempotent, passes fold late refs) and post-update verification
python3 evaluation/state_update_50226896931.py
python3 evaluation/operational_resume_50226896931_post_update.py \
  --out results/evaluation/operational_resume_50223369084/verification_post_update_50226896931.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_preexisting_state_test_check_50226896931.py
# final gates
python3 evaluation/state_integrity_gate.py --run-id 50226896931 \
  --out results/evaluation/operational_resume_50223369084/state_integrity_gate_50226896931_final.json
```

## 8. Artifact index

| artifact | purpose |
|---|---|
| `evaluation/OPERATIONAL_RESUME_50226896931_HYPOTHESIS_V1.json` | freeze-first hypotheses H1–H4 + success rule |
| `evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_V1.json` | pins (35 inputs), frozen before execution |
| `evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_AMENDMENT_V1.json` | preserves v1 type-bug attempt; pins corrected v2 instrument |
| `evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_AMENDMENT_V2.json` | state-twin expected-to-change rule; pins state-update + post-update + pre-existing instruments |
| `evaluation/operational_resume_50226896931.py` | frozen v1 pre-update instrument (preserved unchanged) |
| `evaluation/operational_resume_50226896931_v2.py` | separately-pinned v2 pre-update instrument (only int/str comparison fixed) |
| `evaluation/operational_resume_50226896931_post_update.py` | post-update verification (separately pinned) |
| `evaluation/state_update_50226896931.py` | additive, idempotent twin state update |
| `evaluation/run_reused_multiling_prov_tests_50226896931.py` | reused-suite runner + disclosure restore |
| `evaluation/run_preexisting_state_test_check_50226896931.py` | arm-A / arm-B pre-existing-failure proof |
| `tests/evaluation/test_operational_resume_50226896931.py` | this run's contract tests (14/14) |
| `results/evaluation/orchestration/50226896931_github_api/` | 40 API capture files + manifest entry (41) + frozen audit-leg control sweep + supplement |
| `results/evaluation/orchestration/50226896931_reused_tests_multiling_prov.json` | reuse record |
| `results/evaluation/operational_resume_50223369084/` | verification, typebug attempt, gates, nested-refs, pre-existing proof, summary, write scope |
| `reports/evaluation/OPERATIONAL_RESUME_50223369084_AUDIT_READY.md` | this report |
