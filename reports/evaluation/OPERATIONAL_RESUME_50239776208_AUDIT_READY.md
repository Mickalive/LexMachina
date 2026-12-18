# OPERATIONAL RESUME — evaluation run 50239776208 (direction v68)

**Lane:** evaluation · **Mode:** OPERATIONAL_RESUME (no restart, no overwrite)
**Resumed producer snapshot:** run **50233797072**, team ref `b0762128917c18916ab68dacffe9de2faa62727f`
(HEAD, branch `operational-resume`; published by the always-run `Persist team snapshot` step
after the team job died at rc 78).
**Freeze:** `evaluation/OPERATIONAL_RESUME_50239776208_FREEZE_V1.json` (hypothesis sha256
`5f6b95fe…9169c9`), frozen at `2026-12-18T06:30:23Z` before any claim-bearing instrument of
this run executed.
**Verdict:** `SNAPSHOT_50233797072_VERIFIED_AUDIT_READY` — pre-update
(`results/evaluation/operational_resume_50233797072/verification_50239776208.json`) and
post-update (`.../verification_50239776208_post_update.json`) both `exit_code 0`,
`failed_checks []`.

---

## 1. Why this cycle exists (H1) — orchestration failure, LOG-PROVEN

Run 50233797072 (`Core evaluation dirV68 repair0`, head `8eb365d6…` on main) concluded
**failure**. Its **team job 154929849215** failed at its ONLY failing step, **`Run lane cycle`**
(05:39:25Z → 06:24:30Z); `Validate active MVP producer state` and `Enforce lane write scope`
were **skipped**, while `Clean generated junk` and the always-run `Persist team snapshot`
succeeded and published snapshot `b0762128` **unvalidated and un-scope-checked**. The audit job
`154949189153` and integrate job `154949189963` were **skipped**; resilience job
`154949188338` succeeded and dispatched this resume. No
`cycle/core/evaluation/50233797072/audit` ref and no
`results/audit/evaluation/CYCLE_50233797072_GATE.json` exist.

The team-job log (527,609 bytes / 5,980 lines, sha256
`1a19d44622e25d0b3a408b82f9e50c8f2e46db2c003b74fa22ab49ef2b2a3062`) was fetched in-process with
the checkout credential (never persisted; full bytes not committed, deterministic signature
extract committed). Its final lines are:

```
05:39:26.4629Z LEX_MODEL_POOL size=4 slot=core:evaluation:v68:50233797072 requested=opencode/x-preview-f-free selected=opencode/mimo-v2.6-flash-free index=0   (line 271)
05:39:26.4630Z LEX_OX_ATTEMPT=1/8 quantum=2700s                                                                                                          (line 272)
06:24:28.0404Z ##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400                                                                                 (line 5864)
06:24:30.0433Z ##[warning]Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.                                                (line 5865)
06:24:30.0818Z ##[error]Process completed with exit code 78.                                                                                             (line 5866)
```

**Diagnosis: `TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78` (confidence LOG_PROVEN).**
It is **not** an auditor verdict (no gate file was ever written), not write scope (exit 3), not
MVP-state validation failure (exit 69), not zero-delta repair (rc 67), not a product defect and
not an evaluation-lane defect. The unauthenticated log download returns HTTP 403; recorded in
the capture manifest. Earlier "free usage limit" lines occur only inside nested history quoted
by the transcript; the final team-session exit is the wrapper's 2700 s work-quantum expiry.

**Control-plane items (recorded, never edited — `.github/**` and
`state/model_health.json` are outside this lane's write scope):**

1. `Run lane cycle` is bounded by the wrapper's 2700 s work quantum (rc 78
   `LEX_WORK_QUANTUM_EXPIRED`); `Validate active MVP producer state` and
   `Enforce lane write scope` have no `if: always()` and are SKIPPED on that exit, while
   `Persist team snapshot` always runs and commits/pushes the working tree. A work-quantum
   expiry therefore publishes an UNVALIDATED, UN-SCOPE-CHECKED snapshot. Intended fix:
   make write-scope and producer-state validation fail-closed before persist (or gate persist
   on them), and/or give the agent a wrap-up window before the 2700 s kill.
2. The workflow producer-state guard uses `(.direction_version // -1)` and
   `(.cycle_status // "INITIALIZED")`; jq's `//` treats false/null as absent, a dead guard only
   for those values. Recorded as a control-plane observation only.
3. Because persist runs on failure, an rc-78 snapshot can include a freshly-frozen pack
   alongside an interrupted test file — as happened here: the persisted snapshot contained
   `tests/evaluation/test_operational_resume_50233797072.py` at 8/12 SHIM_FAIL (4 test-side
   failures). This resume repairs the TEST ONLY with recorded before/after and preserves the
   prior SHIM_FAIL record unmodified.
4. Job-log bytes require the workflow checkout credential; future resumes should use the same
   in-process capture pattern (unauthenticated 403 stands).

## 2. Snapshot verified from committed bytes (H2)

| Check | Result |
| --- | --- |
| HEAD == snapshot ref | `b0762128` ✅ |
| State twins byte-identical | `state/evaluation.json` == `evaluation/state/evaluation.json` ✅ |
| evidence_refs | 968 → **1006** after this run's post-update state stamp; **1013** at final pack stage after late refs; `evidence_refs_n == len()`; **0 duplicates** ✅ |
| Nested-refs guard (committed `evaluation/nested_evidence_refs_guard.py`) | **6 unresolved / 0 top-level** = baseline (1904 worktree, 19 cross-lane mount, 2 branch-history, 3 disclosed historical at final) ✅ |
| State-integrity gate | pre **ALL_CHECKS_PASS 14/14**; post **ALL_CHECKS_PASS 16/16**; final **ALL_CHECKS_PASS 16/16** ✅ |
| Write-scope scan | pre and final `SCOPE_CHECK_PASS`, 0 out-of-scope paths, HEAD still the resume base ✅ |
| v68 item-(1) correction note | `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256 `b10eeb3a…5dc48d`, referenced in state, **preserved, not re-derived** ✅ |
| Accepted product gate | `results/audit/evaluation/CYCLE_40258497460_GATE.json` `PASS` / `safe_to_integrate`, `accepted_run_id 40258497460` ✅ |
| Posture flags | `human_gate_ready / machine_gate_ready / ready_for_owner_session / owner_decision_required / packet_admitted` all **FALSE** ✅ |
| Workflow MVP-state validation condition | `direction_version == 68` and `cycle_status != INITIALIZED` ✅ |
| Predecessor pack (`operational_resume_50229837146/`, run 50233797072) | summary / pre / post verification byte-identical to freeze pins; self-hashes match ✅ |
| Frozen rubrics re-hashed (no edit) | `RULES_LABEL.json 4457e971…4608`, `RULES_GEOMETRY.json a7452748…a633`, `counter_evidence_quality_benchmark.py aac86527…53067d` ✅ |

The final pack stage appends the remaining late refs (this report, the run summary, own
contract-test recheck artifacts and post-update guard/gate records) and writes the final
nested-refs guard, integrity gate and write-scope scan; those final-state records are written
after the summary and are not themselves state refs.

## 3. Persistent contract-test defect left by the interrupted run (H3) — repaired TEST-ONLY

`tests/evaluation/test_operational_resume_50233797072.py` was committed at snapshot sha
`745dd7bb…5e95d` with its prior SHIM_FAIL record preserved unmodified at
`results/evaluation/orchestration/50233797072_contract_recheck.json` (sha256
`a39c328d…3b337`, 8 passed / 4 case failures). All four failing assertions were test-side
key/path/object errors against committed bytes (the fourth case carried two wrong assertions,
the second previously masked). Repair v2
(`.../50239776208_contract_repair_record_v2.json`, sha256 `d7519738…8fbc92`) records 5 repairs
R1–R5 with before/after and reconstructs the repaired worktree byte-for-byte from the snapshot
blob + 5 patches (`snapshot_plus_repairs_reproduces_worktree = true`). Worktree repaired sha
`fd0fda0d…a5d2d18`; v2 recheck `50239776208_contract_recheck_50233797072_v2.json`
(**SHIM_PASS 12/0/0**, sha256 `9963f003…a91a3c`); assertions were strengthened, none weakened;
no claim-bearing artifact edited. The draft v1 repair record (`bd17dac4…91176`) and its
recheck (`34b97d34…869fd9`), which mislabelled the pre-repair worktree hash as the snapshot
hash, are preserved unmodified and disclosed in v2's `supersedes_draft_record`.

**Post-state-update recheck** of the repaired predecessor suite:
`50239776208_contract_recheck_50233797072_post_update.json` → **SHIM_PASS 12/0/0**.

`evaluation/run_reused_multiling_prov_tests_50239776208.py` re-executed the already-committed
suites unchanged under the committed `no_pytest_runner` shim (pytest absent in this image; the
shim is an UPPER BOUND — unsupported constructs count NOT-RUN, never passed):

* multilingual/provenance group: **43 pass / 1 fail / 4 unsupported**; all 5 per-file tuples
  **match run 50233797072 exactly** (`prior_50233797072_per_file_all_match: true`, drift `{}`).
* resume-contract group: **67 pass / 6 fail** (pre-existing failures disclosed); the only delta
  versus the prior record is the repaired suite `6/6/0 → 12/0/0`; all other files match.
* F-3B append-only honored: `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json`
  restored to committed bytes `07dff416…3ca0`; the new re-exec output is re-homed as
  `.../50239776208_local_reexec.json` (byte-identical content).

**Own contract test of this run:** `tests/evaluation/test_operational_resume_50239776208.py`
(sha256 `6a0b8698…48548`) → `results/evaluation/orchestration/50239776208_contract_recheck.json`
**SHIM_PASS 12/0/0** (sha256 `f212d05c…0e207`). Its first pass before the post-update
artifacts existed was **SHIM_FAIL** (7/12 cases passed): the 5 case failures were the new
test's own type/key expectations about captured fields (integer `run_id` values, string
`not_a_verdict`, packet root path) and the not-yet-written post-update record; a subsequent
run also exposed one wrapper-exit-code assertion (`instrument_exit_code` is 1 for baselined
`UNRESOLVED_REFS_PRESENT`, not 0), corrected to match the committed guard. The first record is
preserved unmodified at `.../50239776208_contract_recheck_attempt1_SHIM_FAIL.json` (sha256
`d321f8d5…05a3`); re-run after the pack's post stage and assertion fixes gave SHIM_PASS 12/12.

## 4. v68 ordered item (2): CONDITIONAL RE-MEASURE — **NOT_YET_DISCRIMINATING**

Pre-frozen v2 gate (`evaluation/v68_item2_precondition_gate_v2.py`, sha256
`57e052d5…38f2ca`; hypothesis `2df13116…65362fb`, freeze `775e7623…322431b6`) was run on the
current accepted product mount `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3` →
`results/evaluation/v68_item2_precondition_gate/50239776208.json` (sha256
`0866f456…52ca2`), verdict **`NOT_YET_DISCRIMINATING`**, `exit_code 0`, `failed_controls []`;
18/18 pins match before and after:

* **P1 rejection/incumbent leg landed = TRUE** (marker tokens present in
  `product/query/counter_evidence_span.py`, `v68_delivery.status LANDED`).
* **P2 full flagship family regenerated = FALSE** — multiset-superset deficit
  **`server/served`: frozen 4 vs post-repair 3 (deficit 1)**; all other roles satisfied
  (`offline/rent-default` 21 ≥ 11, etc.).
* **P3 packet-of-record 39319405429 non-vacuous = FALSE** — **0 scored counter candidates**
  (`VACUOUS_NO_COUNTER_CANDIDATES`).
* Decision rule `EXECUTE_ITEM2 iff P1 AND P2 AND P3` → **NOT_YET_DISCRIMINATING**.
  **No conditional re-measure, no falsifier, no D2 path-scope probe, no universal-174k
  benchmark, no synthetic stand-in was executed; no bar, rubric, threshold, verdict contract
  or serve posture was touched.**

The v1 gate (`evaluation/v68_item2_precondition_gate.py`, sha256 `9c2b78c8…ed3d2`;
hypothesis `116230f0…ccf5e`; result `results/evaluation/v68_item2_precondition_gate/50233797072.json`,
sha256 `6a40c5e2…da0051a`, `INTEGRITY_FAILURE` on `C1_frozen_family_pins_match`) is preserved
unmodified. Its C1 diagnosis (`.../50233797072_C1_pin_diagnosis.json`, sha256
`7cc8646e…e4008`) shows exactly 1/18 mismatching pin —
`population_FROZEN.mount_state_product_json` (stale hypothesis pin vs moving accepted mount)
— with no decision impact. Re-executing the v1 instrument as written still yields
`INTEGRITY_FAILURE` on that same single pin (`.../50239776208_v1_as_written_reexec.json`, sha256
`5549f3a0…c81c`), reported as measured.

The v2 successor splits C1 BEFORE execution: **C1a execution stability** (pins_before ==
pins_after, both hold) and **C1b hypothesis currency at freeze** (pins hold at freeze, holds);
the decision remains NOT_YET_DISCRIMINATING.

## 5. Standing negatives restated unchanged

LABEL_SOUND **5/65 unmet**, GEOMETRY_SOUND **0/3 unmet**, both **DO-NOT-SERVE** orders stand,
`continue_recommended=false`, `accepted_run_id 40258497460`, `audit_status
PENDING_INDEPENDENT_AUDIT`, F-3B ruling carried forward (restore/re-home of
`results/evaluation/frozen_cache_integrity/39164900837.json` present with its
`_pre_restore` / `_post-restore-9b61dcf8` siblings), frontier-counter-evidence-content-filter
**TERMINATED**. No serve verdict issued, no human decision raised, no posture flag changed.
The v68 item (2) gate stays NOT_YET_DISCRIMINATING until Product lands a 4th post-repair
`server/served` bundle AND packet-of-record `39319405429` carries scored counter candidates.

## 6. Artifacts of this run (all additive)

Freeze/hypothesis · `evaluation/orchestration_capture_50239776208.py` + capture manifest,
run/jobs JSON and team-job signature extract (full 527,609-byte log NOT committed) ·
`evaluation/repair_contract_test_50239776208.py` + v2 repair record/recheck/runlog (+ preserved
draft v1) · `evaluation/run_reused_multiling_prov_tests_50239776208.py` + reuse artifact ·
`evaluation/v68_item2_precondition_gate_v2.py` + v2 hypothesis/freeze/result + v1 re-exec ·
`evaluation/operational_resume_50239776208.py` (pre/post verification) ·
`evaluation/state_update_50239776208.py` (state stamp, canonical nested-refs guard invocation,
integrity gates, write-scope scan) · `evaluation/summary_50239776208.py` +
`results/evaluation/operational_resume_50233797072/*` ·
`tests/evaluation/test_operational_resume_50239776208.py` + own recheck artifacts · this
report · `results/evaluation/v68_item2_precondition_gate/50239776208*.json`.

**Claim ceiling:** operational-resume verification of the persisted snapshot of run 50233797072 —
work-quantum-expiry team-job failure diagnosis from captured log bytes, snapshot byte
integrity, v68 item-(1) preservation, test-only repair of this lane's own contract suite,
suite reuse, and v68 item-(2) precondition reporting (v2 successor gate). No quality
measurement, no frozen-bar result, no serve or human-gate claim.
