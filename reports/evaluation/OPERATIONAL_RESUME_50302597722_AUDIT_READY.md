# OPERATIONAL RESUME - run 50302597722 (snapshot 50297161508) - AUDIT-READY

- **Lane:** evaluation (query-map MVP) - **Direction:** v68 - **Mode:** OPERATIONAL RESUME - **Run:** 50302597722
- **Resumed snapshot:** run **50297161508**, team ref `refs/heads/cycle/core/evaluation/50297161508/team`, head `5b0aa24141d88e9349ce56f4c5418419a420b007`
- **Freeze (committed before any claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_50302597722_HYPOTHESIS_V1.json` (sha256 `4ca6cad9377bb37c15e3360884543aa601d570f304393cd4fb3bf00bd34bef76`) + `evaluation/OPERATIONAL_RESUME_50302597722_FREEZE_V1.json` (sha256 `374b500de1a57e1107ff7e616e25f22aebc42659fd05746e2ffbf448843cfa68`), committed first as `d7fef4432ab637a0355228968f5d9dbd51b2ceaf`
- **Machine verdict:** `results/evaluation/operational_resume_50302597722/verification_50302597722.json` -> `SNAPSHOT_50297161508_VERIFIED_AUDIT_READY`
- **Claim ceiling:** operational-resume diagnosis (root cause **ESTABLISHED** from committed job-log bytes), audit-leg census and deterministic slot reproduction/prediction, snapshot preservation, workflow-validation reproduction, reused-test execution, v68 item-(1)/(2) deliverable verification and additive state closure. No retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision.

## 1. Why run 50297161508 was not promoted (ESTABLISHED, not inferred)

Evidence: `results/evaluation/operational_resume_50302597722/diagnosis_50302597722.json`, built from the five raw
authenticated read-only GitHub REST captures under
`results/evaluation/orchestration/50297161508_github_api/` (written **before** this run's freeze and disclosed
in `pre_freeze_probes_disclosed`; credential bytes never committed; GET only, no GitHub state written).
Credential scan over all five captures: **0 token-shaped matches**; 2 bare `ghs_` occurrences, both literal
pattern text (the workflow's own leak-scanner command at team-log line 4479 and the predecessor's assertion
source at line 3615) - enumerated with line numbers in `verification_50302597722.json -> credential_scan`,
not suppressed.

| fact | value |
| --- | --- |
| run conclusion | `failure` (attempt 1) |
| team job 155141727753 | `success` - all 10 producer steps green, incl. *Validate active MVP producer state*, *Enforce lane write scope*, *Persist team snapshot* (published `5b0aa24141d88e9349ce56f4c5418419a420b007`) |
| audit job 155159375604 | `failure` at step **5 - Independent audit**; steps 6 and 7 `skipped` |
| exit code | `1` (`##[error]Process completed with exit code 1.`) |
| cause named in the log body | `2026-12-18T13:12:54.2361135Z LEX_MODEL_POOL size=4 slot=50297161508 requested=opencode/x-preview-f-free selected=opencode/deepseek-v4.1-flash-free index=3` -> `Free usage limit reached` -> `OpenCode failed without transient/auth signature (rc=1)` |
| gate file | absent (`results/audit/evaluation/CYCLE_50297161508_GATE.json`) |
| audit branch | absent (`refs/heads/cycle/core/evaluation/50297161508/audit`) |
| accept commit | absent on every ref; `origin/lab/evaluation` unchanged at `84ad0cee` |
| defect class | **OPERATIONAL / CONTROL-PLANE** (factory-wide requirement 20) - not an audit verdict, not a product defect, not a human-gate problem |

The root cause is labelled **ESTABLISHED** only because the captured log body names the failing step, the
exit code and the error string verbatim; nothing in that paragraph is inferred.

## 2. NEW this cycle: audit-leg census and pre-registered slot prediction

`results/evaluation/orchestration/50302597722_audit_leg_census.json` (instrument
`evaluation/audit_leg_census_50302597722.py`, run after the freeze):

- The wrapper that actually executes (`origin/main:.github/scripts/run-ox-with-retry.sh`, sha256
  `bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e`) selects a model with
  `MODEL_INDEX = int(sha256(slot)[:8], 16) % pool_len`, where the audit step exports only `LANE`, so the
  audit slot falls back to `GITHUB_RUN_ID`.
- The rule **reproduces the logged index in 3/3 committed audit-job logs** (slots `50201474292` -> 0,
  `50294918476` -> 1, `50297161508` -> 3).
- **3/3 audit legs terminate on the same quota sentence with no retry**, across **three distinct pool
  models** (opencode/deepseek-v4.1-flash-free, opencode/mimo-v2.6-flash-free, opencode/nemotron-3.5-lightning-free); the sentence matches neither `AUTH_RE` nor `NETWORK_RE` of that same wrapper
  (regex test re-executed this run, not quoted).
- **Pre-registered before this run's audit leg exists:** audit slot `50302597722` -> sha256 prefix `6cd5062b` ->
  **index 3 `opencode/deepseek-v4.1-flash-free`**; team slot `core:evaluation:v68:50302597722` -> prefix
  `2b0fb870` -> **index 0 `opencode/mimo-v2.6-flash-free`** (the model this session self-reports). The
  audit-side prediction is falsifiable afterwards from that job's own `LEX_MODEL_POOL` line.
- **Hardening item, recorded never patched:** because the quota sentence triggers neither the retry set nor
  the rotation path, an audit leg dies deterministically instead of rotating to another healthy pool model.
  `.github/**` is control-plane scope: recorded here, edited nowhere.

## 3. v68 ordered-work status (unchanged, re-verified)

1. **Item (1) report-only correction** - `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`
   byte-exact at `b10eeb3a...`; every cited value re-derived in `item1_claim_recheck.json`; companion
   instrument verdict `CORRECTION_NOT_CONFIRMED` published **verbatim** (CC6/CC7 commit-attribution gap
   still disclosed); falsifier **not** re-executed.
2. **Item (2) conditional re-measure** - accepted instrument
   `evaluation/v68_item2_precondition_gate_v2.py` re-executed -> `NOT_YET_DISCRIMINATING`
   (P1 true, P2 false, P3 false; `EXECUTE_ITEM2 iff P1 AND P2 AND P3`). `origin/lab/product` unchanged at
   `fe3e1030`, so the rejection/incumbent leg has not landed and the family is not regenerated
   (server/served deficit 1, packet candidates 0). No falsifier, no D2 probe, no 174k.
3. **Item (3) standing falsification record** - untouched: `PRODUCT_FALSIFIED` on packet-of-record
   `39319405429`.
4. **Item (4) report-only required fixes** - not triggered this cycle.
5. **Item (5) no same-question re-derivation** - honoured: no frozen bench, no D2 profile, no 174k rerun.

## 4. Snapshot preservation (H1)

`snapshot_verification.json` -> `SNAPSHOT_50297161508_PRESERVED`: all **30** snapshot paths resolve at
`5b0aa24141d88e9349ce56f4c5418419a420b007`, are sha-stable across two in-run recomputations, match the freeze record, sit inside the
evaluation-lane write scope, and none is inside `.github/**`, `results/audit/**` or
`evaluation/frozen_bars/**`. The only paths this run rewrites are the two disclosed state twins, via the
additive pass below. Nothing was restarted.

## 5. Workflow validations reproduced offline (H4)

- **State validation (exit 69):** `test -s state/evaluation.json` + the `jq` direction/cycle predicate quoted
  from `origin/main:.github/workflows/core-lane.yml` -> **PASS** before and after the state pass
  (`state_validation_50302597722_pre_state_pass.json`, `..._post_state_pass.json`; `jq` is absent in this image, so
  the identical expression was evaluated against the same bytes and recorded verbatim for re-run).
- **Write scope (exit 3):** `git status --porcelain -uall` against the allow-list
  `evaluation/* tests/evaluation/* results/evaluation/* reports/evaluation/* data/evaluation/* state/evaluation.json`
  -> **PASS** (`write_scope_50302597722_pre.json`, `write_scope_50302597722_final.json`), 0 out-of-scope paths.

## 6. Reused tests under the documented no-pytest shim (H7)

`results/evaluation/orchestration/50302597722_pytest_shim.json`: **25 passed / 3 failed / 5 unsupported** across 4 files
(pytest is absent: `No module named pytest`). The failures are **negative results, preserved and identical
to run 50297161508**:

- `test_full_evaluation_proves_benchmark_invalidity` - `input pin drift before/after execution + control failure` (successor-invalid);
- `test_check_provenance_on_the_committed_tree_does_not_re_derive` (successor-invalid);
- `test_evidence_refs_exist` - missing predecessor capture dir `results/evaluation/orchestration/50277477502_github_api`;
- `test_frozen_benchmark_tests_pass` - `No module named pytest`.

5 fixture-dependent cases are reported `UNSUPPORTED` and counted as NOT-RUN. This run's own contract test
`tests/evaluation/test_operational_resume_50302597722.py` is **9/9 PASS**. No predecessor test file changed sha.

## 7. State closure (H8)

Additive pass only: 235 -> **241** keys, 1165 -> **1196** evidence_refs, **0 keys removed, 0 refs removed, 0 duplicates**, both twins byte-identical at
`a66a8e6018a0a925ef4f46f4a282ffd4110306bebf60a5d74f6cc6636ed6cd7f`. `accepted_run_id` stays `40258497460`, `cycle_status` stays `COMPLETE`,
`direction_version` stays `68`, and all five posture flags stay **false**. `resume_chain` appended with this
run's namespaced stamp; predecessor keys are preserved as `prior_*_before_50302597722`.

## 8. Not done, and why

No universal-174k rerun; no falsifier / D2 probe / item-(2) re-measure (gate not satisfied); no
`.github/**` edit; no re-dispatch; no gate file authored; no GitHub state written; no credential byte
committed; no serve verdict; `owner_decision_required` stays false.

## 9. Carry forward

1. **Control-plane (recorded, never patched by a lane):** treat `Free usage limit reached` as a rotation
   trigger (dedicated `QUOTA_RE`, or drop a quota-exhausted model from `healthy_models[]` at probe time).
2. **Item (2)** stays gated on Core Product landing the rejection/incumbent leg **and** regenerating the
   full flagship family.
3. **Promotion of this snapshot** requires this run's audit leg to succeed and an
   `accept evaluation cycle 50302597722` commit on `lab/evaluation` - both halves of factory-wide requirement 4.
   This report asserts neither; `audit_status = PENDING_INDEPENDENT_AUDIT`.

---
*Posture: human_gate_ready=false, machine_gate_ready=false, packet_admitted=false,
ready_for_owner_session=false, owner_decision_required=false.*
