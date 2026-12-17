# Operational resume 50165849789 — snapshot of 50162312530 verified audit-ready

- Lane: **evaluation** · direction: **v68** · mode: **OPERATIONAL RESUME**
  (persisted producer snapshot `1f9f8a1d` of run 50162312530 preserved
  byte-for-byte; nothing restarted, nothing of the prior pack overwritten)
- Resumed snapshot: `cycle/core/evaluation/50162312530/team` @ `1f9f8a1d`
  (deliverable: operational resume of 50158548544)
- Verdict: **SNAPSHOT_50162312530_VERIFIED_AUDIT_READY** ·
  item-(2) disposition on the current mount: **NOT_YET_DISCRIMINATING**
  (P1 landed, P2 false, P3 false — unchanged from the resumed pack)
- Result: `results/evaluation/operational_resume_50165849789/verification.json`
  (sha256 `2ff23624…`; `verification_replication.json` `b35e67ed…` identical
  excluding `generated_at_utc`/`elapsed_s`; freeze `ee59a185…`, instrument
  `d83707dc…`, hypothesis `e995dbe8…`, contract test `f4d4e37d…`, API manifest
  `fbeb9d1f…`, local repro manifest `d63fce9a…`)
- No falsifier re-run, no 174k benchmark, no frozen bar moved, no serve verdict.

## 1. Orchestration diagnosis (O5) — where the chain actually failed

Diagnosed from **public GitHub API job records** (read-only, unauthenticated;
35 captures pinned by sha256 in
`results/evaluation/orchestration/50165849789_github_api/MANIFEST.json`).
O5 **14/14 checks true**.

For run **50162312530**:

| job | id | conclusion |
|---|---|---|
| team | 154688367105 | **success** (all steps, incl. "Persist team snapshot") |
| audit | 154699931889 | **failure** — the only failed step is **"Independent audit"** (exit code 1) |
| audit · "Enforce audit scope and read gate" | — | skipped |
| audit · "Persist audit snapshot" | — | skipped |
| integrate | 154700622448 | skipped |
| resilience | 154700619447 | success ("Recover failed chain and wake supervisor") |

The audit job's check-run carries exactly **one** failure annotation,
`Process completed with exit code 1.` (`.github` line 123). The job-logs
endpoint returns **HTTP 403** unauthenticated
(`audit_job_logs_50162312530_http_status.txt`), so **no production log line is
read and the exact error is not asserted**. `origin/lab/evaluation` is unmoved
at `84ad0cee` and **no audit ref exists** for 50162312530 → promotion never
landed (correct fail-closed outcome). The team job's check-run also carries a
`LEX_ZERO_DELTA_REPAIR` failure annotation while the job conclusion is success;
recorded as an observation, not interpreted (job-level conclusion and step list
are the verdict-relevant facts).

## 2. Failure-mode taxonomy (O6) — three separable modes, none verdict-bearing

O6 **10/10 checks true**. Across the pinned captures:

| mode | signature | sampled |
|---|---|---|
| **A** team-leg | exit **76** `LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass before agent work is dispatched.` | **8** annotations / 8 runs (50133490734, 50138001249, 50139273533, 50140863193, 50154792429, 50155114507, 50155330588, 50155556784) |
| **B** team-leg | exit **78** `LEX_WORK_QUANTUM_EXPIRED seconds=2700` | **1** run (50117208367) |
| **C** audit-leg | exit **1**, **only** `Process completed with exit code 1.`, no wrapper `::error::` | **3** runs (50155721607 product, 50159545593, **50162312530**) |

**Local, read-only reproduction** of the audit invocation
(`results/evaluation/operational_resume_50165849789/local_audit_leg_repro/`,
8 steps, outputs pinned in `REPRO_MANIFEST.json` `d63fce9a…`), run in a
throwaway worktree at `origin/lab/evaluation` with `origin/main`'s
`AGENTS.md`/`.opencode/agents` overlay:

- **B** faithful wrapper run with the **team** slot key
  `core:evaluation:v68:50165849789` → **rc=0**, model selected `mimo-v2.6-flash-free`.
- **C** faithful wrapper run with the **audit** slot key `50165849789`
  (the wrapper falls back to `GITHUB_RUN_ID` for the audit leg) → **rc=0**,
  model selected `nemotron-3.5-lightning-free`. The two legs hash **different**
  slot keys and can therefore resolve **different models** — recorded as
  hardening item CP-3, not as a cause.
- **D** `opencode run --model <unknown>` → **rc=1**,
  `Model unavailable: …`. Probing the pinned wrapper's own regexes
  (`reference_wrapper_origin_main_c8b4e9e9.sh`, sha `c8b4e9e9…`):
  `AUTH_RE` expects `Model is unavailable`/`model is unavailable` (**no match**),
  `NETWORK_RE` (**no match**) → the wrapper prints
  `OpenCode failed without transient/auth signature (rc=1)` and `exit 1`
  **with no `::error::` annotation**, which is exactly mode C's signature.
- **E–H** direct probes of the historical pool-2 models
  (`muse-ember-1.1-free`, `subq-savant-1.4-free`) and of two current pool models
  (`big-pickle`, `deepseek-v4.1-flash-free`) all returned **rc=0** — mode A is a
  **health-gate race**, consistent with `state/model_health.json` recording
  `NO_TOOL_CAPABLE_FREE_MODEL` at `2026-12-17T20:38:07Z` and
  `FREE_MODEL_POOL_ACTIVE` (4 models) by `21:26:32Z`.

**What is NOT established:** the error actually raised in production. Job logs
are HTTP 403 unauthenticated, so step D is a *candidate mechanism that matches
the observed annotation signature*, not a proven cause. No gate verdict exists
for any of these runs: the audit never wrote one, so no snapshot was rejected
either. O6 never affects the verdict.

Re-dispatch context (reported only): **149 unique** core-lane run records
captured across two pages — **145 failure, 0 success, 2 in progress, 2 queued**;
**85** evaluation runs with an **84-run newest-first failure chain**; the
accepted state on `lab/evaluation` already says `continue_recommended=false`.

## 3. Snapshot pack verification (H1–H3) — recomputed from bytes

- `cycle/core/evaluation/50162312530/team` == `1f9f8a1d` == snapshot HEAD;
  subject names run 50162312530; the committed snapshot state stamps
  `proposed_run_id`/`github_run` 50162312530 → **durable delta persisted**;
  `origin/lab/evaluation` == `84ad0cee` (unmoved), **no audit ref**.
- The 50162312530 pack is internally sound, re-derived not quoted: verdict
  `SNAPSHOT_50158548544_VERIFIED_AUDIT_READY`, exit 0, all 10 controls true,
  `failed_controls=[]`, replication identical excluding timestamp/elapsed;
  freeze pins (hypothesis `8f713b50…`, instrument `2d014d2d…`, test
  `f3d0d208…`, runner `8d000dc9…`, API manifest `9d11830e…`) match the files on
  disk; the chain-pack pins one hop back (verification `77e47db6…`,
  replication `1ca1d017…`, hypothesis `d91b5e1e…`, freeze `31a26509…`,
  instrument `1dda184e…`, test `36ee249b…`, runner `9a596dad…`) all match.
- **Every sha256 prefix the prior report cites resolves to committed bytes**
  (23 distinct prefixes, `07dff416…` resolving to its 6 byte-identical
  re-homed copies), including its own claims `43f2ca66…`, `ed4964fe…`,
  `2d014d2d…`, `8f713b50…`, `f3d0d208…`, `8d000dc9…`, `9d11830e…`,
  `f2c334d5…`, `fa35584e…`.
- Reused-test totals match the report claim (66/2/4 overall; groups
  **43/1/4** and **23/1**), prior 50158548544 per-file all-match is true, the
  disclosure clobber is restored to committed bytes `07dff416…`, the
  state-integrity gate shim is `SHIM_PASS`, and the post-update recheck returns
  the same verdict with H1–H3 all pass; `state_integrity_post_update` all-pass.
- Both state files pre-update: **503 and 410** evidence refs, all resolving,
  no duplicates, posture flags false.

## 4. v68 item-(2) precondition on the current mount (H4)

Recomputed with the frozen definitions of cycle 48875118218 (accepted
instrument `aac86527…`, `RULES_LABEL` `4457e971…`); agrees by value with the
resumed pack's H4.

| precondition | result | evidence |
|---|---|---|
| P1 rejection/incumbent leg landed | **true** | leg markers present |
| P2 full flagship family regenerated | **false** | frozen-family multiset set-relation still deficient (never totals) |
| P3 packet-of-record non-vacuous | **false** | 0 scored counter candidates |

Disposition **NOT_YET_DISCRIMINATING**: the conditional re-measure is not
executed, no synthetic stand-in, no re-run of the standing falsification.

## 5. Reuse (contract + integrity shims; multilingual verified, not re-executed)

- **Resume-contract group: 33 passed / 1 failed**
  (`50165849789_resume_contract_pytest_shim.json` `d3be9902…`): this run's
  contract file **10/10**, 50162312530's **9/9**, 50158548544's **9/9**; the one
  failure is the pre-existing snapshot-relative assertion in
  `test_operational_resume_50157230929.py` (5/1), the same environment-scoped
  failure disclosed in the prior two reports. **Disclosed, not repaired.**
- **State-integrity gate shim: 2 passed / 0 failed / 10 unsupported NOT-RUN**
  (`SHIM_PASS`, `a9a7c4ea…`).
- **Multilingual/provenance suites were verified from their pinned artifact,
  not re-executed** (`f2c334d5…`, totals 43/1/4, per-file identical to
  50158548544): the committed runner writes a fixed output path, and re-running
  it would overwrite a prior claim-bearing result — forbidden. Counts are a
  shim upper bound (pytest absent; unsupported constructs NOT-RUN).

## 6. Freeze amendment (disclosed, preserved, not silently fixed)

The first execution of the frozen instrument returned **exit 2 /
INTEGRITY_FAILURE** with failed controls `C10`, `C11` — caused by two defects in
the verifier's own file-path table (`P_PRIOR_VERIF_REL` pointed one pack too
far back; the chain-pack pins were compared against the wrong pack), **not** by
the pack under verification. Both artifacts are preserved:
`OPERATIONAL_RESUME_50165849789_FREEZE_V1_ATTEMPT1.json` (`5c9500dd…`) and
`verification_attempt1_prefix_table_defect.json` (`dfb0eb24…`), with the exact
correction recorded in
`OPERATIONAL_RESUME_50165849789_FREEZE_AMENDMENT_V1.json`. **No hypothesis
claim, expected value, sha prefix, threshold, decision rule, posture flag or
frozen bar was changed**; the success rule in the live freeze is byte-identical
to the attempt-1 freeze. Attempt 2 (`d83707dc…`) returned the verdict above with
0 failed controls, and the post-update recheck reproduces it.

## 7. State hygiene

Both state files are updated by `evaluation/state_update_50165849789.py`:
only this run's artifacts are appended (562 and 469 refs after update, all
resolving, no duplicates),
`proposed_run_id`/`github_run` advance to 50165849789, **`accepted_run_id` does
not advance** (still 40258497460), `continue_recommended=false`, and all posture
flags stay false (`packet_admitted`, `machine_gate_ready`, `human_gate_ready`,
`owner_decision_required`, `ready_for_owner_session`). Both DO-NOT-SERVE orders
stand. Post-update integrity:
`results/evaluation/operational_resume_50165849789/state_integrity_post_update.json`;
re-executing the pinned instrument on the final tree
(`verification_post_update_recheck.json` `1c2a58d4…`) returns the same
AUDIT_READY verdict with H1–H3 all pass.

## 8. Recommendation: PIVOT_WITHIN_MISSION (loop-break) + control-plane items

The resumed snapshot deliverable is complete and audit-ready, so another
resume of this chain has no discriminating purpose: v68 item (5) forbids a new
same-question cycle that re-derives closed work, and item (2) stays gated off
(P2 false). `continue_recommended=false`.

**Control-plane hardening items (`.github/**` is out of this lane's write
scope — recorded here and in lane state, never edited):**

- **CP-1** the audit leg exits 1 with **no `::error::` annotation** on the
  wrapper's no-signature fallback, and job logs are HTTP 403, so the production
  error cannot be diagnosed; annotate the fallback path
  (`::error::LEX_AGENT_FAILED rc=$rc`) and grant the audit job log read access.
- **CP-2** the model-health gate is racy: a transient `healthy=false` fails the
  team job in ~1 s with exit 76; retry/backoff or pin the health snapshot at
  chain start.
- **CP-3** team and audit hash **different** model slot keys
  (`core:<lane>:<dirv>:<run_id>` vs bare `GITHUB_RUN_ID`), so the two legs can
  resolve different models; unify the key and surface `LEX_MODEL_POOL` in the
  job summary.
- **CP-4** the resilience job re-dispatches resumes without consulting
  `continue_recommended=false`, sustaining the loop.

Recommended director action: stop re-dispatching this resume chain and either
(a) repair the audit-leg invocation (CP-1), (b) move the lane to discriminating
work that does not depend on Product's missing server/served bundle (e.g. the
already-frozen 24-cell retrieval cache benchmark), or (c) commission a fresh
freeze of the item-(1) correction against the current accepted product head.

## Claim ceiling

One narrow operational claim: the 50162312530 snapshot deliverable is complete
and audit-ready, its non-promotion is explained at API level (team job succeeded
and persisted; audit job failed inside the agent step, wrote no gate, so no
verdict exists; the resilience job re-dispatched this run), the three observed
core-lane failure modes are separable by their annotations with a locally
reproduced candidate mechanism for the unannotated exit-1 class, and the v68
item-(2) precondition disposition on the current mount is NOT_YET_DISCRIMINATING
under frozen definitions. No product-quality, serve, packet-admission,
label-soundness or human-gate claim; **no claim about the exact production error
behind the audit-leg exit 1**; this run is PENDING_INDEPENDENT_AUDIT with
`accepted_as_evidence=false` until a gate PASS and an `accept evaluation cycle
50165849789` commit exist on `origin/lab/evaluation`.
