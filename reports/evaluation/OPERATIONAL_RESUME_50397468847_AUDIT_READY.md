# Evaluation OPERATIONAL_RESUME 50397468847 — audit-ready report (v68)

- **Lane:** evaluation  **Direction version:** 68  **Run:** 50397468847
- **Resumed snapshot:** run 50388500859, head `0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c` (parent `65980df38da13c77f73fb4a5f36351f6172aa74c`, base `1a7723b3478db52729755f5c32abd6abdfdac42c`)
- **Verdict:** `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`
- **audit_status:** `PENDING_INDEPENDENT_AUDIT`

## 1. What the resumed run actually was

Run 50388500859 **did not fail in its producer leg.** Observed from public REST (HTTP 200, captured in `results/evaluation/orchestration/50397468847_github_api/`):

- **team job 155459875503** conclusion=`success`; steps 1–10 all `success` (Run lane cycle 21:08:12Z→22:00:02Z = 3110 s; Validate active MVP producer state, Enforce lane write scope and Persist team snapshot all `success`). Its 3 wrapper annotations (`LEX_NETWORK_STALL`, `LEX_MODEL_AUTH_FAILURE model=opencode/mimo-v2.6-flash-free`, `LEX_MODEL_ROTATE selected=opencode/nemotron-3.5-lightning-free`) were recovered inside the run.
- **audit job 155490217416** conclusion=`failure` at step 5 `Independent audit` 22:01:01Z→22:01:17Z = 16 s with a single generic annotation `Process completed with exit code 1.`; steps 6 and 7 were `skipped`; no audit branch ref exists on origin.
- **integrate 155490902302** `skipped`; **resilience 155490900416** `success`, dispatched THIS run with `resume_from_run_id=50388500859`.

**Failure class:** `FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5` → `NO_VERDICT_NO_GATE_NO_PROMOTION`. The agent-level mechanism is **INFERRED** (job-log endpoint returns HTTP 403 'Must have admin rights to Repository'). Control-plane class: `RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE` (.github is control-plane scope, recorded, never edited).

The workflow's own validations (`Validate active MVP producer state` and `Enforce lane write scope`) both **passed** on the producer snapshot — they are shallow and cannot see the three producer defects below. The independent audit leg is the only gate and it died before writing a gate file.

## 2. Producer defects found in the snapshot (and repaired here)

### 2.1 Accepted FAST-MVP falsification instrument overwritten in place

- `evaluation/minimal_ret_ca_benchmark.py` at parent `65980df3`: sha256 `70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167` (accepted 2-leg falsifier, schema `lex-evaluation-minimal-ret-ca-benchmark/1`, exit codes 0 `BENCHMARK_VALID_NO_FALSIFICATION` / 1 `PRODUCT_FALSIFIED` / 2 `ENVIRONMENT_OR_VACUOUS`).
- At `0ea1dd7e` it was replaced by a 336-line quality probe (sha256 `a4119924078ffda752582c17ca4318963309aaa0d82a154a85a4d7cf10aceb64`) that changes the exit-code/verdict semantics to 0 `QUALITY_BENCHMARK_CLEAN` / 1 `DEFECTS_DETECTED` / 2 `ENVIRONMENT_ERROR`, and **re-types** the frozen D1–D4 predicates instead of importing the accepted `evaluation/counter_evidence_quality_benchmark.py` (sha256 `aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d`).
- **Executable falsification on the producer's own 66-row scan** (`instrument_falsification_50397468847.json`): frozen `classify_verified_row` yields D2=2, D3=0, D4=0 (2 defective rows, 64 sound) — while the replacement's re-typed predicates yield D2=23, D3=25, D4=57 (sum 105, 66 rows flagged, 0 sound).
- The replacement flags the accepted **sound** row `bstger_SK.2023.49` as defective (frozen defects: False; producer flags: True) and reports `sound_decision_id=null`, contradicting accepted 40105794124. Its committed numbers (66 verified / 105 defects / D2 23 / D3 25 / D4 57) are reproduced exactly by its own re-typed predicates — the measurement is an artifact of the wrong predicates, not a product finding.
- It also broke the accepted test `tests/evaluation/test_minimal_ret_ca_benchmark.py` (pre-repair status `IMPORT_ERROR`: the symbols `GEOMETRY_INCUMBENT`, `LABEL_INCUMBENT`, `_leg_summary`, `DEFAULT_OUT_DIR` no longer exist).
- **Repair:** accepted bytes restored from `65980df3` (re-hash `70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167` = expected `70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167`); the replacement is preserved byte-exact at `evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py`; nothing deleted.

### 2.2 `state/evaluation.json` destructively overwritten

- Accepted state (twin `evaluation/state/evaluation.json`, sha256 `d5b3fda4ba83c7e17734652ff3fad1132969542b0a97cc9d6996b0a9da247c48`): 285 keys, 1539 evidence_refs, all resolving.
- As overwritten at `0ea1dd7e` (sha256 `a232720677583e5e2770306b32ae11175e43ed47fdc0662b5f83dda24071fa5d`): 16 keys, 28 refs — 269 keys and 1511 refs dropped (incl. `operational_resume_50385748159`), `evidence_refs_count=1541` contradicting the 28 listed refs, 5 non-resolving refs, and `gate_status=PRODUCT_FALSIFIED` pointing at a prior run's gate path. The twin was left intact.
- Consequence: the predecessor contract test (19/0 at run 50385748159) failed 16/3 pre-repair (`50397468847_prior_contract_prerepair.json`).
- **Repair:** state restored additively from the accepted twin; the overwritten bytes are re-homed at `results/evaluation/state_overwrite_50388500859/state_evaluation_as_written_0ea1dd7e.json`; twin rewritten byte-identical; 0 keys removed, 0 existing keys modified; 50 new refs added; all resolve.

### 2.3 Frozen hypothesis annotation claim was not reproducible from committed bytes

The resumed snapshot's frozen hypothesis H1 asserted the annotations API returned three annotations for job 155450281982 including two wrapper `LEX_*` events, but its committed capture `annotations_155450281982.json` is a 278-byte HTTP 403 rate-limit body. A **live re-query at this resume returns HTTP 200 with exactly those three annotations** (`live_recheck_annotations_155450281982.json`), so the claim is true but was unbacked by the snapshot bytes. The frozen hypothesis is NOT edited; the correction note is `reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md`.

## 3. Snapshot verification

- 48-file manifest: 47/48 byte-exact; the single mismatch is `state/evaluation.json` (manifest recorded the pre-execution sha `d5b3fda4ba83…`; the producer overwrote it to `a23272067758…`).
- 21 frozen pins match at resume start: `True`.
- Origin team ref `cycle/core/evaluation/50388500859/team` = `0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c` (match: True); audit ref = `None` (none); `lab/evaluation` = `ad2568e62a43b13ba5f1f9f095377daaac462c4b` (a sibling pending audit, disclosed, never adopted).
- Producer delta `65980df3..0ea1dd7e`: 35 paths, 0 out of lane scope.

## 4. v68 ordered work items (deliverables verified, not re-derived)

- item (1) report-only correction of record: **ITEM1_UNCHANGED_BYTE_EXACT** (note + companion + standing record hashes unchanged; falsifier NOT re-run).
- item (2) precondition gate: **NOT_YET_DISCRIMINATING** (P1=True, P2=False, P3=False; conditional re-measure NOT executed).
- item (3) standing falsification record: **ITEM3_RECORD_UNTOUCHED** (sha256 `4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e`).
- item (4) report-only: **ITEM4_REPORT_ONLY** (0 frozen edits, 0 bars moved, no serve verdict, no gate authored).
- item (5) no re-derivation of closed work: **ITEM5_HONOURED**.

## 5. Tests (no-pytest shim; pytest is absent in this image)

- Reused multilingual/provenance/audit-correction suite: `{"n_absent": 0, "n_failed": 3, "n_files": 3, "n_passed": 16, "n_skipped": 0, "n_unsupported": 5, "verdict": "SHIM_FAIL"}` — `counts_match_prior=True`. The 3 pre-existing failures are carried forward verbatim, not fixed, not suppressed, not re-baselined.
- Accepted instrument test post-restore: `ACCEPTED_INSTRUMENT_TEST_RESTORED` (import error gone: True); pre-repair it was `IMPORT_ERROR`.
- Predecessor contract test post-restore: `{"n_absent": 0, "n_failed": 0, "n_files": 1, "n_passed": 19, "n_skipped": 0, "n_unsupported": 0, "verdict": "SHIM_PASS"}` (restored to 19/0).
- Own contract test: `tests/evaluation/test_operational_resume_50397468847.py` → `results/evaluation/orchestration/50397468847_pytest_contract.json`.

## 6. Post-validations (this run)

- Workflow state predicate post: `True`; write scope post: `True` (0 out-of-scope paths).
- Evidence refs: 1589 top-level, `ALL_EVIDENCE_REFS_RESOLVE`; nested lists checked: 15.

## 7. Posture, claim ceiling, recommendation

- Posture flags all FALSE: `human_gate_ready=FALSE`, `machine_gate_ready=FALSE`, `owner_decision_required=FALSE`, `packet_admitted=FALSE`, `ready_for_owner_session=FALSE`.
- No frozen bar, rubric, threshold or verdict contract is edited; no serve verdict is issued; **no gate is issued by this lane** (the independent auditor writes the gate). Both DO-NOT-SERVE orders stand.
- **Recommendation:** same-question work stays closed until Core Product lands the v68 P0 rejection/incumbent leg AND regenerates the full 15-bundle flagship family; then execute item (2) under the frozen protocol. No same-question successor cycle is justified before that.
- **Claim ceiling:** operational-resume verification, diagnosis, instrument restoration and bookkeeping only. No quality measurement, no bar movement, no promotion.

## 8. Provenance of this report

- Freeze-first: `evaluation/OPERATIONAL_RESUME_50397468847_HYPOTHESIS_V1.json`, `evaluation/OPERATIONAL_RESUME_50397468847_FREEZE_V1.json`, committed before any claim-bearing execution.
- Instrument: `evaluation/operational_resume_50397468847.py`; machine records under `results/evaluation/operational_resume_50397468847/`.
