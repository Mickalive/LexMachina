# Operational Resume — Evaluation Run 50433486525 (resuming 50432451181 snapshot)

- Lane: `evaluation` (direction v68)
- This run: `50433486525` (operational resume, resuming persisted snapshot of run `50432451181`)
- Resumed producer snapshot: run `50432451181` (persisted team snapshot `e643cf9b52c90fbaf253242f374564521ba24e89`, parent `b317f438c6c602b6c1b14a1149565605cf297411`, prior resume parent `4dfd094b3c487d98f127dfda436a78b77daaf8df`)
- Freeze-first record: `evaluation/OPERATIONAL_RESUME_50433486525_HYPOTHESIS_V1.json` (sha256 `f6282288…`) and `..._FREEZE_V1.json` (sha256 `e9a7594e…`), committed at `bc6d27aa43ef28c246f01363dc22d0d81aa42520` **before** any claim-bearing lane measurement of this run. The freeze record pins **35** files with zero mismatches and lists the frozen snapshot delta paths; pre-freeze public-REST observations are disclosed inside both records.
- Source of orchestration facts: public GitHub REST API (unauthenticated, read-only) — `results/evaluation/orchestration/50432451181_github_api/` and `results/evaluation/orchestration/50429163967_github_api/`; job logs are HTTP 403 unauthenticated and were **not** read, so in-step details are labelled INFERRED.
- Inherited census: `results/evaluation/orchestration/core_lane_audit_leg_census_50433486525/census24.json` (byte-for-byte copy of the prior resume's frozen census, sha256 `f604eb6c…`; **never re-sampled**)
- Machine records: `results/evaluation/operational_resume_50432451181/`

## 1. Orchestration / validation failure diagnosis (run 50432451181)

**Verdict: the producer cycle itself completed and the run's failure is a genuine lane write-scope violation at workflow step 9, caused by the out-of-lane root script `resume_report.py`; the snapshot was then persisted by step 10 because that step is `if: always()`.**

### Established facts (committed public-REST capture)

- Run `50432451181`: `conclusion=failure`, event=`workflow_dispatch`, head_sha=`823fd698795c2a2e00dd64f2f0d10b4eba390e6b`, snapshot commit `e643cf9b` added by step 10.
- **team job** `155609054623`:
  - steps 1–8 (setup, checkout, validate base, mount accepted peers, install, **Run lane cycle**, **Validate active MVP producer state**, clean generated junk) → **success**
  - step **9 Enforce lane write scope → failure**, with check-run annotations `lane crossed protected scope:` (`.github`) and `Process completed with exit code 3.`
  - step **10 Persist team snapshot → success** (`if: always()`), persisting `e643cf9b`
- **audit job → skipped**, **integrate → skipped**, **resilience → success** (dispatched this operational resume).
- Snapshot delta `b317f438..e643cf9b`: **10 added files**; 9 are lane-scoped, **1 is out-of-lane: root `resume_report.py`** (sha256 `0c07b46b…`). No frozen bar and no prior claim-bearing artifact is modified.

### Mechanism

The workflow's step-9 guard (`git status --porcelain -uall` filtered against the lane allow-list, from `origin/main:.github/workflows/core-lane.yml`, workflow sha256 `2bd0f49f2eb877abf4a8e080f15586168d773b780c3a531bd9bb05995efed1e1`, recorded and never edited) exits 3 when any observed path is outside `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/`, `state/evaluation.json`, `evaluation/state/evaluation.json`, `data/evaluation/`. This resume re-executes that predicate literally against the snapshot delta: it returns **FAIL** with out-of-scope path `['resume_report.py']` (`write_scope_50433486525_pre.json` → `snapshot_50432451181_step9_reproduction`), reproducing the observed exit 3. After this run's committed byte-exact relocation of `resume_report.py` into the lane namespace, the working-tree scope check returns **PASS**.

**INFERRED, not established:** that the step-9 error body named `resume_report.py` specifically. The annotation bodies do not contain the path and job logs are HTTP 403 unauthenticated and were not read; the snapshot delta makes `resume_report.py` the only out-of-lane candidate.

### Prior run 50429163967 — true diagnosis (supersedes stale snapshot artifacts)

The snapshot's stale template report and JSONs claimed an `rc-78` quantum expiry diagnosis for run `50429163967`. That was **FALSE**: the rc-78 event belonged to earlier run `50424126605`. From committed public REST (`results/evaluation/orchestration/50429163967_github_api/MANIFEST.json`):

- Run `50429163967` (`head_sha=e25f1c5c…`, conclusion `failure`): **team job `155598038390` all steps success**; **audit job `155608450237` step 5 `Independent audit` FAILED** with annotation `Process completed with exit code 1.` (`.github` line 76), steps 6 `Enforce audit scope and read gate` and 7 `Persist audit snapshot` skipped; **integrate skipped**; **resilience success** and dispatched run `50432451181` as this operational resume. Its snapshot commit is `b317f438` (`snapshot_50429163967` report/artifacts were stale copies of the `50424126605` cycle and are quarantined below).

### Reproduction of the workflow predicates (this run)

| workflow step | command (from `origin/main:.github/workflows/core-lane.yml`, sha `2bd0f49f…`, recorded never edited) | result |
|---|---|---|
| 7 Validate active MVP producer state | `jq -e --argjson dirv 68 '(.direction_version // -1) == $dirv and (.cycle_status // "INITIALIZED") != "INITIALIZED"' state/evaluation.json` | exit 0 (`state_validation_50433486525_{pre,post,final}.json`, `passed=true`) |
| 9 Enforce lane write scope | `git status --porcelain -uall` classified against the lane allow-list | `verdict=PASS`, `n_out_of_scope=0` (`write_scope_50433486525_{pre,post,final}.json`); snapshot-delta reproduction `verdict=FAIL` with `resume_report.py` before relocation |

Inherited 24-run census (never re-sampled) reads: 20 team-success runs all show audit step-5 fast-fail, 4 team failures all with audit skipped, integrate skipped 24/24. The census excludes runs `50429163967` and `50432451181`; both are separately captured from public REST above.

## 2. Snapshot integrity verification (`e643cf9b`)

- Delta definition: `b317f438..e643cf9b` (persisted team snapshot of run 50432451181) — **10 added paths, 9 lane-scoped, 1 out-of-lane (`resume_report.py`)**, 0 under `evaluation/frozen_bars/` (`snapshot_analysis_50432451181.json`; `delta_all_lane_scoped=false` recorded honestly).
- Claim-bearing byte-stability across the delta holds for all probed records (prior audit-ready reports, v68 bypass-correction note, standing falsification record, all three frozen bars): `claim_bearing_byte_stability_all_hold=true`.
- State at the snapshot: twins byte-identical at `c00ac08e0c2b7e511ca80037a77fb594e1c7885e85880feafe96afaf880f0ccc`, `evidence_refs_n == len(evidence_refs) == 1899`, **0 missing refs**, `cycle_status=COMPLETE`, `direction_version=68`, `continue_recommended=false`. No state repair was required beyond this run's additive update; prior D-A/D-B bookkeeping repairs remain untouched (`evidence_refs_added_count_50422558661` = 6 with the 7-entry list retained and provenance block present).
- **Defects found in the snapshot (honest negative findings):**
  1. `resume_report.py` — out-of-lane root script causing the step-9 write-scope failure. Relocated byte-exact by `git mv` to `results/evaluation/_scratch_namespaced/50432451181/resume_report.py` (sha256 `0c07b46b…` unchanged).
  2. Four stale/mislabeled verification artifacts carrying prior-cycle run ids and the false rc-78 diagnosis for 50429163967:
     - `reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md` (sha256 `6abb6a30…`)
     - `results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json` (sha256 `64c044fe…`)
     - `results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json` (sha256 `f34d20b3…`)
     - `results/evaluation/operational_resume_50429163967/write_scope_50424126605_final.json` (sha256 `186f0994…`)
     All four were quarantined byte-exact under `results/evaluation/_quarantine_namespaced/50432451181/`; originals are not deleted, no historical report bytes were overwritten, and a `RELOCATION_NOTICE.md` marks the old directory. Full provenance: `results/evaluation/operational_resume_50432451181/RELOCATION_RECORD.json` (`preserved_byte_exact=true`, `originals_deleted=false`, `benchmark_artifacts_untouched=true`).
- Valid completed retrieval/counter-authority benchmark artifacts of run 50432451181 were **not relocated and not rerun**; see §3.

## 3. Retrieval / counter-authority benchmark artifacts of 50432451181 (verified, NOT rerun)

`results/evaluation/operational_resume_50432451181/retrieval_benchmark_verification_50433486525.json` — 10 checks, 0 failed, `verification_only=true`, `benchmark_rerun=false`, `frozen_edits=false`:

- All five artifact bytes match the freeze pins and the snapshot bytes.
- Combined record: schema `lex-evaluation-retrieval-ca-benchmark/1`, `run_id=50432451181`, `verdict=BENCHMARK_VALID_NO_FALSIFICATION`, `exit_code=0`, `falsification_proven=true`, elapsed `14.625s`.
- Served baseline leg: label `5/65 = 0.076923` `LABEL_UNSOUND`; geometry `de 6 / fr 5 / it 5` `GEOMETRY_UNSOUND`.
- Hostile geometry leg: `FAIL_REGRESSION` regressing `de + fr`.
- Blanked evidence leg: `FAIL_REGRESSION`, `0 supported`.
- Outcome fingerprint is **identical** to prior accepted run `40175266143.json` (bundle shas, packet dir, verdicts, counts, regressions), matching the previously accepted benchmark record without executing the benchmark again.

## 4. Verification battery (re-executed, all green)

| record | result |
|---|---|
| `state_integrity_gate_50433486525_{pre,post,final}.json` | `ALL_CHECKS_PASS`, `n_failed=0` (11 checks) |
| `nested_evidence_refs_50432451181_{pre,post,final}.json` | `ok=true`, `n_missing=0`, counter matches length, twins identical |
| `state_validation_50433486525_{pre,post,final}.json` | `passed=true` (workflow step-7 predicate) |
| `write_scope_50433486525_{pre,post,final}.json` | `verdict=PASS`, 0 out-of-scope paths (workflow step-9 predicate); snapshot step-9 failure reproduced `FAIL` with `resume_report.py` |
| `test_shim_50433486525_{post,final}.json` | `SHIM_PASS` — 13 passed / 0 failed / 0 skipped / 15 unsupported under `evaluation/no_pytest_runner.py` (pytest absent in the producer image) |
| `reused_test_comparison_50433486525.json` | `same_counts=true` vs accepted predecessor resume 50429163967 (13/0/15 identical; no test weakened or skipped) |
| `item2_gate_execution_50433486525.json` + `results/evaluation/v68_item2_precondition_gate/50433486525_recheck.json` | instrument `evaluation/v68_item2_precondition_gate_v2.py` re-hashed and **unmodified**, verdict identical to priors |
| `frozen_pins_50432451181.json` | all pins present and matching (`all_match=true`) |
| `test_shim_contract_50433486525.json` | contract test for this operational resume, `SHIM_PASS` |

No `SHIM_FAIL` pre-state exists for this run and that absence is disclosed rather than manufactured: the inherited D-A defect was already repaired by the predecessor resumes, so the shim battery starts green.

## 5. NAMED CORRECTION OF RECORD

This resume issues a **NAMED CORRECTION OF RECORD** for the four false/stale snapshot artifacts described in §2:

1. `reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md` falsely stated that run 50429163967 failed by `rc-78` quantum expiry and cited snapshot `efd859b9`; **the actual failure was audit job step 5 `Independent audit` exit 1** (team job all steps success; integrate skipped; snapshot `b317f438`).
2. `results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json` described delta `3dc59e06..efd859b9` with prior run ids; it does not describe `e643cf9b`.
3. `results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json` and `write_scope_50424126605_final.json` claimed prior-cycle producing/resumed run ids (50424126605 / 50429163967 / 50424126605) and a PASS write-scope record that did not include `resume_report.py`.

All four bytes are preserved unchanged in quarantine; they are superseded by `results/evaluation/operational_resume_50432451181/diagnosis.json` and this report.

Carried forward, not re-derived (published by prior accepted resumes and re-hashed here):

| pin | correct sha256 (re-hashed this run) |
|---|---|
| `evaluation/frozen_bars/RULES_LABEL.json` | `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608` |
| `evaluation/frozen_bars/RULES_GEOMETRY.json` | `a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633` |
| `evaluation/frozen_bars/VERDICT_CONTRACT.json` | `b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c` |

All three are present, match the freeze record, and no frozen file was written by this run.

## 6. v68 ordered items (re-verified, byte-hash based)

| Item | Status | Evidence |
|---|---|---|
| (1) Report-only correction of the superseded bypass clause | PRESENT, byte-stable | `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256=`b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d` — `item1_claim_recheck_50433486525.json`; **the falsifier was not re-run** |
| (2) Conditional re-measure ONLY if Product lands the rejection/incumbent leg + full-family regeneration | **NOT_YET_DISCRIMINATING** (P1 true, P2 false, P3 false) — instrument re-hashed, unmodified, verdict identical to priors | `results/evaluation/v68_item2_precondition_gate/50433486525_recheck.json`, wrapper `item2_gate_execution_50433486525.json`; `conditional_remeasure_executed=false`, `falsifier_rerun=false`, `universal_174k_benchmark_rerun=false` |
| (3) Standing falsification record untouched | UNTOUCHED | `results/evaluation/counter_authority_falsify_v68/68.json` sha256=`4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e` — `item3_record_check_50433486525.json` |
| (4) Three non-blocking required fixes of `CYCLE_39965089504_GATE.json` reported-only where quoted | NOT_TRIGGERED (this report quotes none of those counts) | `item4_report_only_50433486525.json` |
| (5) No same-question re-derivation | NO_REDERIVATION | `item5_no_rederivation_50433486525.json` — no frozen bench, no D2 profile, no bypass diagnosis re-derived |

Product-facing precondition status remains: P1 landed, P2 false (full 15-bundle family not regenerated), P3 false (packet-of-record counter-vacuous), so the conditional re-measure stays closed.

## 7. Posture

- `cycle_state = PENDING_INDEPENDENT_AUDIT`; **no gate exists and this producer does not author one**; no audit branch, no promotion claimed.
- All posture flags FALSE: `serve_ready=false`, `owner_gate=false`, `human_gate=false`, `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`, `serve_verdict_issued=false`; `continue_recommended=false`.
- No frozen bar, rubric, threshold or verdict contract edited; no serve verdict issued; no 174k benchmark rerun; no benchmark rerun; no human decision raised anywhere.
- Claim ceiling: operational-resume diagnosis, relocation and verification only — no product capability claim, no new benchmark claim.

## 8. Recommendation

**CONTINUE (operational)** — same-question scientific work stays closed until Core Product lands the v68 P0 rejection/incumbent leg **and** regenerates the full flagship family; then execute the ordered item-(2) conditional re-measure under the frozen protocol. This snapshot is audit-ready: the 50432451181 failure is correctly diagnosed as a step-9 lane write-scope violation from the out-of-lane root `resume_report.py` (relocated byte-exact), the mislabeled stale artifacts are named, quarantined and superseded, the valid retrieval benchmark work is verified without rerun, and both workflow predicates are reproduced.
