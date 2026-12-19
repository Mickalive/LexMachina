# Operational Resume — Evaluation Run 50429163967 (resuming 50424126605 snapshot)

- Lane: `evaluation` (direction v68)
- This run: `50429163967` (operational resume, `resume_from_run_id=50424126605`)
- Resumed producer snapshot: run `50424126605` (Core evaluation dirV68 repair0, persisted team snapshot `efd859b99b8bc3467fa3c9253cf9328321b74628`, parent `25cc54c7` freeze commit, branch base `3dc59e06`)
- Freeze-first record: `evaluation/OPERATIONAL_RESUME_50429163967_HYPOTHESIS_V1.json` + `..._FREEZE_V1.json`, committed at `9fedef8e1` **before** any claim-bearing lane measurement of this run (pre-freeze public-REST diagnosis disclosed inside both records; the freeze record lists **19** pins with zero mismatches — the freeze commit message of this run said "18 pins", an off-by-one in the message text only, corrected here; the freeze files themselves are byte-unmodified and their shas are pinned below and in the test suite)
- Source of orchestration facts: public GitHub REST API (unauthenticated, read-only) — `results/evaluation/orchestration/50424126605_github_api/MANIFEST.json`
- Inherited census: `results/evaluation/orchestration/core_lane_audit_leg_census_50429163967/census24.json` (byte-for-byte copy of the prior resume's frozen census; **not re-sampled**)
- Machine records: `results/evaluation/operational_resume_50424126605/`

## 1. Orchestration / validation failure diagnosis (run 50424126605)

**Verdict: rc-78 work-quantum expiry at the tail of a COMPLETE producer cycle, with the workflow's own post-cycle validation legs skipped as a consequence. NOT a producer defect and NOT a validation failure.**

### Established facts (committed public-REST capture)

- Run `50424126605`: `conclusion=failure`, event=`workflow_dispatch`, head_sha=`f8581d865fd1af81567830a91c0bbeda418de5c7`, created `2026-12-19T01:16:52Z`, updated `02:03:31Z`.
- **team job** `failure` `01:17:04Z -> 02:03:03Z`:
  - steps 1-5 (setup, checkout, validate base, mount accepted peers, install) → success
  - step **6 Run lane cycle → failure**, annotated `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=3076`, `Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.`, `Process completed with exit code 78.`
  - step **7 Validate active MVP producer state → skipped**
  - step 8 Clean generated junk → success
  - step **9 Enforce lane write scope → skipped**
  - step 10 Persist team snapshot → **success** (`if: always()`), persisting `efd859b9`
- **audit job → skipped**, **integrate → skipped**, **resilience → success** (dispatched this resume).
- The producer's own committed final record `results/evaluation/operational_resume_50422558661/final_checks_50424126605.json` reads `all_pass=true`, `n_checks=32`, `n_failed=0`, generated `2026-12-19T02:01:44Z` — i.e. the deliverable was complete and internally verified **before** the 2700 s quantum fired.

### Mechanism

`.github/scripts/run-ox-with-retry.sh` (control-plane scope, recorded, never edited) enforces `LEX_WORK_QUANTUM_SECONDS=2700` and exits **78** when the agent session outlives the quantum. Because step 6 failed, GitHub skipped the two steps that would have re-proved producer-state validity and write scope (`7` and `9`), and the `needs.team.result == 'success'` gate skipped audit and integrate. The snapshot survived only because step 10 is `if: always()`.

**INFERRED, not established:** what the agent still had in flight when the quantum fired (job logs are HTTP 403 unauthenticated and were not read).

### Reproduction of the skipped legs (this run)

Both skipped workflow predicates were re-executed literally against the snapshot tree and pass:

| workflow step | command (from `origin/main:.github/workflows/core-lane.yml`, sha `2bd0f49f…`, recorded never edited) | result |
|---|---|---|
| 7 Validate active MVP producer state | `jq -e --argjson dirv 68 '(.direction_version // -1) == $dirv and (.cycle_status // "INITIALIZED") != "INITIALIZED"' state/evaluation.json` | exit 0 (`state_validation_50429163967_{pre,post,final}.json`, `passed=true`) |
| 9 Enforce lane write scope | `git status --porcelain -uall` filtered to `evaluation/ tests/evaluation/ results/evaluation/ reports/evaluation/ state/evaluation.json evaluation/state/evaluation.json` | `verdict=PASS`, `n_out_of_scope=0` (`write_scope_50429163967_{pre,post,final}.json`) |

The inherited 24-run census (frozen by the prior resume, copied byte-for-byte, never re-sampled) still reads: 20 runs whose team job succeeded all show the audit step-5 fast-fail, 4 team failures all with audit skipped, integrate skipped 24/24 — i.e. this chain has now produced **both** failure legs of the recorded control-plane defect class (audit-leg fast-fail and quantum expiry), neither of which is a producer or evidence defect.

## 2. Snapshot integrity verification (`efd859b9`)

- Delta definition: `3dc59e06..efd859b9` (the full contribution of run 50424126605: its freeze commit `25cc54c7` plus its cycle commit `efd859b9`) — **56 paths, 56/56 lane-scoped, 0 under `evaluation/frozen_bars/`** (`snapshot_analysis_50424126605.json`).
- Claim-bearing byte-stability across the delta holds for all six probed records (prior audit-ready reports, the v68 bypass-correction note, the standing falsification record, all three frozen bars): `claim_bearing_byte_stability_all_hold=true`.
- State at the snapshot: twins byte-identical, `evidence_refs_n == len(evidence_refs) == 1847`, **0 missing refs**, `cycle_status=COMPLETE`, `direction_version=68`. The inherited D-A/D-B bookkeeping defects repaired by resume 50424126605 are **verified to hold** (`prior_d_b_holds=true`: count 6 with a 7-entry list plus the `_correction` provenance block) and were **not** re-applied or re-edited by this run.
- **No new defect was found; no state repair was required.** This run's state delta is purely additive (`328 -> 332` keys, phase-1 record `state_update_50429163967.json`, twins byte-identical before/after).

## 3. Verification battery (re-executed, all green)

| record | result |
|---|---|
| `state_integrity_gate_50429163967_{pre,post,final}.json` | `ALL_CHECKS_PASS`, `n_failed=0` (11 checks) |
| `nested_evidence_refs_50424126605_{pre,post,final}.json` | `ok=true`, `n_missing=0`, counter matches length, twins identical |
| `state_validation_50429163967_{pre,post,final}.json` | `passed=true` (workflow step-7 predicate) |
| `write_scope_50429163967_{pre,post,final}.json` | `verdict=PASS`, 0 out-of-scope paths (workflow step-9 predicate) |
| `test_shim_50429163967_{post,final}.json` | `SHIM_PASS` — 13 passed / 0 failed / 0 skipped / 15 unsupported under `evaluation/no_pytest_runner.py` (pytest absent in the producer image) |
| `reused_test_comparison_50429163967.json` | `same_counts=true` vs accepted predecessor (13/0/15 identical; no test weakened or skipped) |
| `item2_gate_execution_50429163967.json` + `results/evaluation/v68_item2_precondition_gate/50429163967_recheck.json` | instrument `evaluation/v68_item2_precondition_gate_v2.py` re-hashed and **unmodified**, verdict identical to priors |
| `frozen_pins_50424126605.json` | all pins present and matching (`all_match=true`) |

No `SHIM_FAIL` pre-state exists for this run and that is disclosed rather than manufactured: the inherited D-A defect that made the predecessor's pre shim fail was already repaired by resume 50424126605, so this resume's shim battery starts green.

## 4. NAMED CORRECTION OF RECORD (carried forward, not re-derived)

The named correction of the three frozen pins published as `None` in `reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md` §3 was issued by resume 50424126605 and stands as written; this run re-hashes and carries it forward without re-deriving it:

| pin | published in that prior report | correct sha256 (re-hashed this run) |
|---|---|---|
| `evaluation/frozen_bars/RULES_LABEL.json` | `None` | `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608` |
| `evaluation/frozen_bars/RULES_GEOMETRY.json` | `None` | `a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633` |
| `evaluation/frozen_bars/VERDICT_CONTRACT.json` | `None` | `b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c` |

All three are present, match the freeze record, and no frozen file was written by this run (`no_frozen_or_control_plane_write` check passes).

## 5. v68 ordered items (re-verified, byte-hash based)

| Item | Status | Evidence |
|---|---|---|
| (1) Report-only correction of the superseded bypass clause | PRESENT, byte-stable | `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256=`b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d` — `item1_claim_recheck_50429163967.json`; **the falsifier was not re-run** |
| (2) Conditional re-measure ONLY if Product lands the rejection/incumbent leg + full-family regeneration | **NOT_YET_DISCRIMINATING** (P1 true, P2 false, P3 false) — instrument re-hashed, unmodified, verdict identical to priors | `results/evaluation/v68_item2_precondition_gate/50429163967_recheck.json`, wrapper `item2_gate_execution_50429163967.json`; `conditional_remeasure_executed=false`, `falsifier_rerun=false`, `universal_174k_benchmark_rerun=false` |
| (3) Standing falsification record untouched | UNTOUCHED | `results/evaluation/counter_authority_falsify_v68/68.json` sha256=`4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e` — `item3_record_check_50429163967.json` |
| (4) Three non-blocking required fixes of `CYCLE_39965089504_GATE.json` reported-only where quoted | NOT_TRIGGERED (this report quotes none of those counts) | `item4_report_only_50429163967.json` |
| (5) No same-question re-derivation | NO_REDERIVATION | `item5_no_rederivation_50429163967.json` — no frozen bench, no D2 profile, no bypass diagnosis re-derived |

Product-facing precondition status at this run: the mount `/tmp/lex_accepted/product` head `fe3e1030b` still shows P1 landed, P2 false (full 15-bundle family not regenerated), P3 false (packet-of-record counter-vacuous), so the conditional re-measure stays closed.

## 6. Posture

- `cycle_state = PENDING_INDEPENDENT_AUDIT`; **no gate exists and this producer does not author one**; no audit branch, no promotion claimed.
- `serve_verdict_issued=false`, `owner_decision_required=false`, `continue_recommended=false`, all posture flags FALSE (`serve_ready`, `owner_gate`, `human_gate`), `packet_admitted=false`.
- No frozen bar, rubric, threshold or verdict contract edited; no serve verdict re-run; no 174k benchmark rerun; no human decision raised anywhere.
- Claim ceiling: operational-resume diagnosis and verification only — no product capability claim, no benchmark claim.

## 7. Recommendation

**CONTINUE (operational)** — same-question scientific work stays closed until Core Product lands the v68 P0 rejection/incumbent leg **and** regenerates the full flagship family; then execute the ordered item-(2) conditional re-measure under the frozen protocol. This snapshot is audit-ready: the deliverable of run 50424126605 is complete and independently re-verified, its only failure was the rc-78 quantum guard, and both legs it skipped are reproduced green above.
