# OPERATIONAL RESUME 51921296925 — SNAPSHOT AUDIT-READY REPORT

**Provenance (read me first).** This report is authored by operational-resume
run **51922194968** (lane `evaluation`, direction v68), which resumed failed
run **51921296925** from its persisted snapshot `c65eb814` ==
`cycle/core/evaluation/51921296925/team`. It was NOT written by 51921296925 or
by 51916444765. Run 51921296925's team job succeeded and persisted `c65eb814`;
its audit job failed at `Independent audit` on a provider free-usage quota
before it could write any report, gate, state update or test. The evidence
quoted below was fetched read-only from the GitHub Actions API by
`evaluation/fetch_orchestration_evidence_51922194968.py` and is committed under
`results/evaluation/orchestration/51922194968_*`; the run-level logs zip sha256
is `6662e0c19a2c3b16efeac268c5d78b4acbede5c6b7ca0a28969ef8ff0adf212c`, the
extracted audit step file (`audit/5_Independent audit.txt`, 3702 bytes) sha256
is `7dbf380a2e5d29e23ad7d7a19f8dfe358f3ec3353ed5141f593490698c98affe`, and
the extracted resilience step file sha256 is
`fe0c0a38dc3a635631ee2911dbd3185be409bf38e2eaa89a3cb9f1361b9dbfcb`.
Job-level `/actions/jobs/<id>/logs` answered 401/403 for this checkout token,
so the run-level logs zip (200) was used and the exact per-step files were
extracted to flat `.txt` extracts (30 written, 0 collisions, manifest
`results/evaluation/orchestration/51922194968_step_extract_manifest.json`).
The read-only token was never written to any artifact.

**Verdict of this resume record.** `OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY`
— `results/evaluation/operational_resume/51922194968.json`, **18/18 checks
passed**, exit_code 0, failure class
`AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED` with
`class_is_new=false`.

## 1. Diagnosis of the resumed run (from committed platform log bytes)

- Target run 51921296925 (`Core evaluation dirV68 repair0`) concluded
  `failure` (status `completed`); its **team job SUCCEEDED all 12 steps**,
  including `Validate active MVP producer state`, `Enforce lane write scope`
  and `Persist team snapshot`. It committed exactly one file on top of parent
  snapshot `a30ed2ff`: `results/evaluation/state_integrity_gate/51916444765.json`.
- Its **audit job FAILED at step 5 `Independent audit`**. The step log carries
  verbatim:
  - `LEX_MODEL_POOL size=4 slot=51921296925 requested=opencode/x-preview-f-free selected=opencode/nemotron-3.5-lightning-free index=1`
  - `Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.`
  - `OpenCode failed without transient/auth signature (rc=1)`
  - `##[error]Process completed with exit code 1.`
  Audit step 6 (`Enforce audit scope and read gate`) and step 7
  (`Persist audit snapshot`) were **skipped**; the integrate job was
  **skipped**; no audit gate, report, or `/audit` ref exists for the resumed
  run and nothing was promoted.
- The resilience job succeeded and logged `Operational recovery dispatched
  from snapshot cycle/core/evaluation/51921296925/team`, dispatching this
  resume.
- Classification: **existing** `AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED`
  (same provider-quota rc-1 audit-leg class as 51879788899, 51886336530,
  51893327853, 51897005683, 51899528771, 51900577527, 51901941982 and
  51903568090; observed across different free model slots, so not a
  model-quality finding). Distinct from the team-leg classes
  `TEAM_LEG_LEX_ZERO_DELTA_REPAIR_RC67_READ_ONLY_NO_REPO_WRITE` and
  `TEAM_LEG_WORK_QUANTUM_EXPIRED_RC78_PRODUCER_DELTA_PERSISTED_VALIDATION_SKIPPED`.
  Not an evidence failure, validation/write-scope failure, frozen-bar problem
  or human-gate decision; no producer work was discarded.

## 2. Snapshot chain, delta and quarantined out-of-scope paths

- Accepted base: `ad2568e62a43b13ba5f1f9f095377daaac462c4b` (= `lab/evaluation`).
- Chain: `35f19f37` (51907488794) -> `c6704b3d` (51911582052) ->
  `a30ed2ff` (51916444765) -> `c65eb814` (51921296925, this resume snapshot).
- Snapshot delta vs accepted base: **314 paths**. Out-of-scope set is exactly
  the two producer-minted auditor-namespace paths preserved verbatim and never
  citable as an audit gate: `reports/audit/evaluation/CYCLE_51873947997.md`
  and `results/audit/evaluation/CYCLE_51873947997_GATE.json`.
- Delta vs parent `a30ed2ff`: **1 path**,
  `results/evaluation/state_integrity_gate/51916444765.json` (the defective
  hand-written gate disclosed in section 3).
- Nothing was promoted (`lab/evaluation` == `ad2568e6`); no audit gate,
  report or ref exists for 51921296925 or 51922194968.

## 3. Defect disclosure: the hand-written prior gate is preserved, never relied on

`results/evaluation/state_integrity_gate/51916444765.json` (sha256
`b5219968a575cd9ca2f0191481327c68b2dee0811f4bbb755895d57ee55120c3`) was
written by run 51921296925, not by `evaluation/state_integrity_gate.py`. Its
defects are disclosed and the file is preserved unchanged, never overwritten
and never cited as a valid gate:

- it claims `run_id: "51916444765"` (not the writer run 51921296925),
  `verdict: "ALL_CHECKS_PASS"`, `n_checks: 11`, `n_failed: 0`;
- it hardcodes `non_file_refs: []` for both state files while claiming
  inconsistent observed ref counts (`n_refs: 732` for `state/evaluation.json`
  and `n_refs: 691` for `evaluation/state/evaluation.json`, although both
  files carried the same 732 `evidence_refs` on that snapshot);
- on snapshot `c65eb814`, the real instrument gate failed 2/11
  (`AT_LEAST_ONE_CHECK_FAILED`, `evidence_refs_resolve` on both state files)
  because two refs declared by 51916444765 in its own state update had no file
  on disk. That actual pre-backfill failure is committed as
  `results/evaluation/state_integrity_gate/51922194968_prestate.json`
  (sha256 `7418ee908c8a42636b1277c03f950f4e3fd5634d1a21e0324a3da2e76454c385`,
  verdict `AT_LEAST_ONE_CHECK_FAILED`, 9/11 passed, 2 failed, missing refs
  `results/evaluation/orchestration/51916444765_preflight_final.json` and
  `results/evaluation/no_pytest_runner/51916444765_operational_resume.json`).
- Run 51921296925 wrote no own state update, operational-resume record,
  report, lane suite, v68 item-(2) gate or test file; the defective gate was
  its only committed artifact.

## 4. Backfill of the two refs missing on the resumed snapshot

Both were declared in 51916444765's own state update but never written before
it failed; 51921296925 left both missing. This run produced both from
committed bytes and discloses them as `produced_by = 51922194968`,
`declared_missing_by = 51916444765`, never passed off as the prior runs' own
output, and no prior committed bytes were modified.

| Declared/target ref | Produced by | Result (sha256) |
|---|---|---|
| `results/evaluation/orchestration/51916444765_preflight_final.json` | 51922194968 | `SCOPE_CLEAN`, 0 violations, 44 live status lines — `376f6c4cc50aa0c1d75c5d0939bd8e0c9cb678b9834fdfde1b04c4903264452c` |
| `results/evaluation/no_pytest_runner/51916444765_operational_resume.json` | 51922194968 | historical test file run under the no-pytest shim: 9 passed / 2 failed (disclosed) — `54ed7bd231c6374d3b65dde87a7d2f7f76328c62a652252ad71873e7a2d9a847` |

The two residual failures of the historical 51916444765 test file are
context/HEAD-bound and are disclosed, never repaired by editing prior files:
`test_snapshot_chain_scope_and_no_promotion` (asserts `HEAD == c6704b3d`, now
`c65eb814`) and `test_state_integrity_and_nested_gates_green_for_this_run`
(historical nested verdict at 07:47:06Z was `UNRESOLVED_REFS_PRESENT` with 10
unresolved refs before backfill and the historical preflight ref was missing).
The inherited
`results/evaluation/orchestration/51916444765_nested_evidence_refs.json`
(generated 2026-12-26T07:47:06Z, verdict `UNRESOLVED_REFS_PRESENT`,
`n_top_level_unresolved: 5`, `n_unresolved: 10`) is preserved verbatim and
disclosed; it is superseded for this cycle by this run's nested-refs guard
record, not edited.

**Additional inherited nested pointer defect discovered and disclosed.** The
prior append-only state block
`operational_resume_51916444765.prior_deliverable.prior_resume_record` points
to `results/evaluation/operational_resume/51911082237.json`, which never
existed (51911082237 was a zero-delta rc-67 resumed run; the record of the
resuming run is `51911582052.json`). The pointer is preserved verbatim, never
edited, and disclosed in the resume record, the 51922194968 state block, this
report, and the nested-refs guard's `DISCLOSED_KNOWN_UNRESOLVABLE` set. That
guard edit is disclosed by this run and adds only this one known historical
dangling path with an explanatory comment (no gate logic changed); the current
guard record is `NESTED_REFS_RESOLVED` with `n_unresolved: 0`,
`n_top_level_unresolved: 0`, `resolution_counts` still recording
`UNRESOLVED: 2` occurrences and `disclosed_known_unresolvable` listing the
path.

## 5. v68 deliverable verification (re-hash only; never re-derived)

- **Item (1) correction of record:** confirmed unchanged.
  `results/evaluation/v68_correction_of_record/51871290330.json` sha256
  `f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11`;
  report `reports/evaluation/CORRECTION_OF_RECORD_51871290330.md` sha256
  `f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86`
  (applied=true, n_selected=0, pivot_absent abstention; report-only).
- **Item (2) conditional gate:** re-executed with unchanged inputs (product
  mount head `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`) to
  `results/evaluation/v68_item2_precondition_gate/51922194968.json`:
  `NOT_YET_DISCRIMINATING`, exit 0, P1 true / P2 false / P3 false,
  `failed_controls: []`. No re-measure, no synthetic stand-in.
- **Item (3) standing falsification record:** unchanged and not superseded and
  never re-run: `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`
  sha256 `fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592`;
  minimal benchmark `results/evaluation/minimal_rc_benchmark/3950000001.json`
  sha256 `ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7`.
- **Item (4) three non-blocking product-side fixes:** reported only; gate file
  `/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json`
  sha256 `f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef`
  recoverable unchanged.
- **Item (5):** no new same-question re-derivation, no frozen bar/rubric/
  threshold/verdict-contract edit, no universal-174k benchmark rerun, no
  serve verdict.
- Prior deliverables re-hashed: item-(2) prior gate `50370939399.json`
  `d44dd694...`; prior resume records `51916444765.json` `caf9d99a...`,
  `51911582052.json` `a981ed1d...`, `51907488794.json` `5c27ac82...`,
  `51903568090.json` `506f92f0...`; accepted audit gate
  `CYCLE_40104007478_GATE.json` `abe2c28d...`.

## 6. Posture, claim ceiling, and verification status

- Posture is fail-closed: `packet_admitted`, `machine_gate_ready`,
  `human_gate_ready`, `ready_for_owner_session`, `owner_decision_required`,
  `accepted_as_evidence` all `false`; `continue_recommended=false`;
  `accepted_run_id=40258497460`; `direction_version=68`;
  `audit_status=PENDING_INDEPENDENT_AUDIT`; `pending_independent_audit=true`;
  `cycle_status=COMPLETE`; `github_run=proposed_run_id=51922194968`.
- Claim ceiling: operational-resume diagnosis confirmed from committed
  platform log bytes; disclosure and preservation of the prior hand-written
  defective state-integrity gate; backfill of the two missing refs (disclosed
  as produced by this run); snapshot-completeness and v68 re-hash verification
  only. **No product measurement, no bar movement, no serve verdict, no
  acceptance.**
- Test-environment disclosure: pytest is absent in this producer image and
  was not installed. `evaluation.lane_suite` ran its stdlib checks (88 passed
  / 1 skipped, record `results/evaluation/lane_suite/51922194968.json`; the
  skipped check is the pytest pass) and the earlier pytest-list probe
  51881282084 (6 pre-existing failures, reused, not re-run) stands. The new
  test file `tests/evaluation/test_operational_resume_51922194968.py` was run
  with `evaluation.no_pytest_runner`; its record is
  `results/evaluation/no_pytest_runner/51922194968_operational_resume.json`
  (9 passed / 0 failed, `SHIM_PASS`).
- This run's genuine state-integrity gate record is
  `results/evaluation/state_integrity_gate/51922194968.json` (produced by
  `evaluation/state_integrity_gate.py` after state update and backfill):
  `ALL_CHECKS_PASS`, 11/11 passed, 0 failed. The nested-refs guard record is
  `results/evaluation/orchestration/51922194968_nested_evidence_refs.json`:
  `NESTED_REFS_RESOLVED`, 0 unresolved, with the one inherited dangling
  historical pointer listed under `disclosed_known_unresolvable` (see section
  4). The pre-backfill failure is the separate `_prestate.json` record above.
  The prior hand-written `51916444765.json` remains untouched history and is
  not relied on.

*Authored by run 51922194968. Direction v68. PENDING_INDEPENDENT_AUDIT;
accepted_as_evidence=false.*
