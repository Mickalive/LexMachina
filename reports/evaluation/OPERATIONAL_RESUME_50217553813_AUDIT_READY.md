# Operational Resume 50223369084 — Audit-Ready (snapshot 50217553813)

- Lane: `evaluation` (core)
- Mode: `OPERATIONAL_RESUME` (no new same-question evidence cycle)
- Run: `50223369084` (this resume) resumed persisted producer snapshot run `50217553813`
  (team ref `2dd60162e543d6b71ed9b333e0cfd2217b7b28a5`, also
  `origin/cycle/core/evaluation/50217553813/team(+team-attempt-1)`).
- Direction: v68 (`state/factory_direction.json` sha256 pinned in the freeze record).
- Verdict: `SNAPSHOT_50217553813_VERIFIED_AUDIT_READY` (exit 0, `failed_hypotheses=[]`),
  re-confirmed post-update (exit 0, `failed_checks=[]`, 17/17 checks).
- Audit status: `PENDING_INDEPENDENT_AUDIT` / `accepted_as_evidence=false`. This pack satisfies
  **neither** half of factory-wide requirement 4 for `50217553813` or `50223369084`.

## 1. Orchestration / validation failure diagnosed

Source: unauthenticated public GitHub REST captures under
`results/evaluation/orchestration/50223369084_github_api/` (manifest pins sha256/bytes for all
45 files; `MANIFEST.json` also records every capture limitation).

- Run `50217553813` (`Core evaluation dirV68 repair0`, attempt 1, head
  `dad1de9112b1cf232dc7197dce2023bd270eb02e`) concluded **failure**.
- Team job `154876976627`: **failure** (2763 s). The **only** failing step is
  `Run lane cycle` (2705 s, exit code 78; annotations `Process completed with exit code 78.`,
  `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3038`,
  `Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.`).
  `Validate active MVP producer state` and `Enforce lane write scope` were **skipped**;
  `Clean generated junk` and `Persist team snapshot` **succeeded**, pushing snapshot
  `2dd60162` to `cycle/core/evaluation/50217553813/team` (+`-attempt-1`).
- `audit` job `154895906414`: **skipped**. `integrate` job `154895907154`: **skipped**.
  `resilience` job `154895905006`: **success** — dispatched this resume
  (`resume_from_run_id=50217553813`, `repair_round=0`).
- No `cycle/core/evaluation/50217553813/audit` ref exists; no
  `results/audit/evaluation/CYCLE_50217553813_GATE.json` exists.

**Diagnosis: `WORK_QUANTUM_EXPIRED_EXIT_78`** at the 2700 s quantum, confidence
**`API_AND_ANNOTATION_PROVEN`**. The workflow's own warnings state the quantum expiry explicitly.
Agent-internal log bytes are **not** retrievable unauthenticated: job/run logs endpoints returned
HTTP `403 Must have admin rights to Repository.` (captured under the manifest's
`capture_limitations`), so the internal runtime trace is a stated limitation, not a claim.
Not audit-leg failure (exit 1), not write-scope failure (exit 3), not MVP-state validation
failure (exit 69), not zero-delta repair (rc 67).

### Cross-lane control sweep (work-quantum class distinct from audit-leg class)

`work_quantum_control_sweep.json` — the 12 most recent completed core-lane runs in the public
API listing at capture time, including `50217553813`. This is a **sample, not a complete census**.

| run | lane | team | audit | failure class | team s |
|---|---|---|---|---|---|
| 50217791825 | product | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2800 |
| 50217553813 | evaluation | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2763 |
| 50215773229 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 797 |
| 50214784018 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1183 |
| 50213336481 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 985 |
| 50213053153 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 697 |
| 50209752502 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1526 |
| 50207346275 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 914 |
| 50206893193 | evaluation | failure | skipped | WORK_QUANTUM_EXPIRED_EXIT_78 | 2765 |
| 50203914755 | product | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 1375 |
| 50201474292 | evaluation | success | failure | AUDIT_LEG_FAILURE_EXIT_1 | 2240 |
| 50200808488 | evaluation | failure | skipped | LANE_WRITE_SCOPE_VIOLATION_EXIT_3 | 269 |

**Class counts:** `WORK_QUANTUM_EXPIRED_EXIT_78`: 3
(`50217791825, 50217553813, 50206893193`, both lanes); `AUDIT_LEG_FAILURE_EXIT_1`:
8 (54–124 s, team green);
`LANE_WRITE_SCOPE_VIOLATION_EXIT_3`: 1.
The work-quantum failure of `50217553813` belongs to the same class as product run `50217791825`
(2800 s) and evaluation run `50206893193` (2765 s), and is distinct from the audit-leg class the
predecessor pack diagnosed.

Not a product defect, not a benchmark defect, not a human-gate problem, not an
evaluation-lane defect.

## 2. Snapshot deliverable verified from committed bytes

`results/evaluation/operational_resume_50217553813/verification_50223369084.json` (pre-update) and
`verification_post_update_50223369084.json` (post-update), both exit 0.

- HEAD is the snapshot; state twins `state/evaluation.json` and
  `evaluation/state/evaluation.json` **byte-identical**.
- `evidence_refs_n == len(evidence_refs)`: **859 at freeze -> 887 after this run's additive
  folds** (+28 refs); **0 duplicates**; **0 missing**; all 35 freeze
  `pinned_inputs` sha256s match (pre-update; post-update every pin except the two sanctioned
  state twins, which are recorded before/after as EXPECTED-TO-CHANGE).
- Workflow MVP-state validation condition holds on the snapshot even though the step was
  skipped: `direction_version == 68` and `cycle_status == COMPLETE` (not INITIALIZED).
- `state_integrity_gate` -> `ALL_CHECKS_PASS` (11/11), pre-update and post-update.
- `nested_evidence_refs_guard` -> **6 unresolved / 0 top-level**, identical to baseline and
  unchanged by this run (all 6 are the long-disclosed 50174415589 pack files). The post-update
  guard is a real non-vacuous check: it fired on the first post-update run when two late
  deliverables did not yet exist (8 unresolved) and returned to 6/0 once they existed.
- v68 item-(1) correction note
  `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` present, referenced
  in `evidence_refs`, sha256 `b10eeb3a…5dc48d` — **preserved, not re-derived**.
- Accepted gate `results/audit/evaluation/CYCLE_40258497460_GATE.json` still
  `gate=PASS`, `safe_to_integrate=true`, sha256 unchanged.
- Predecessor pack (`50217553813` resuming 50214784018) records all verify:
  pre-update, post-update and summary verdicts are `SNAPSHOT_50214784018_VERIFIED_AUDIT_READY`;
  its AUDIT_READY report exists; its frozen pins hold.
- **Predecessor summary point-in-time self-hash staleness (disclosed, not edited).** The
  predecessor `summary_50217553813.json` was generated at `2026-12-18T04:13:08Z`; the final
  post-update verification (`04:15:41Z`) and post-update gate record (`04:15:28Z`) were
  regenerated afterwards when late refs were folded in, and the cycle was then killed by the
  2700 s quantum at `04:15:48Z` before the summary was rebuilt. Consequently two self-hash
  fields in that summary are stale: `.post_update.sha256` (claimed `daf6cc03…`, actual
  `f52d3adc…`) and `.state.post_update_gate_sha256` (claimed `dc7309b4…`, actual `1e035836…`);
  `.pre_update.sha256` matches. The underlying records verify and the summary is preserved
  unedited as a historical point-in-time record. This pack's own summary is generated after its
  final records and its claimed hashes match actual bytes.
- Scope: vs snapshot head `2dd60162` the **only** tracked changes are the two state twins; all
  other additions are new evaluation-namespaced files.
- `accepted_run_id` stays `40258497460`; `accepted_as_evidence=false`;
  `audit_status=PENDING_INDEPENDENT_AUDIT`; `continue_recommended=false`; **all posture flags
  false**; no serve verdict.

## 3. Test reuse — and preserved negatives

`results/evaluation/orchestration/50223369084_reused_tests_multiling_prov.json`.
Runner: `evaluation/no_pytest_runner.py` — **pytest is absent in this image** (standing
disclosure; the shim is an UPPER BOUND and counts unsupported constructs as NOT-RUN, never
passed). No benchmark/falsifier/D2 probe/174k rerun. The capture step used read-only public
GitHub REST metadata calls only; the verification/test instruments make zero network calls.

- **Multilingual / provenance / boilerplate suites (executed unchanged): 43 pass, 1 fail,
  4 unsupported.** Per-file outcome tuples match predecessor run `50217553813` **exactly**,
  including the standing pre-existing `tests/evaluation/test_mount_provenance_gate.py`
  (8 pass / 1 fail / 4 unsupported), which has reproduced identically since run `48875118218`.
- **Disclosure-clobber restore proven:** `test_disclosure_provenance_crosscheck.py` writes over
  `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` as a side effect;
  it was restored to its committed bytes (`07dff416…fbd3ca0`,
  `restored_to_committed_bytes=true`) and the live re-exec was re-homed to
  `50223369084_local_reexec.json` per F-3B append-only.
- **Operational-resume contract suites: 43 pass, 4 fail.** The new contract file
  `tests/evaluation/test_operational_resume_50223369084.py` passes **13/13**. The four failures are
  **PRE-EXISTING at snapshot head `2dd60162`**, proven executably:

  `preexisting_state_test_failures_50223369084.json` -> `PRE_EXISTING_FAILURES_CONFIRMED`,
  arm A (current worktree) 30 passed / 4 failed, arm B (throwaway `git worktree --detach` of
  `2dd60162`) 30 passed / 4 failed, **regressions introduced by this cycle: none**, exit 0.
  Instrument adapted from `run_preexisting_state_test_check_50217553813.py`.

  | failing test | class |
  |---|---|
  | `test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity` | stale hardcoded run-identity block (`github_run == 50206893193`) left behind by later state advances |
  | `test_operational_resume_50206893193.py::test_state_is_stamped_for_this_run_and_refs_resolve` | run-bound stamp assertion of a historical pack; cannot hold after later sanctioned advances |
  | `test_operational_resume_50214784018.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `6f3c922d` predates committed packs |
  | `test_operational_resume_50217553813.py::test_no_snapshot_claim_artifact_mutated_in_tracked_tree` | historical-fixture staleness: diff baseline `13ba6735` predates its own commit `2dd60162` |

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

Operational-verification pack for the persisted producer snapshot of run `50217553813`. It
diagnoses the work-quantum orchestration failure from captured API/annotation metadata,
publishes a cross-lane control sweep, verifies the snapshot deliverable from committed bytes,
truthfully discloses the predecessor summary's point-in-time self-hash staleness without editing
it, reuses the committed multilingual/provenance suites, and makes the snapshot audit-ready.

It is **NOT** new benchmark evidence; it scores **no** frozen bar; it issues **no** serve
verdict; it does **not** re-run any falsifier/probe/174k benchmark; it does **not** claim
agent-internal log bytes were retrieved; it does **not** claim the control sweep is a complete
census; and it **never** satisfies requirement 4.

## 6. Control-plane gaps recorded (never edited from this lane)

No `.github/**` file was modified; `git diff` against the snapshot head shows only the two state
twins.

1. **Work-quantum expiry recurs across both lanes.** In a 12-run sample, 3 team jobs died at
   `Run lane cycle` with rc 78 / `LEX_WORK_QUANTUM_EXPIRED` at 2700 s (evaluation and product),
   8 audit jobs failed at `Independent audit` and 1 failed write scope. Unauthenticated logs
   remain HTTP 403; the exact agent-internal trace is unavailable. Suggested owner action:
   persist the failing command's stderr/quantum checkpoint as an artifact so resumes are
   diagnosable without public-log rights.
2. **Stale durable state guard and run-bound contract fixtures.** The four pre-existing contract
   failures above; because the state guard fails at its identity assertion, its later assertions
   do not execute. Repair belongs to the cycle that owns the state advance.
3. **Predecessor summary self-hash staleness after a quantum kill.** The producer was killed
   between regenerating post-update records and rebuilding the summary. This pack's pattern
   (final state update -> final post-update verification -> write-scope/report/summary) avoids
   the gap; the historical summary is preserved unedited and disclosed.

## 7. Reproduction

```bash
cd <repo>
# frozen pre-update verification
python3 evaluation/operational_resume_50223369084.py \
  --out results/evaluation/operational_resume_50217553813/verification_50223369084.json
# reused suites (pytest absent) and pre-existing-failure proof
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_reused_multiling_prov_tests_50223369084.py
# state update (idempotent, two passes for late refs) and post-update verification
python3 evaluation/state_update_50223369084.py
python3 evaluation/operational_resume_50223369084_post_update.py \
  --out results/evaluation/operational_resume_50217553813/verification_post_update_50223369084.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_preexisting_state_test_check_50223369084.py
# final gates
python3 evaluation/state_integrity_gate.py --run-id 50223369084 \
  --out results/evaluation/operational_resume_50217553813/state_integrity_gate_50223369084_final.json
```

## 8. Artifact index

| artifact | purpose |
|---|---|
| `evaluation/OPERATIONAL_RESUME_50223369084_HYPOTHESIS_V1.json` | freeze-first hypotheses H1–H4 + success rule |
| `evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_V1.json` | pins (35 inputs), frozen before execution |
| `evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_AMENDMENT_V1.json` | append-only booleans; pins post-freeze instruments |
| `evaluation/OPERATIONAL_RESUME_50223369084_FREEZE_AMENDMENT_V2.json` | state-twin expected-to-change rule; pins state-update + post-update + pre-existing instruments |
| `evaluation/operational_resume_50223369084.py` | frozen pre-update verification instrument |
| `evaluation/operational_resume_50223369084_post_update.py` | post-update verification (separately pinned) |
| `evaluation/state_update_50223369084.py` | additive, idempotent twin state update |
| `evaluation/run_reused_multiling_prov_tests_50223369084.py` | reused-suite runner + disclosure restore |
| `evaluation/run_preexisting_state_test_check_50223369084.py` | arm-A / arm-B pre-existing-failure proof |
| `tests/evaluation/test_operational_resume_50223369084.py` | this run's contract tests (13/13) |
| `results/evaluation/orchestration/50223369084_github_api/` | 45 API captures + manifest + work-quantum control sweep |
| `results/evaluation/orchestration/50223369084_reused_tests_multiling_prov.json` | reuse record |
| `results/evaluation/operational_resume_50217553813/` | verification, gates, nested-refs, pre-existing proof, summary, write scope |
| `reports/evaluation/OPERATIONAL_RESUME_50217553813_AUDIT_READY.md` | this report |
