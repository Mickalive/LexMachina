# Operational resume of run 53238252598 — run 53239032157 (direction v68)

Status: **AUDIT_READY_PENDING_INDEPENDENT_AUDIT**. No independent audit verdict exists
for run 53238252598, for its two predecessors in the chain, or for this run.

## 1. What was resumed

Persisted producer snapshot `12c33cf5` (`evaluation cycle 53238252598 repair 0`) on
`cycle/core/evaluation/53238252598/team`, checked out by the workflow's
`resume_from_run_id=53238252598` path as branch `operational-resume`.

Chain in this snapshot, all four runs read from the public GitHub run/jobs JSON this run
(`results/evaluation/orchestration/53239032157_jobs.json`; job **logs** need a `GH_TOKEN`
and were **not** read, so every mechanism below is labelled inference from job metadata —
no log line is quoted anywhere):

| run | team | audit | verdict issued |
|---|---|---|---|
| 53235743682 | success | **failure** at step 5 `Independent audit`, 58.0 s, steps 6–7 skipped | none |
| 53237355821 (resume of 53235743682) | success | **failure** at step 5 `Independent audit`, 54.0 s | none |
| 53238252598 (resume of 53237355821) | **failure** at step 9 `Enforce lane write scope` | **skipped** (zero steps; gated on `needs.team.result == success`) | none |
| 53239032157 (resume of 53238252598) | this run | pending | pending |

## 2. Diagnosis of the orchestration/validation failure

**Class: `WRITE_SCOPE_ENFORCEMENT_FAILED_EXIT_3` on run 53238252598.**

Steps 1–8 of its team job succeeded, including `Run lane cycle` **and**
`Validate active MVP producer state`; step 9 `Enforce lane write scope` failed; step 10
`Persist team snapshot` is guarded by `if: always()` and therefore still committed and
force-pushed the snapshot — which is exactly why durable work survived and could be
resumed. `integrate` was skipped. Consequence: **no `/audit` ref and no gate file exist
for 53238252598**, so the chain produced three consecutive runs with zero verdicts.

**Root cause (two out-of-scope writes, neither on the accepted base, neither authored by
the independent auditor):**

- `reports/audit/evaluation/CYCLE_53238252598.md` — sha256 `79c864cd75572481f37fe355fd09e1113c2c22d35c4ce7cdcc5eb8928aabbdad`
- `results/audit/evaluation/CYCLE_53238252598_GATE.json` — sha256 `9a61f8618e2cbe5fba4dc3dca6be3e853e27097888ae3f810b16ab737f3d3475`

`reports/audit/<lane>/` and `results/audit/<lane>/` are the **independent auditor**
namespace (the audit job may write only those two patterns, from the audit-job checkout).
The producer predicate allows only `evaluation/*`, `tests/evaluation/*`,
`results/evaluation/*`, `reports/evaluation/*`, `state/evaluation.json`,
`data/evaluation/*`, so both paths appear in `git status --porcelain -uall` as additions
and the step exits 3. The benchmark report itself was **not** the cause: the previously
root-caused `DEFAULT_REPORT_DIR` defect in `evaluation/minimal_ca_falsify_benchmark.py`
is already fixed and this run's report landed in-scope at
`reports/evaluation/RETRIEVAL_CA_BENCHMARK_53238252598.md`.

**The embedded gate is not an audit verdict.** `CYCLE_53238252598_GATE.json` asserts
`gate=PASS, safe_to_integrate=true`, but it was authored by `lex-evaluation-team` in
producer commit `12c33cf5` and its audit job never ran. Under the standing rule already
recorded in `state/evaluation.json` for run 40182692670 (producer-authored audit-like
gate → findings may be reproducible, **gate status is not adopted**), this run does not
adopt it. Both files are relocated verbatim for provenance, explicitly marked as
*not* an independent audit report or gate.

**Secondary finding, disclosed not edited:** `results/evaluation/minimal_ca_falsify_benchmark/53235743682.json`
carries `generated_at_utc 2027-01-02T02:46:46Z`, outside run 53235743682's own team-job
window (02:27:04–02:40:58) and inside run 53237355821's window (02:42:34–02:50:12): the
measurement was produced by the resume run but stamped with the resumed run's id. That
breaks the binding naming convention (a file named for run X holds run X's measurement).
Disposition: **disclosed, not edited** — the file is not accepted evidence, is not
overwritten, moved or deleted, and no claim is withdrawn; the self-consistent artifacts of
the chain are the run-53238252598 pair, which this run reproduces (below).

## 3. Repair performed (append-only, nothing deleted)

- **Relocation, not deletion** (`RELOCATION_RECORD.json`, bytes identical, both
  `bytes_identical: true`): both files moved to
  `results/evaluation/audit_namespace_recovery_53239032157/`.
  After the move, `git diff --name-only origin/lab/evaluation HEAD -- reports/audit results/audit`
  is **empty**, i.e. the auditor namespace again matches the accepted base exactly.
  Committed as agent-authored commit `69484b78` (precedent: accepted commit `c8311a21`
  did the same for run 40153908549) — the relocation must be committed because an
  *uncommitted* rename/deletion of an auditor-namespace path is precisely the line the
  write-scope predicate flags.
- **State integrity repair:** at snapshot head `state/evaluation.json` carried
  `evidence_refs_n = 439` against `len(evidence_refs) = 445`, which failed
  `tests/evaluation/test_minimal_retrieval_ca_benchmark.py::test_state_evidence_refs_resolve_and_count_matches`
  (a stale counter introduced by run 53235743682). Repaired by recomputing the counter
  from the list after appending this run's refs; **no ref removed, all refs resolve**.
- **Write scope verified:** the exact workflow predicate re-executed at the end of the
  cycle returns `SCOPE_CLEAN` (record:
  `results/evaluation/operational_resume_53239032157/write_scope_check.json`).

## 4. Deliverable verification (the lane deliverable is intact and reproducible)

The resumed deliverable is the FAST-MVP minimal retrieval/counter-authority falsification
benchmark. Nothing in it was rewritten.

- Working tree vs snapshot commit `12c33cf5`: all three deliverable files byte-identical
  (`53238252598.json`, its engine record, `RETRIEVAL_CA_BENCHMARK_53238252598.md`).
- Frozen pins re-hashed **this run**: `RULES_LABEL.json` `4457e971…`, hypothesis
  `d1135f9f…`, freeze record `431aa87b…` — all match the committed record.
- Report↔record claim cross-check: verdict, gate counts (18/11/4), all four failed-gate
  names, product mount head `dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f`, hypothesis and
  freeze digests all present and consistent.
- **Operational replay (verification only, not a new claim):**
  `PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 -m evaluation.minimal_ca_falsify_benchmark --run-id 53239032157 --product-mount /tmp/lex_accepted/product --out-dir /tmp/opencode/replay53239032157 --report-dir /tmp/opencode/replay53239032157`
  → exit 1, `PRODUCT_FALSIFIED`, `input_drift=[]`, `run_valid=true`, **44/44 wrapper
  fields and 37/37 engine fields identical** to the committed record after dropping only
  volatile fields (`run_id`, `generated_at_utc`, `engine_record_path`).
  Machine record: `results/evaluation/operational_resume_53239032157/snapshot_verification.json`.

Measurement of record is unchanged: `PRODUCT_FALSIFIED` on packet-of-record
`39319405429` — 3 questions, 18 gates, 11 passed, 4 failed
(`mf::concept_coverage::…::de-kapitalverletzung`,
`mf::counter_authority_surface::…::{de-kapitalverletzung, fr-bail-entretien,
it-responsabilita-medica}`), non-vacuity battery 4/4 holds.

## 5. Reuse of accepted multilingual/provenance tests

`evaluation/run_reused_multiling_prov_tests_53239032157.py` runs the lane's already
committed suites unchanged under `evaluation.no_pytest_runner` (pytest is **absent** in
this image; shim counts are an UPPER BOUND and `UNSUPPORTED` is counted NOT-RUN, never
passed). The F-3B clobber guard restored
`results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` to its
committed bytes (`07dff416…` before and after) and re-homed the re-execution under this
run id. No test, freeze, bar, rubric or threshold was edited, and no benchmark was
re-run by the reuse runner.

Final reuse totals for run 53239032157: **107 passed / 4 failed / 6 unsupported /
0 skipped**. Three of the four failing test files are the same three the prior
reuse run 50370939399 already recorded (`test_mount_provenance_gate.py`,
`test_multilingual_counter_probe_validity.py`, `test_v68_item2_precondition_gate.py`);
the fourth is the mount pin drift disclosed in §5B below.

## 5A. Two-arm control: which state-test failures are pre-existing (and what this run fixed)

Executing the state family surfaced failures, so they were proven rather than
narrated, using the **same two-arm protocol** already used by runs 47787786042 and
47970439399 (`evaluation/run_preexisting_state_test_check_53239032157.py`, record
`results/evaluation/orchestration/53239032157_preexisting_state_test_failures.json`):

- **ARM_A** — current producer worktree (this cycle's state edits present).
- **ARM_B** — throwaway `git worktree --detach` of HEAD at cycle start `69484b78`,
  whose `state/evaluation.json` is byte-identical to the resumed snapshot (this run's
  state edits are uncommitted), same `PYTHONPATH`.
- Runner substitution, recorded and not silent: the prior runs of this protocol used
  `python -m pytest -q`; **pytest is absent in this image**, so both arms drive
  `python -m evaluation.no_pytest_runner`. Arms, targets, freeze-head control and the
  verdict rule are unchanged; counts are an upper bound and shim-`UNSUPPORTED` cases
  are NOT-RUN, never passed.

| target | ARM_A (now) | ARM_B (freeze head) | verdict |
|---|---|---|---|
| `test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity` | FAIL | FAIL | **pre-existing** — stale pins `accepted_run_id == 40159747851` and `github_run == "40258497460"`; state carries `40258497460` (both halves: gate `CYCLE_40258497460_GATE.json` + accept commit `64208e15`) and an integer `github_run` |
| `test_f3b_record_adjudication.py::test_state_file_no_longer_claims_an_owner_decision_is_required` | FAIL | FAIL | **pre-existing** — asserts `st['summary'][…]` on a state with no `summary` key |
| `test_state_preservation_guard.py::test_evidence_refs_were_never_shrunk_below_the_accepted_base` | **PASS** | FAIL | **fixed by this run** — the snapshot's stale `evidence_refs_n = 439` vs `len = 445` failed at ARM_B and passes after the counter was recomputed from the list |

Verdict: `PRE_EXISTING_FAILURES_CONFIRMED`, `regressions_introduced_by_this_cycle: []`,
`failures_fixed_by_this_cycle: [test_evidence_refs_were_never_shrunk_below_the_accepted_base]`.
Net effect on the state family: **−1 failing test, 0 regressions**. The two remaining
failures are **disclosed, not edited** — neither the stale test pins nor the state
identity fields are touched by this run, because `accepted_run_id` may only advance on
an independently accepted run and editing a guard to match state is not this run's call.
This is the third record in that evidence family, appended (never overwriting
`47787786042` / `47970439399`).

Final state gate, executed at the end of the cycle
(`results/evaluation/orchestration/53239032157_final_state_gate.json`):

- `test_nested_evidence_refs_guard.py` and `test_state_integrity_gate.py`: shim
  `SHIM_PASS` (4 passed / 0 failed), with the honest caveat that their
  `tmp_path`-fixture cases (`test_guard_run_on_real_state`, all `control_*`) are
  `UNSUPPORTED` under the shim — a shim PASS over them is an upper bound, not an
  execution. So the guard's real-state path was **invoked directly** instead of being
  inferred: `nested_evidence_refs_guard.run(...)` returns
  `n_top_level_unresolved = 0` over **467/467** top-level refs (865 ref-shaped values
  counted in total) and its single unresolved value is an **annotated prose token**
  (`$.validation_50370939399.claim_ceiling` → `state/report`), pre-existing at the
  snapshot head and untouched by this run's diff (it appears only as a context line).
  The guard test's own contract accepts exactly that shape (`code == 1` ⇒ each
  unresolved entry carries a `$`-rooted `json_path`), so `test_contract_satisfied: true`.

End-of-cycle lane suite (`results/evaluation/orchestration/53239032157_final_lane_suite.json`):
**40 passed / 2 failed / 12 unsupported / 1 skipped** — and the only two failures are
exactly the pre-existing stale-pin pair proven in the table above, while the FAST-MVP
contract suite `test_minimal_retrieval_ca_benchmark.py` (which re-checks the state
`evidence_refs` count and resolution, the frozen benchmark record and its pins) is
**21/0**.

## 5B. Mount pin drift on the frozen item-(2) instrument (disclosed, not edited)

The reuse run surfaced one **new** failure class, and it is external to this lane:
`tests/evaluation/test_v68_item2_precondition_gate_50370939399.py::
test_hypothesis_pins_resolve_on_the_mount_if_present` expects the frozen pre-freeze
pin `state/product.json = 31100e10…` at mount HEAD `fe3e1030…`, while the accepted
product mount now holds HEAD `dfd1d947…` / `state/product.json = 38c1d704…`
(`results/evaluation/operational_resume_53239032157/mount_pin_drift_disclosure.json`).

- **Not caused by this run:** the same mismatch is already recorded as
  `verdict = INTEGRITY_FAILURE` with `check #15 match=false (31100e10… vs 38c1d704…)`
  in `results/evaluation/v68_item2_precondition_gate/53235743682.json`, generated
  **2027-01-02T02:34:20Z** — about 39 minutes *before* this run's first action
  (03:13:03Z). The mount is an external workflow input; the test file, the frozen
  hypothesis and the freeze record are unmodified in this run's diff.
- **Suite evidence:** the identical file **passed 11/0** in the prior reuse run
  50370939399 (mount still at the pinned content) and **fails 10/1** now.
- **Disposal:** disclosed, not edited. No pin is re-derived, no freeze is re-cut, and
  the item-(2) precondition-gate instrument is **not re-executed as a claim** this run.
  The standing deliverable is unaffected: its frozen pins are repository files (all
  re-hashed identical this run) and its `product_mount_head = dfd1d947…` equals the
  *current* mount with `input_drift = []`.
- Also disclosed while reading that record: the file named
  `…/v68_item2_precondition_gate/53235743682.json` carries internal
  `run_id = 50370939399` (the instrument is frozen to run 50370939399). Left exactly
  as committed — correcting it would overwrite a claim-bearing artifact.

## 6. What this run deliberately does NOT do

- No frozen bar, rubric, threshold, predicate, gate or verdict contract is edited; both
  `RULES_LABEL.json` (`4457e971…`) and `RULES_GEOMETRY.json` (`a7452748…`) are untouched.
- No ordered item-(2) re-measure: its precondition is still `NOT_YET_DISCRIMINATING`
  (server/served 3<4 against the frozen 15-member family; packet-of-record counter-vacuous).
  No new item-(2) verdict is issued and no synthetic stand-in is built.
- The standing `PRODUCT_FALSIFIED` benchmark of record is not re-issued as a new claim;
  the re-execution above is an operational replay for verification.
- No obsolete universal-174k benchmark is rerun. No network call is made on any
  claim-bearing path (the only network use was the public GitHub REST read recorded in
  `results/evaluation/orchestration/53239032157_jobs.json`).
- No serve verdict, no packet admission, no posture flag, no owner decision:
  `human_gate_ready=false`, `machine_gate_ready=false`, `packet_admitted=false`,
  `ready_for_owner_session=false`, `owner_decision_required=false`. Both DO-NOT-SERVE
  orders stand.
- `.github/**` is control-plane scope: the write-scope step is diagnosed and recorded,
  never edited.

## 7. Recommendation

`CONTINUE` at direction v68 with `continue_recommended=false` for this same question:
item (1) is discharged, item (2) stays non-discriminating until Core Product lands the
rejection/incumbent leg **and** regenerates the full flagship family with a non-vacuous
3-language counter population (or the Factory Director explicitly re-scopes the family).
This cycle's own disposition is **audit-ready, pending independent audit**; the next
non-product-dependent deliverable would be another operational verification of this same
class and should be recorded as operational, not as evidence.

Machine records: `results/evaluation/operational_resume_53239032157/{resume_diagnosis,snapshot_verification,write_scope_check,state_update_53239032157,mount_pin_drift_disclosure}.json`,
`results/evaluation/audit_namespace_recovery_53239032157/{RELOCATION_RECORD.json,CYCLE_53238252598.md,CYCLE_53238252598_GATE.json}`,
`results/evaluation/orchestration/53239032157_{jobs,reused_tests_multiling_prov,preexisting_state_test_failures,final_state_gate,final_lane_suite,state_integrity,state_ref_check,multiling_prov_pytest_shim,fast_mvp_pytest_shim}.json`,
`evaluation/run_reused_multiling_prov_tests_53239032157.py`,
`evaluation/run_preexisting_state_test_check_53239032157.py`,
`state/evaluation.json` (`operational_resume_53239032157`).
