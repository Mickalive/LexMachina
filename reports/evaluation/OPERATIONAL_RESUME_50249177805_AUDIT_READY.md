# OPERATIONAL RESUME — snapshot run 50249177805 (executed by run 50255851787)

Lane: evaluation · direction v68 · mode OPERATIONAL RESUME · 2026-12-18

## 1. What stopped the resumed run (log-proven, not inferred)

Run **50249177805** (`Core evaluation dirV68 repair0`, dispatched 07:34:05Z,
conclusion `failure`) failed in its **TEAM job 154980114551** at step
**`Run lane cycle`**. Job-log signature (raw log 376 738 bytes,
sha256 `549bc193d4e0119c116f166830f0cf84e8a9a563a9fe9bc3ee48c9faaa1e5e4a`,
re-fetchable with checkout credentials; only the redacted extract is committed:

- `LEX_OX_ATTEMPT=1/8 quantum=2700s` at 07:34:59Z — first and only attempt;
- `##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2333` at **08:20:01Z**;
- `##[error]Process completed with exit code 78.` at 08:20:03Z;
- **0** model rotations, **0** auth failures, **0** network stalls,
  **0** zero-delta guard hits.

**Root cause:** the producer agent exhausted the 45-minute work quantum while
still in the pre-execution phase. It authored its frozen plan — hypothesis
(`evaluation/OPERATIONAL_RESUME_50249177805_HYPOTHESIS_V1.json`), freeze record
(`..._FREEZE_V1.json`, frozen 08:17:08Z) and the capture instrument
(`evaluation/orchestration_capture_50249177805.py`) — but executed none of it
before the quantum expired. The always-run `Persist team snapshot` step then
published the partial snapshot as `f53cfa63` (08:20:03Z).

**Consequences (the orchestration/validation failure):**
`Validate active MVP producer state` and `Enforce lane write scope` are gated on
team-job success → **skipped**, so the snapshot was published **unvalidated and
un-scope-checked**; `audit` (155001979493) and `integrate` (155001980192) were
**skipped** (needs.team.result != success) → **no audit job ran, no gate file
exists, nothing was accepted, revised or blocked**; `resilience`
(155001978610, success) dispatched this resume. This is an operational fact,
never an audit verdict (factory-wide requirement 20).

**Measured negative result (nested-quote hazard):** the job log contains 10
`Free usage limit reached` occurrences, **0** carrying this job's own local
timestamp — all 10 are the agent printing NESTED predecessor/audit quote text.
Reading them as this job's own quota failure would be a false diagnosis; the
job's own terminal signature is rc 78 quantum expiry. Likewise, the raw log's
3 `ghs_`/`github_pat_` lines are the predecessor agent quoting credential-guard
**source code** (live-token regex hits: 0; exact Authorization hits: 0), and
the raw log is therefore redacted in-process and **never written to disk**.

**Fetch pitfall (preserved negative result):** urllib's redirect handling
re-sends the `Authorization` header to the redirect target and receives
HTTP 403 + a 321-byte JSON body — which silently masquerades as "the log"
(first capture attempt recorded exactly that and was discarded before any
claim). `curl -sL` with `Authorization: <value>` returns the real
302→200 log bytes. The committed signature extract records `http_status=200`,
`raw_log_bytes=376738` and both shas so an auditor can reproduce.

## 2. The frozen H1–H3 pattern, executed unchanged (capture of 50249177805)

The frozen instrument `evaluation/orchestration_capture_50249177805.py`
(committed at f53cfa63, **executed byte-unchanged**) re-fetched GitHub REST
metadata + audit-job log signatures for the nine evaluation runs of this window.
Outputs: `results/evaluation/orchestration/50249177805_github_api/` (23 files,
MANIFEST sha-pinned; no full logs committed; credential written to no file).

Measured (`audit_leg_failure_pattern.json`), **n_runs=9**:

| run | team | audit | failed audit step | skipped after it | quota line | wrapper line |
|---|---|---|---|---|---|---|
| 50201474292 … 50248106584 (9 runs) | success | failure | `Independent audit` | scope+persist | yes (9/9) | yes (9/9) |

- **n_quota_error = 9/9**, **n_wrapper_signature = 9/9**;
- models observed across the 9 audit legs: `mimo-v2.6-flash-free`,
  `big-pickle`, `nemotron-3.5-lightning-free`, `deepseek-v4.1-flash-free`
  (four models → quota condition, not one broken model);
- `cycle/core/evaluation/*/audit` refs existing: **0**; last accept on
  `lab/evaluation`: `ea98384e accept evaluation cycle 40265377500`.

**H1–H3 CONFIRMED from committed bytes** (H2: the audit leg dies on
`Free usage limit reached` → `OpenCode failed without transient/auth signature
(rc=1)` because the message matches neither `AUTH_RE` nor `NETWORK_RE`, so no
rotation/retry). This is an environmental/control-plane defect, not a verdict
(requirement 20).

## 3. H5 restoration (append-only evidence repaired)

Run 50248106584 had overwritten two claim-bearing predecessor files in place.
Executed per the frozen freeze record H5 — **nothing deleted**:

| file | restored (from `a5ccad62`) | clobbered bytes preserved at |
|---|---|---|
| `…/operational_resume_50244280745/verification_50244904988.json` | `24d9099b…` ✓ | `…_clobbered_by_50248106584.json` = `634ee8aa…` ✓ |
| `…/verification_50244904988_post_update.json` | `52d051ba…` ✓ | `…_post_update_clobbered_by_50248106584.json` = `699edf1c…` ✓ |

Record: `results/evaluation/operational_resume_50249177805/restoration_50249177805.json`.

## 4. H4 snapshot verification → `SNAPSHOT_50249177805_VERIFIED_AUDIT_READY`

`results/evaluation/operational_resume_50249177805/verification_50249177805.json`:

- **all freeze pins re-hash** from committed bytes (5 deliverable pins + 7
  protocol pins, hypothesis sha matches the freeze record);
- state twins **byte-identical**, sha `33b8d324…` = the freeze pin;
- `evidence_refs`: 1045 at freeze, **0 duplicates, 0 unresolved**;
- snapshot delta `529aa1ac→f53cfa63`: 3 paths, **all `evaluation/`** (scope clean);
- the clobbering delta `a5ccad62→529aa1ac`: 7 paths, all lane-in-scope by
  path, but 2 are the claim-bearing overwrites repaired in §3;
- v68 item-(1) correction note sha `b10eeb3a…` ✓ **preserved, not re-run**;
- v68 item-(2) precondition gate sha `0866f456…` ✓ → **NOT_YET_DISCRIMINATING**,
  so **no** conditional re-measure, **no** falsifier/D2/174k execution;
- frozen rules re-hash `4457e971…` / `a7452748…` ✓ (**0 frozen edits, 0 bars moved**);
- `accepted_run_id=40258497460`, `cycle_status=COMPLETE`,
  `continue_recommended=false`; posture flags all false; **no serve verdict**.

## 5. State, scope, claim ceiling

- `state/evaluation.json` + `evaluation/state/evaluation.json`: additive stamp
  `operational_resume_50249177805` (style indent=1 enforced byte-style-check
  before write), evidence_refs extended with this run's artifacts, twins
  byte-identical, **0 duplicate / 0 unresolved refs**;
  `state_update_50249177805.json` records before/after shas.
- Contract tests: `tests/evaluation/test_operational_resume_50249177805.py`
  under `evaluation/no_pytest_runner.py` →
  `results/evaluation/orchestration/50255851787_pytest_shim.json`.
- Write scope: this driver writes only under `evaluation/`, `tests/evaluation/`,
  `results/evaluation/`, `reports/evaluation/`, `state/evaluation.json`; the
  workflow's `Enforce lane write scope` step still runs independently after me.
- **Claim ceiling:** operational resume — orchestration diagnosis, frozen-capture
  execution, byte-exact restoration, snapshot verification. No retrieval
  measurement, no frozen-bar movement, no serve verdict, no packet admission,
  no map-versus-ranked-list claim, **no human decision raised**. Both
  DO-NOT-SERVE orders stand. The audit-leg quota failure remains an
  environmental defect, not a verdict about this lane's work.

**Recommendation:** CONTINUE (operational-resume mode only) — the next
discriminating evaluation work is v68 item (2), and only after Core Product
lands the rejection/incumbent leg **and** regenerates the full flagship family;
`continue_recommended=false` until then.

## 6. Test execution record

`python3 -m evaluation.no_pytest_runner --run-id 50255851787 --test-file
tests/evaluation/test_operational_resume_50249177805.py --out
results/evaluation/orchestration/50255851787_pytest_shim.json` →
**SHIM_PASS (10 passed, 0 failed, 0 skipped, 0 unsupported)**, record
`results/evaluation/orchestration/50255851787_pytest_shim.json`
(test file sha256 pinned inside the record; `pytest available: False`
disclosed — the shim is the executed instrument, and the record says it is not
pytest).

Disclosure of this run's own re-executions: phase 1 was executed twice on the
path to the committed record — the first attempt aborted on a credential guard
false-positive (log contained the predecessor's quoted credential-guard SOURCE
CODE, live-token hits 0) and one earlier attempt captured urllib's 403
321-byte error body as if it were the log; both were discarded **before any
claim was published**, and the committed signature extract carries
`http_status=200`, `raw_log_bytes=376738` and raw sha `549bc193…` so the
committed measurement is the real log. The state record was extended by a
second additive pass (3 frozen-input refs omitted by the first list); final
state: 1062 evidence_refs, 0 duplicates, 0 unresolved, twins byte-identical at
sha256 `3ab7bbca…`.
