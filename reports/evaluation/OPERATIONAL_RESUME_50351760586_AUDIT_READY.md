# OPERATIONAL RESUME - run 50351760586 (snapshot 50342982623) - AUDIT-READY

- **Lane:** evaluation (query-map MVP) - **Direction:** v68 - **Mode:** OPERATIONAL RESUME - **Run:** 50351760586
- **Resumed snapshot:** run **50342982623**, team ref `refs/heads/cycle/core/evaluation/50342982623/team`, head `a67f046cd213e700d5ecf08faf1d408c85796c63` (parent `eef4c7f938e5ec891488bcbd0f6ce3296f48a12f`, the final snapshot of run 50337940969)
- **Freeze-first (committed before claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_50351760586_HYPOTHESIS_V1.json` (sha256 `947f951fea8d29590d0275add09dfc134811b63e3950ab56f5b8d309634b7482`) + `evaluation/OPERATIONAL_RESUME_50351760586_FREEZE_V1.json` (sha256 `fb280c9a00a9051be11d3c1e6bd83b376bc3d05a375a217994e9f51406d4cac1`), committed first as `8fb16f4c` on top of the snapshot, together with the disclosed pre-freeze raw REST captures.
- **Machine verdict:** `results/evaluation/operational_resume_50351760586/summary_50351760586.json` -> `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`, `all_checks_pass=true`, `partial_snapshot_finding=true`
- **Claim ceiling:** operational-resume diagnosis from public unauthenticated REST run/step/annotation captures (team job-log HTTP 403; no log line quoted), snapshot preservation verification and partial-snapshot finding, literal workflow-validation reproduction, reused/prior/own test execution under the no-pytest shim, and v68 item-(1)/(2)/(3) deliverable re-verification. No retrieval-quality measurement, no frozen-bar result, no serve verdict, no packet admission, no human-gate decision.

## 1. Why run 50342982623 was not promoted (diagnosed, not guessed)

Evidence: `results/evaluation/operational_resume_50351760586/diagnosis_50351760586.json`; raw captures and sha256 manifest under
`results/evaluation/orchestration/50351760586_github_api/` (written before the freeze, disclosed in `pre_freeze_probes_disclosed`;
GET only, no GitHub state written, 0 token-shaped matches).

| fact | value |
| --- | --- |
| run 50342982623 | `completed` / `failure`, created `2026-12-18T16:52:56Z`, updated `17:39:28Z`, run_attempt 1, head `5cbe0d19...` |
| **team job 155300189007** | **`failure`** `16:53:07Z`-`17:39:10Z`; step 6 `Run lane cycle` `failure` `16:53:59Z`-`17:39:04Z` = **2705 s** (2700 s wrapper work quantum + 5 s overhead) |
| team annotations (HTTP 200) | `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2332` (warning, line 3283); `Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.` (warning, line 3284); `Process completed with exit code 78.` (failure, line 3285) |
| skipped team steps | 7 `Validate active MVP producer state` **skipped**; 9 `Enforce lane write scope` **skipped** (never confirmed in the failed run) |
| persisted step | 8 `Clean generated junk` success; 10 `Persist team snapshot` success -> pushed **`a67f046c`** to `team` and `team-attempt-1` |
| audit / integrate jobs | audit job 155330444400 `skipped`; integrate job 155330445722 `skipped` -> **no gate JSON was ever written**, no audit branch, no accept commit |
| resilience job 155330443505 | `success` `17:39:18Z`-`17:39:28Z`; this resume run 50351760586 created `17:39:24Z` |
| team job log | HTTP 403 `Must have admin rights to Repository.`; no log line quoted |
| defect class | **OPERATIONAL / PRODUCER-LEG-QUANTUM-EXPIRY (rc 78, control-plane timeout)** - **NOT an audit verdict** (no gate exists), **not a product defect**, **not an established validation failure** (steps 7 and 9 were skipped), not a human-gate problem |

**Failure mechanism (from committed wrapper/workflow bytes):** step 6 invokes `bash .github/scripts/run-ox-with-retry.sh run --model $LEX_MODEL --agent lane_researcher`
(`origin/main:.github/workflows/core-lane.yml` sha `2bd0f49f...`); the wrapper sets `WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"`,
emits `LEX_WORK_QUANTUM_EXPIRED seconds=$WORK_QUANTUM_SECONDS pid=$CHILD_PID`, kills the agent group and returns 78; the outer branch on rc=78 emits
`Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.` and exits 78. The captured annotations reproduce all three wrapper
messages verbatim with exit code 78. GitHub then skipped steps 7 and 9 and ran step 10 with `if: always()`.

**Freeze prediction deviation disclosed:** none in the diagnosis; captured timings match the frozen prediction (step 6 = 2705 s vs 2700 s quantum,
steps 7/9 skipped, step 10 success, audit/integrate skipped).

**Cause boundary (never overstated):** ESTABLISHED from captured bytes = run/job/step conclusions, timings, the three annotations, exit code 78,
skipped steps 7 and 9, step 10 persist pushing `a67f046c`, skipped audit/integrate, resilience dispatch, and absence of any gate/audit branch/accept
commit. INFERRED, not established = *why* the agent process consumed its 2700 s quantum (slow work, loop, hung subagent or provider stall) and whether
uncommitted work was lost at the kill; the job log is inaccessible (HTTP 403), so no log line is quoted anywhere in this run.

## 2. Partial-snapshot finding (H2) and preservation

Evidence: `results/evaluation/operational_resume_50351760586/partial_snapshot_finding_50351760586.json`,
`.../snapshot_verification_50351760586.json`, `.../residual_verification_50351760586.json`.

**Finding: `PARTIAL_SNAPSHOT_BY_QUANTUM_EXPIRY` - published, not silently repaired.**
- Snapshot `a67f046c` adds **21 paths** vs parent `eef4c7f9`, all under `evaluation/` or `results/evaluation/orchestration/50342982623_github_api/`:
  the hypothesis (`a42bba23...`), the unfinished instrument `evaluation/operational_resume_50342982623.py` (`264372c1...`), `evaluation/rest_capture_50342982623.py` (`d627500e...`) and **18 captured JSON/text files** (manifest `6602cc5f...`).
- **Missing from the snapshot:** `evaluation/OPERATIONAL_RESUME_50342982623_FREEZE_V1.json`, `results/evaluation/operational_resume_50342982623/`,
  `tests/evaluation/test_operational_resume_50342982623.py`, `reports/evaluation/OPERATIONAL_RESUME_50342982623_AUDIT_READY.md`, and any state stamp
  `operational_resume_50342982623` / `state_sha256_before_50342982623`.
- The snapshot's instrument pins `FREEZE_PIN_FREEZE=bd3894f0228ca83d9e6575a9100a19f8a0e5b08ae11ea0b95bc2c9ebf9bac98a`, which is the **run-50337940969 freeze sha**, not a 50342982623 freeze; the snapshot's own freeze never existed. **The snapshot instrument is NOT executed by this run.**
- Footer state: `state/evaluation.json` at `a67f046c` is byte-identical to parent `eef4c7f9` at `3109d894618b2d9bf9c92ee63352d1b6e253ed2d5064e2c4de23c8fe2781bb75` (255 keys / 1319 refs), confirming run 50342982623 never reached its state update.
- **Disposition:** every snapshot file is preserved byte-exact (all 21 re-hash to their commit bytes; all pins match); nothing is overwritten, edited or deleted. The audit-ready pack is completed only under run 50351760586's own namespace. All 21 snapshot paths are recorded as preserved `evidence_refs` in the additive state update.

**Snapshot verification**
- `HEAD~1` at diagnose time is the resumed snapshot `a67f046c` (`head_parent_is_snapshot=true`) and both origin refs `cycle/core/evaluation/50342982623/team` and `team-attempt-1` match it.
- **All pins match** (`all_pins_match=true`): frozen bars `4457e971...` / `a7452748...` / `b9cdb894...`, gate instrument `57e052d5...`, benchmark `aac86527...`, no-pytest runner `c12097da...`, item-(1) note `b10eeb3a...`, companion `6dd962ea...`, standing falsifier `40567681...`, prior run 50337940969 freeze pair/instrument/test/report/summary, and the snapshot's four pinned files; 17 prior run-50337940969 artifacts byte-exact.
- State at snapshot: twins byte-identical `3109d894...`, 255 keys / 1319 evidence_refs, canonical `indent=2` baseline key order, **0 missing refs**; 0 keys/refs removed vs baseline `161ff41e` (249 / 1230).
- Residual verdict: **`PARTIAL_SNAPSHOT_DEFECT_PUBLISHED_NOT_SILENTLY_REPAIRED`** (1 defect published: the partial snapshot; state bookkeeping itself has 0 missing refs).

## 3. v68 ordered-work status (re-verified, no forbidden reruns)

1. **Item (1) report-only correction of record** - `ITEM1_UNCHANGED_BYTE_EXACT` (note `b10eeb3a...`, companion `6dd962ea...`, mounted bundle `6eee1149...`, standing falsifier `40567681...`); falsifier **not** re-executed. See `item1_claim_recheck_50351760586.json`.
2. **Item (2) conditional re-measure** - precondition gate re-executed only: `results/evaluation/v68_item2_precondition_gate/50351760586_recheck.json`
   -> exit 0, **`NOT_YET_DISCRIMINATING`** (P1 true / P2 false / P3 false; frozen family deficit `server/served` 1 of 4; packet of record vacuous), product mount unchanged at `fe3e1030`, state/product.json `31100e10...`, bundle `6eee1149...`. No conditional re-measure, no falsifier, no D2 probe, no 174k rerun.
3. **Item (3)** standing `PRODUCT_FALSIFIED` record untouched at `40567681...`. Item (4) not triggered. Item (5) honoured.

## 4. Workflow validations reproduced with literal commands

- **State predicate** (literal `jq -e --argjson dirv 68 ...` from `origin/main:.github/workflows/core-lane.yml` sha `2bd0f49f...`):
  **PASS exit 0 pre** (`state_sha256` `3109d894...`) and **PASS exit 0 post** -> `state_validation_50351760586_pre.json` / `_post.json`.
- **Lane write scope** (literal workflow bash porcelain parser, allow-list `evaluation/* tests/evaluation/* results/evaluation/*
  reports/evaluation/* data/evaluation/* state/evaluation.json`): **PASS pre** and **PASS post**, 0 out-of-scope paths.
- **Note:** in the failed run 50342982623 steps 7 and 9 were **skipped** (not passed); this run is the first reproduction of both validations for this snapshot.

## 5. Tests executed under the documented no-pytest shim (pytest absent)

- **Reused multilingual/provenance/audit-correction tests** (files byte-exact): `16 passed / 3 failed files (5 failed cases) / 5 unsupported`, **identical to the predecessor counts** (`counts_match_prior=true`); negative results preserved.
  Record: `results/evaluation/orchestration/50351760586_pytest_shim.json`, comparison `reused_test_comparison_50351760586.json`.
- **Prior existing contract test** `tests/evaluation/test_operational_resume_50337940969.py` (sha `68fc4851...`, not edited), executed **before** this run's state update while state still carried the 50337940969 values: **`SHIM_PASS`, 14 passed / 0 failed** -> `50351760586_prior_contract_execution.json`. The resumed run 50342982623 has **no** contract test file (part of the partial-snapshot finding); this is recorded, not treated as a pass or a failure.
- **This run's contract test** `tests/evaluation/test_operational_resume_50351760586.py`: **`SHIM_PASS`, 15 passed / 0 failed / 0 unsupported** -> `results/evaluation/orchestration/50351760586_pytest_contract.json`.
- Shim caveat: the runner is not pytest; unsupported constructs count as unsupported, never pass. `pytest` remains absent.

## 6. State update (additive, canonical)

Evidence: `results/evaluation/operational_resume_50351760586/state_update_50351760586.json`.
- Snapshot `3109d894...`: 255 keys / 1319 refs -> final **257 keys / 1376 refs** (`1bdec11c7a7b62dce2efde9b25def010662ff5e0f6c7098363c81efbc7458243`); **0 keys removed, 0 refs removed** vs snapshot and vs baseline `161ff41e`.
- Added: `operational_resume_50351760586` stamp, `state_sha256_before_50351760586` = `3109d894...`, **57 new evidence_refs** (21 preserved-snapshot paths + 36 this-run artifacts); `proposed_run_id` = `50351760586`; serialization stays canonical `indent=2` with baseline key order; twins byte-identical.
- Unchanged: `direction_version` 68, `cycle_status` COMPLETE, `continue_recommended` false, `evidence_tier` ACCEPTED, `accepted_run_id` 40258497460; posture flags `human_gate_ready`, `machine_gate_ready`, `packet_admitted`, `ready_for_owner_session`, `owner_decision_required` all **false**; `next_recommendation` still closed pending Product P0.
- All top-level and path-shaped nested refs resolve (`ALL_RESOLVE`, 0 unresolved).

## 7. Captures, credential hygiene and scope

- 11 raw capture entries: **9 HTTP 200 + 1 HTTP 403** (team job log) + 1 read-only `git ls-remote origin` ref inventory (541 refs: 0 `cycle/core/*/audit`, 11 `cycle/frontier/*/audit`), unauthenticated GET only, sha256 manifest `results/evaluation/orchestration/50351760586_github_api/MANIFEST.json` (`1d3f2802...`), **0 token-shaped matches**; no GitHub state written; the three entries for this run's own dispatch record are disclosed as captured while its team job was still in progress.
- No file outside the evaluation lane namespace was modified; `.github/**` was read only; **no gate file was producer-authored** and none exists for either run; frozen bars untouched; no 174k benchmark, falsifier, D2 probe or conditional re-measure run; no serve verdict issued; both DO-NOT-SERVE orders stand; admission stays fail-closed; no human decision raised.

## 8. Audit status and control-plane note

The snapshot is preserved and its missing deliverables are completed under this run's namespace; the tree is independently auditable from committed bytes. Independent audit has not occurred for run 50342982623 (it was never reached; audit job skipped) and has not yet occurred for this run; the next independent auditor should write its own gate file under `results/audit/evaluation/`.

**Control-plane item for the director (recorded, never edited from a lane):** run 50342982623's producer leg was terminated by the 2700 s work quantum at step 6 (rc 78); steps 7 and 9 were skipped and step 10 persisted a partial snapshot (`a67f046c`) with no freeze, no results, no test and no state update. The earlier run 50337940969 failed at audit step 5 with HTTP 403 logs. `.github/**`, the work quantum and the audit job are control-plane scope; this lane records the pattern and does not attempt a repair.

**Author:** `lex-evaluation-producer` (operational-resume run 50351760586).
