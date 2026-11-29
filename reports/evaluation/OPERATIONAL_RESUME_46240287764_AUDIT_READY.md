# Operational Resume — evaluation run 46240287764 (resume of 46240078821)

**Lane**: evaluation  
**Run ID**: 46240287764  
**Resumed run**: 46240078821 (persisted producer snapshot)  
**Snapshot**: `b8477bf02becaa84c3eb4b9fe4d88d7781b11c1c`  
**Interrupted run carried by the snapshot**: 46236469993  
**Direction**: v68, FAST MVP MODE  
**Generated**: 2026-11-29T08:12:06Z  
**Verdict of this record**: SNAPSHOT_AUDIT_READY

---

## 1. What was resumed

The workflow input `resume_from_run_id` is **46240078821**. Its persisted producer snapshot is `b8477bf02becaa84c3eb4b9fe4d88d7781b11c1c`, byte-identical to both `origin/cycle/core/evaluation/46240078821/team` and `origin/cycle/core/evaluation/46236469993/team` (R1). That means:

- run **46240078821** pushed **no delta** (rc67 LEX_ZERO_DELTA_REPAIR; its persist step ran under `if: always()` and re-pushed its base unchanged);
- the snapshot's content is inherited: producer run 46227244756 (`faf2933647dc`) deliverable, run 46232851043's completed verify phase (`5a7b124a`, R1..R8 PASS), and run 46236469993's freeze inputs; all descend from `origin/lab/evaluation` `ea98384e54d31d2e694c418a1d1ce5769fc6c32f` (`accept evaluation cycle 40265377500`).

Nothing was deleted, no historical claim-bearing artifact was overwritten, and no file outside `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json` is touched (R6). The freeze inputs were committed BEFORE the frozen checks were executed; this run's verify+finalize then ran as one instrument invocation and produced a durable delta, breaking the zero-delta/orchestration loop recorded in F9.

## 2. Diagnosis of the orchestration/validation failure

Record: `results/evaluation/operational_resume_46240287764/diagnosis_46240078821.json` (sha256 `23d7a20cb41d4e0cf0661ccdb59533cb1cf4388c6261463b38137c776101a38f`).  
**Failure class: `ORCHESTRATION_LANE_CYCLE_FAST_EXIT_RC67_ZERO_DELTA_WITH_CASCADING_STEP_SKIP`.**

- **F1** — Run 46240078821 FAILED inside the core-lane workflow at step 6 'Run lane cycle' (07:54:47Z->07:56:33Z) with PUBLIC check-run annotations ['Process completed with exit code 67.', 'LEX_ZERO_DELTA_REPAIR']. Steps 7 'Validate active MVP producer state' and 9 'Enforce lane write scope' were SKIPPED as a cascade; steps 8 and 10 succeeded.
  - *source*: public GitHub REST run/jobs/steps metadata + public check-run annotations (api.github.com, unauthenticated); job LOGS are HTTP 403 and are NOT quoted
- **F2** — Run 46240078821 therefore issued NO verdict: audit and integrate were skipped because needs.team.result != success; no /audit ref exists for 46240078821 and no CYCLE_46240078821_GATE.json is in the tree. The state-validation step never executed, so this is NOT a validation failure; R9 replays that exact jq predicate locally.
  - *source*: public job/step conclusions + git ref inventory + local jq replay (R9)
- **F3** — Run 46240078821's 'Persist team snapshot' step ran (if: always()) and pushed a snapshot IDENTICAL to its base: origin/cycle/core/evaluation/46240078821/team == b8477bf02becaa84c3eb4b9fe4d88d7781b11c1c == origin/cycle/core/evaluation/46236469993/team. That run contributed ZERO durable delta; everything the snapshot carries belongs to interrupted run 46236469993, verify run 46232851043 and producer run 46227244756. Nothing was restarted or overwritten.
  - *source*: git ls-remote ref inventory captured this run (R1) + public step conclusions
- **F4** — The interrupted run 46236469993 is the immediate producer of the snapshot: its lane-cycle step ran ~2705s and failed with PUBLIC annotations ['Process completed with exit code 78.', 'Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.', 'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2383'] - exit code 78 is the LEX_WORK_QUANTUM_EXPIRED return of .github/scripts/run-ox-with-retry.sh (WORK_QUANTUM_SECONDS=2700) - and its persist step then committed the in-progress hypothesis+script as b8477bf02becaa84c3eb4b9fe4d88d7781b11c1c. Its verify and finalize phases never ran.
  - *source*: public check-run annotations + public step durations + checked-in wrapper source (run-ox-with-retry.sh return 78) + git object b8477bf0
- **F5** — Run 46232851043 is the LAST run whose verify phase completed: results/evaluation/operational_resume_46232851043/summary_verify_46232851043.json records R1..R8 all PASS and was committed at 5a7b124a, but both state files still carry github_run 46227244756 and no evidence_index_correction block from that run, proving its finalize phase never executed. Run 46236290712 failed earlier with PUBLIC annotation ['Process completed with exit code 1.'] (fast exit). Closing the finalize gap is this run's concrete durable delta.
  - *source*: committed results at 5a7b124a + both state files + public check-run annotation
- **F6** — The recovery dispatcher worked as intended: because 46240078821's own team ref exists, resilience dispatched 46240287764 with resume_from_run_id=46240078821 instead of a fresh start, so the snapshot was inherited rather than dropped.
  - *source*: workflow input of this run + public run list + ref inventory
- **F7** — PRE-EXISTING, INHERITED state defect found while scoring R5: results/audit/evaluation/CYCLE_40246705199_GATE.json is cited by state/evaluation.json at $.github_run_advance_40246705199.required_fixes_source and resolves on NO ref (git rev-list --all --objects finds no such object; git ls-remote finds no ref containing 40246705199). It entered in commit ba340373 'evaluation cycle 40250667703 repair 2'. Per the guard's contract it is formally DISCLOSED under DISCLOSURE_PARENT_KEYS with a machine record instead of deleted: the pointer is preserved verbatim.
  - *source*: local git object inventory + git ls-remote + evaluation/nested_evidence_refs_guard.py contract
- **F8** — Job logs are unavailable: GET /repos/Mickalive/LexMachina/actions/jobs/<id>/logs returns HTTP 403 'Must have admin rights to Repository' without a token. Every causal statement above is metadata-, annotation- or checked-in-source-based; none is a quoted log line.
  - *source*: documented HTTP 403 behaviour, re-confirmed by prior runs of this chain; no log line fetched or quoted
- **F9** — The orchestration failure class is RECURRENT, not a one-off: refs 46231844540, 46232632083, 46236290712 and 46240078821 are each byte-identical to their base (zero-delta persist after a failed lane cycle), while 46232851043 and 46236469993 died mid-phase after committing partial verify/freeze output. This record breaks the pattern by committing freeze inputs first and then completing verify+finalize in one executed instrument run with a durable delta.
  - *source*: git ls-remote ref inventory + committed per-run commit contents

**Was it a validation failure?** No. Step 7 `Validate active MVP producer state` and step 9 `Enforce lane write scope` were **skipped** in run 46240078821, so that run produced no validation evidence either way. R9 replays step 7's exact jq predicate locally against both state files and reports the exit codes: `{"test_s": true, "jq_exit_code": 0, "jq_exit_code_lane_file": 0, "direction_version": 68, "cycle_status": "COMPLETE", "jq_program": "(.direction_version // -1) == $dirv and (.cycle_status // \"INITIALIZED\") != \"INITIALIZED\""}` → **PASS**. The resumed snapshot therefore does not inherit a validation failure.

Job logs are HTTP 403 without admin rights and were never fetched, so no log line is quoted anywhere in this record; the exit codes cited are public **check-run annotations**.

## 3. Verification results (frozen before execution)

Hypothesis: `evaluation/OPERATIONAL_RESUME_46240287764_HYPOTHESIS_V1.json`  
Freeze: `evaluation/OPERATIONAL_RESUME_46240287764_FREEZE_V1.json`  
Pre-freeze observations are disclosed inside the hypothesis file; the freeze was committed before any check below was executed.

| req | check | result |
|---|---|---|
| R1 | R1_snapshot_inventory | PASS |
| R2 | R2_frozen_pins_rehash | PASS |
| R3 | R3_replay_reproduces | PASS |
| R9 | R9_skipped_validation_step_replay | PASS |
| R6 | R6_write_scope | PASS |
| R7 | R7_lane_suite | PASS |
| R4 | R4_state_integrity | PASS |
| R5 | R5_nested_refs | PASS |
| R8 | R8_diagnosis_recorded | PASS |

R3 replay: command exit 1, projection_identical=True, input_drift=0 entries, replay verdict `PRODUCT_FALSIFIED_RECALL_LOSS` vs baseline `PRODUCT_FALSIFIED_RECALL_LOSS`, network_calls=0. Elapsed/timing and generation-timestamp fields are excluded by the frozen declaration (environment-scoped, requirement 30); nothing else is. This is verification of a committed record, **not** a second falsification.

R7 lane suite: `lane suite: PASS (88/89 checks, 209.549s)` (88/89 checks, n_failed=0, n_skipped=1). The skipped check is pytest, which is not installed in the producer image; it is a declared SKIP and is never counted as passed.

R5 nested evidence refs: verdict `NESTED_REFS_RESOLVED`, n_unresolved=0, n_top_level_unresolved=0.

## 4. Evidence-index correction (inherited defect, disclosed not deleted)

`results/audit/evaluation/CYCLE_40246705199_GATE.json` was already cited by `state/evaluation.json` at `$.github_run_advance_40246705199.required_fixes_source` before this run started (entered in commit `ba340373`), and resolves on **no** ref. The guard's contract is *corrected or formally disclosed in the state*: this run moves the path, byte-identical, into the guard's disclosure key `known_unresolvable`, keeps the gate/mount prose where it was, and records before/after plus proof under `results/evaluation/evidence_index_correction_46240287764/correction.json`. Nothing is deleted and no gate content is fabricated.

## 5. Ordered work status (direction v68)

- **item (1)** — `DISCHARGED_ELSEWHERE` (`reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`); not re-run.
- **item (2)** — `NOT_YET_DISCRIMINATING`; the frozen 15-member family is still short of 15/15, so the conditional re-measure was not executed, no synthetic stand-in was substituted and packet-of-record 39319405429 was not scored.
- **item (3)** — `KEPT`; the benchmark of record (mapping-free falsifier, PRODUCT_FALSIFIED on 39319405429) is untouched and superseded by nothing.
- **item (4)** — reported only where quoted; not quoted in this report.
- **item (5)** — `HONOURED`; no new same-question cycle: this run only re-homes, diagnoses and verifies an already-committed deliverable and closes the finalize gap. No universal-174k rerun, no D2 profile, bypass clause or frozen falsifier re-derivation.

## 6. Claim ceiling and non-claims

Operational-resume verification only: whether the inherited snapshot reproduces its own committed record and passes this lane's existing readiness checks. Not a product-quality measurement, not a bar result, not an acceptance (`audit_status=PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`), not a serve verdict, not packet admission and not a human-gate claim. `continue_recommended=false`; `owner_decision_required=false`; both DO-NOT-SERVE orders stand; `human_gate_ready=false`; `machine_gate_ready=false`.

## 7. Acceptance-currency surfaces read (requirement 39)

- half (i) audit gate: `results/audit/evaluation/CYCLE_40265377500_GATE.json` in tree, gate=PASS, safe_to_integrate=true, required_fixes=[]
- half (ii) accept commit: `origin/lab/evaluation` head `ea98384e54d31d2e694c418a1d1ce5769fc6c32f` = `accept evaluation cycle 40265377500`
- the /tmp/lex_accepted mount was not used as the sole acceptance surface.

## 8. Recommendation

Route the recovered snapshot to the independent auditor of this run. No further same-question evaluation cycle is justified until Core Product changes the retrieval/reranking code (the reranking recall-loss defect is already measured and persisted) or regenerates the 15th frozen-family member.

