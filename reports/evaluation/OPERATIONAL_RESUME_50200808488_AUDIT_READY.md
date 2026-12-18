# OPERATIONAL RESUME of run 50200808488 — AUDIT-READY PACK (run 50201474292)

- **Lane:** evaluation · **Direction:** v68 · **Mode:** OPERATIONAL_RESUME (not a new evidence cycle)
- **Resumed snapshot:** run 50200808488, team ref `origin/cycle/core/evaluation/50200808488/team` = `d4ac6b83922f23a96fb9aa1cff50559eaf5bafe8`
- **Verdict of this pack:** `SNAPSHOT_50200808488_VERIFIED_AUDIT_READY` (exit 0; H1/H2/H3 all_pass, 0 failed controls)
- **Audit status of THIS run:** `PENDING_INDEPENDENT_AUDIT` · **accepted_as_evidence:** `false`
- **Freeze:** `evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json` (hypothesis `29ef78d7…`, instrument `7fc85a44…`) written before any claim-bearing execution; one disclosed amendment `evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json`
- **Records:** `results/evaluation/operational_resume_50200808488/verification.json` (+ `verification_replication.json`), `verification_post_update_recheck.json` (re-executed after the state update and after the side-effect restoration in §4), state integrity `…/state_integrity_post_update.json` and `…/state_integrity_gate_post_update.json`, test summary `…/test_execution_summary.json`

---

## 1. Root cause of the 50200808488 orchestration/validation failure (reproducible)

Run 50200808488 concluded `failure`. Public-API captures pinned under
`results/evaluation/orchestration/50201474292_github_api/` show the exact shape:

| job | conclusion | failed / skipped steps |
|---|---|---|
| team (154821413421) | **failure** | step 9 **`Enforce lane write scope`** only |
| audit (154823555465) | skipped | `needs.team.result == success` false |
| integrate | skipped | — |
| resilience | success | dispatched this resume |

Annotations on the team job (the only public diagnostic surface; job logs are HTTP 403
unauthenticated):

- `Process completed with exit code 3.` (line 29)
- `lane crossed protected scope:` (line 25)

**Replay of the control-plane rule** (`origin/main:.github/workflows/core-lane.yml`, step
`Enforce lane write scope`, which iterates `git status --porcelain -uall` and exits 3 on any
path outside `evaluation/*`, `tests/evaluation/*`, `results/evaluation/*`, `reports/evaluation/*`,
`state/evaluation.json`, `data/evaluation/*`) over the file list that the `if: always()`
`Persist team snapshot` step committed in `d4ac6b83` yields **exactly two** offending paths:

1. `reports/audit/evaluation/CYCLE_50200808488.md`
2. `results/audit/evaluation/CYCLE_50200808488_GATE.json`

Both live under the **independent auditor's namespace** (`*/audit/`), which is not in the
evaluation lane's write scope. They were untracked at check time, so the guard saw them in
`git status`, exited 3, and the always()-guarded persist step then published them anyway.

**This is not a benchmark defect, not an audit verdict, and not a model/provider failure.**
The deliverable of the run was produced before the failing step and is intact.

### 1b. Disposition of the two producer-authored audit-namespace files: RETAINED IN PLACE

The checkpoint plan for this run was to *re-home* both files into `results/evaluation/`. That plan
was **not executed, and is withdrawn on evidence**: the guard reads only `git status --porcelain
-uall` (uncommitted state). Both files are *tracked and unmodified* in the resumed snapshot, so
they are invisible to the guard and cannot fail step 9. Deleting or rewriting them would modify
claim-bearing history (AGENTS.md #5/#6) for no operational gain.

Disposition (recorded in `verification.json → H3_preserved_completed_work`):

- action: `RETAINED_IN_PLACE (not deleted, not rewritten, not relocated)`
- status: **PRODUCER-AUTHORED SELF-CHECK PROPOSAL — not an independent audit.** No
  `refs/heads/cycle/core/evaluation/50200808488/audit` ref exists (verified with `git ls-remote`),
  so this file can never satisfy factory-wide requirement 4 for 50200808488.

## 2. The deliverable of 50200808488 is preserved and reproduces from committed bytes

Re-executed the **accepted** entry point `evaluation/benchmark_retrieval_counter_authority.py`
(itself shelling out to `evaluation.frozen_bars.run_bar_gates`) as a scratch reproduction under
`results/evaluation/operational_resume_50200808488/reproduced_benchmark/`:

| field | committed `test_50200808488.json` | reproduced | equal |
|---|---|---|---|
| verdict | `BENCHMARK_VALID_NO_FALSIFICATION` | same | ✅ |
| exit_code / falsification_proven | 0 / true | 0 / true | ✅ |
| leg1 `served_baseline` | 0 `PASS_NO_REGRESSION` | same | ✅ |
| leg2 `geometry_falsification_hostile` | 1 `FAIL_REGRESSION`, regressed `['de-kapitalverletzung','fr-bail-entretien']` | same | ✅ |
| leg3 `label_falsification_blanked_evidence` | 1 `FAIL_REGRESSION`, n_supported 0/65 `UNBACKED` 65 | same | ✅ |
| label payload (baseline) | n_scored 65, n_supported 5, rate 0.0769, `OFF-DOMAIN 38 / UNBACKED 22 / SUPPORTED 5` | same | ✅ |
| geometry payload (baseline) | de 6 / fr 5 / it 5, `regressed_qids []` | same | ✅ |
| served_bundle_sha256 (3 qids) | pinned | identical | ✅ |

Excluded from equality and disclosed: `generated_at_utc`, `elapsed_s`, `run_id`, `stderr`.
Classification: **OPERATIONAL_VERIFICATION_REPRODUCTION** — direction v68 ordered item (5):
repeating the frozen bench is recorded as operational, never as new evidence and never as a
frozen-bar result.

**OLD-PACKET DISCLOSURE (requirement 39):** the measurement is served from the instrument's
default served-lineage packet `gate_packet/38839347028`, **not** the packet-of-record
`39319405429`. This is the same packet basis as accepted run 40175266143. Every number above is
therefore an **old-packet/regression measurement**, not a packet-of-record measurement.

## 3. Ordered work items (v68)

1. **Item (1) report-only bypass-clause correction — VERIFIED, falsifier NOT re-run.**
   `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` exists with
   sha256 `b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d` (pin matches
   hypothesis). The standing falsifier `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`
   (sha256 `fd25345b…`) is preserved and **not re-executed**.
2. **Item (2) conditional re-measure — NOT EXECUTED (precondition unmet).**
   Re-reading the frozen precondition triple on the current accepted product mount
   (`fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`): **P1 true** (rejection/incumbent leg landed),
   **P2 false** (full flagship family not regenerated; `server/served` deficit 1),
   **P3 false** (packet-of-record carries 0 scored counter candidates). Frozen decision rule
   `EXECUTE_ITEM2 iff P1 AND P2 AND P3` ⇒ **`NOT_YET_DISCRIMINATING`**. No synthetic stand-in,
   no conditional re-measure.
3. **Item (3) standing falsification record — preserved**, unchanged bytes.
4. **Item (4) required fixes — report-only.** See §5 (claim corrections) and §7 (control plane).
5. **Item (5) no new same-question cycle.** Nothing in this pack derives closed work again; the
   only re-executions are the operational reproduction (§2) and the precondition gate (§3.2).

### 3.1 Honest negative: the precondition gate's own verdict this run is `INTEGRITY_FAILURE`

`python3 -m evaluation.v68_item2_precondition_gate --out results/evaluation/v68_item2_precondition_gate/50201474292.json`
returned **exit 2**, `verdict = INTEGRITY_FAILURE`, `failed_controls = ["C1_frozen_family_pins_match"]`.
Cause: **1 of 18 frozen input pins no longer resolves** — `mount:state/product.json` was pinned at
`5638e579…` when the mount head was `b8190ef9`, and the accepted product mount has legitimately
advanced to `fe3e1030` where the file is `31100e10…`. The other 17 pins match, and
`pins_before == pins_after` (no in-run drift). The precondition triple itself still reads
P1/P2/P3 = true/false/false ⇒ `NOT_YET_DISCRIMINATING` by the frozen rule.

Recorded through the established freeze-amendment convention
(`evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json`): the frozen gate, its
hypothesis/freeze files, `RULES_LABEL`/`RULES_GEOMETRY`, every rubric/threshold/bar are untouched;
only this pack's contract-test expectation was corrected from a pre-execution guess to the
observed facts, and the amendment **adds** assertions. Consequence for the lane: the precondition
gate can no longer be re-run as a pin-verified recomputation until its frozen mount-state input
pin is re-frozen by a NEW freeze (a control-plane/lane decision this run does not make).

## 4. Snapshot preservation (H3)

- `git diff d4ac6b83` contains **only** `state/evaluation.json` and `evaluation/state/evaluation.json`
  (the sanctioned additive state update) — zero other tracked file modified or deleted.
- All 9 hypothesis pins re-hash byte-identically (benchmark record `4fd30226…`, three legs,
  report `fe6fc313…`, correction note `b10eeb3a…`, falsifier `fd25345b…`, the two producer-authored
  audit files `aee32921…` / `d8e3b29c…`).
- `origin/lab/evaluation` unmoved at `84ad0cee2119a6f8f287efd4e1f76849000eead6`.
- Every untracked file in the tree belongs to this run and sits inside the lane write scope.
- **Side effect detected and reversed during this run:** the optional neighbour-test sweep
  executed `tests/evaluation/test_operational_resume_50189253107.py`, which re-runs a prior
  run's instrument as a live import; that instrument rewrote its own committed replay record
  `results/evaluation/operational_resume_50189253107/replay_50185398798_verification.json`
  (a tracked snapshot artifact). Caught by the post-sweep `git diff d4ac6b83` audit, restored
  byte-for-byte from the snapshot blob (worktree and blob sha256 both `b2ec9993…`), and
  re-verified: `git diff d4ac6b83` again lists only the two state files and the post-update
  recheck reports `H3.all_pass=true`, `illegal_tracked_changes=[]`. Full incident record:
  `results/evaluation/operational_resume_50200808488/side_effect_incident_replay_record_restored.json`.
  Nothing was lost (the bytes were always in git), nothing was deleted, and no test or
  instrument was edited.
- Replication: `verification_replication.json` is identical to `verification.json` excluding
  `generated_at_utc` (the single differing value is `H3.untracked_count`, which counts this run's
  own in-scope outputs as they appear; disclosed, not smoothed). Both were generated before the
  state update; `verification_post_update_recheck.json` is the post-update equivalent and also
  reports `verdict = SNAPSHOT_50200808488_VERIFIED_AUDIT_READY`, `exit_code = 0`, zero failed
  hypotheses and zero failed controls.

## 5. Claim corrections (originals never overwritten)

1. The producer-authored `reports/audit/evaluation/CYCLE_50200808488.md` cites
   `results/evaluation/retrieval_counter_authority_benchmark/50200808488.json` and
   `reports/evaluation/RETRIEVAL_CA_BENCHMARK_50200808488.md`. **Neither path exists in any worktree
   or any git ref** (`git log --all -- <path>` empty for both). The real artifacts are
   `test_50200808488.json` and `RETRIEVAL_CA_BENCHMARK_test_50200808488.md`. The original bytes are
   left untouched; this report is the correction of record.
2. The committed snapshot state still stamped `github_run = proposed_run_id = 50198420080` while
   the snapshot persists commit `d4ac6b83` for run 50200808488. Repaired additively by
   `evaluation/state_update_50201474292.py` (both state copies byte-identical).

## 6. `accepted_run_id` — both halves re-verified, prior deliberate non-advance STANDS

Both halves of requirement 4 for **40265377500** were re-read from bytes this run:

- half I: `results/audit/evaluation/CYCLE_40265377500_GATE.json` → `gate=PASS`,
  `safe_to_integrate=true`, `required_fixes=[]` (in tree);
- half II: `origin/lab/evaluation` commit `ea98384e` *"accept evaluation cycle 40265377500"*,
  an ancestor of the current lab head `84ad0cee`.

The state already carries block `accepted_run_id_advance_40265377500` with `advanced: false` and
the stated reason *"40265377500 is an operational/test cycle of the cached-bundle capability; the
claim-bearing accepted pointer remains 40258497460. Disclosed, not silently advanced."*
**This run does not reverse that decision** — reversing a recorded, reasoned lane decision without
new information would be exactly the silent re-adjudication AGENTS.md forbids. `accepted_run_id`
therefore remains **40258497460**, and this run adds a re-confirmation of the same both-halves
reading. Nothing in this pack is accepted as evidence.

## 7. Control-plane observations — RECORDED, NEVER EDITED (`.github/**` is out of lane scope)

1. `Enforce lane write scope` inspects **uncommitted** state only (`git status --porcelain -uall`).
   It therefore cannot see out-of-scope files that a previous `if: always()` persist already
   committed — which is why this run's snapshot is check-clean while still carrying two
   auditor-namespace files.
2. The `if: always()` persist step publishes out-of-scope files **after** the scope check has
   failed, so a failed check still lands a commit on the cycle branch. Recorded, not edited.
3. The audit leg of this lane has failed only at `Independent audit` with a bare
   `Process completed with exit code 1.` in ≥10 consecutive runs (mode-C signature). Job logs are
   HTTP 403 unauthenticated, so **the exact production error is not asserted**. This blocks
   requirement 4 for every evaluation cycle since, and is the reason this pack is
   `PENDING_INDEPENDENT_AUDIT`.

## 8. Standing negatives preserved (unchanged)

- `LABEL_SOUND` **not** met: 5/65 supported (0.0769), absolute `LABEL_UNSOUND`.
- `GEOMETRY_SOUND` **not** met: 0/3 bundles pass all 11, absolute `GEOMETRY_UNSOUND`.
- Both accepted **DO-NOT-SERVE** orders stand; admission fail-closed.
- `continue_recommended = false` for same-question work; `human_gate_ready = false`,
  `machine_gate_ready = false`, `ready_for_owner_session = false`; no posture flag changed;
  no serve verdict issued; no human decision raised.
- `no_universal_174k_benchmarks = true`; no falsifier, d2 path-scope probe or D2 profile re-run.

## 9. State bookkeeping

- `state/evaluation.json` and `evaluation/state/evaluation.json` are byte-identical after update
  (verified with `cmp`).
- Run stamps: `github_run = proposed_run_id = 50201474292`,
  `resumed_run_id = operational_resume_of = 50200808488`, `direction_version = 68`,
  `cycle_status = COMPLETE`, `audit_status = PENDING_INDEPENDENT_AUDIT`,
  `accepted_run_id = 40258497460` (unchanged, §6).
- `evidence_refs` 714 → **764** (`evidence_refs_n == len == set`, every entry an existing file).
- `evaluation.state_integrity_gate`: **ALL_CHECKS_PASS**, 11/11 checks, exit 0
  (`results/evaluation/operational_resume_50200808488/state_integrity_gate_post_update.json`).
- Nested-refs guard `evaluation.nested_evidence_refs_guard` before this run's state update:
  **6 UNRESOLVED / 0 top-level**, all pre-existing under
  `$.operational_resume_50181267821.resumed_snapshot_validation_gap.missing_pack_files` (a
  documented historical gap). After the final update: **still 6 UNRESOLVED / 0 top-level** —
  this run adds **0** new unresolved refs.
- Snapshot preservation re-checked at the end: `git diff d4ac6b83` lists exactly
  `state/evaluation.json` and `evaluation/state/evaluation.json` and nothing else.
- Local replay of the control-plane scope rule over `git status --porcelain -uall`:
  **SCOPE_CHECK_PASS** (41 untracked in-scope outputs + the 2 modified state files).

## 10. Test execution and preserved negative results

pytest is **absent** in the producer image (standing disclosure, unchanged by this run); tests
were executed with `evaluation/no_pytest_runner.py`, which runs plain no-parameter tests and
counts unsupported constructs as **NOT-RUN, never as passed**.

| test file | verdict | note |
|---|---|---|
| `tests/evaluation/test_operational_resume_50201474292.py` (this run) | **SHIM_PASS 10/10** | freeze/hypothesis/amendment chain, H1–H3, H4, state stamps, report |
| `tests/evaluation/test_nested_evidence_refs_guard.py` | SHIM_PASS 2 passed, 2 NOT-RUN (fixture) | |
| `tests/evaluation/test_state_integrity_gate.py` | SHIM_PASS 2 passed, 10 NOT-RUN (fixture) | real-state gate run separately: `ALL_CHECKS_PASS`, 11/11 |
| `tests/evaluation/test_benchmark_retrieval_counter_authority.py` | SHIM_PASS 5 passed, 1 NOT-RUN | |
| `tests/evaluation/test_state_preservation_guard.py` | **SHIM_FAIL 5 passed, 1 failed** | see negative #1 |
| `tests/evaluation/test_operational_resume_50196463343.py` (predecessor) | **SHIM_FAIL 7 passed, 1 failed** | see negative #2 |

**Negative result #1 — `test_root_and_lane_state_carry_the_same_run_identity` (PRE-EXISTING,
not caused by this run).** The test hard-pins `accepted_run_id == 40159747851` and
`github_run == "40258497460"` (a string). Probed against both states in
`results/evaluation/operational_resume_50200808488/preexisting_test_failure_state_preservation_guard.json`:
the persisted snapshot `d4ac6b83` already carried `accepted_run_id = 40258497460` (int) and
`github_run = 50198420080` (int), so both assertions were already false **before** this run
executed. The other five tests in that file pass, including the accepted-base key and
evidence-ref preservation checks. **Not edited** — weakening a frozen contract test to make it
pass is exactly what AGENTS.md #6 forbids.

**Negative result #2 — `test_state_files_synced_and_integrity_gate_passes` in the predecessor's
contract test (turned red BY this run's stamp advance).** That test, written by run 50198420080,
pins `proposed_run_id`/`github_run` to `50198420080` and `resumed_run_id` to `50196463343`. Those
assertions were green at snapshot `d4ac6b83` and go red when this run advances the run stamps —
the identical fate already shared by every older run-pinned contract test (`40034814235`,
`40044626742`, `operational_resume_provenance_rebind`, … all red at snapshot). Its other seven
assertions still pass: `accepted_run_id == 40258497460`, `evidence_refs_n == len == set`, every
ref resolves, all posture flags false, and `evaluation.state_integrity_gate` exit 0.
**Not edited** — rewriting another run's claim-bearing test is forbidden; the trade-off
(run-stamp advancement vs. point-in-time test pins) is recorded here for the owner.

**Aggregate for this run: 13 test files executed, 85 passed, 4 failed, 69 constructs
NOT-RUN (fixtures), 9 files SHIM_PASS / 4 files SHIM_FAIL.** Full per-file record with sha256
pins: `results/evaluation/operational_resume_50200808488/test_execution_summary.json`.
Two further pre-existing failures, neither caused by this run and neither edited:

- `test_operational_resume_40094203248.py::test_state_run_identity_and_posture` requires the
  state key `run_identity_history` (absent from the current state lineage),
  `direction_version == 67` and `accepted_run_id == "40084716045"` — all three already false on
  snapshot `d4ac6b83`.
- `test_operational_resume_50189253107.py::test_failure_mode_diagnostics_and_local_candidate_only`
  passes 25/28 checks; the 3 false ones (`control_plane_workflow_sha_matches_diagnostic`,
  `audit_job_does_not_export_lex_require_delta`, `team_job_exports_lex_require_delta`) read only
  `origin/main:.github/workflows/core-lane.yml` and a pinned diagnostic record — they never read
  `state/evaluation.json`, so this run's state update cannot affect them. They are control-plane
  drift, recorded, never edited from this lane.

## 11. Recommendation

**CONTINUE as an operational-resume chain only.** This pack makes snapshot 50200808488
audit-ready and preserves its deliverable; it does not create evidence and cannot close
requirement 4. Do **not** open a new same-question evaluation cycle. The next *discriminating*
evaluation action remains exactly v68 ordered item (2), and only after Product lands the
rejection/incumbent leg **and** regenerates the full flagship family on the frozen set relation
(P2), with a non-vacuous packet-of-record (P3). Until then the lane stays
`NOT_YET_DISCRIMINATING`. CP-1..CP-4 control-plane hardening items (scope-guard visibility of
committed out-of-scope paths, always()-persist ordering, audit-leg bare exit 1, audit log
access) are owner/control-plane matters and remain recorded, never edited from this lane.
