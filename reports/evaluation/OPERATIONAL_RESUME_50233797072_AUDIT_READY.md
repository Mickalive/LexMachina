# OPERATIONAL RESUME — evaluation run 50233797072 (direction v68)

**Lane:** evaluation · **Mode:** OPERATIONAL_RESUME (no restart, no overwrite)
**Resumed producer snapshot:** run **50229837146**, team ref `3815f35521ff4667299aca75c7ac76a488d067c1`
(branch `operational-resume` → `refs/heads/cycle/core/evaluation/50229837146/team`)
**Freeze:** `evaluation/OPERATIONAL_RESUME_50233797072_FREEZE_V1.json` (hypothesis sha256
`0b44790d3f8947f434a4d7d8cfbbaecce65b4add9dcf2a6bfebbf990da25b6c1`), written before any
claim-bearing instrument of this run executed.
**Verdict:** `SNAPSHOT_50229837146_VERIFIED_AUDIT_READY` — pre-update
(`results/evaluation/operational_resume_50229837146/verification_50233797072.json`) and
post-update (`.../verification_50233797072_post_update.json`) both `exit_code 0`, `failed_checks []`.

---

## 1. Why this cycle exists (H1) — now LOG-PROVEN, not annotation-inferred

Run 50229837146 concluded **failure** although its **team job 154917013374 succeeded**
(05:08:23Z→05:37:30Z; every step success, including `Validate active MVP producer state`,
`Clean generated junk`, `Enforce lane write scope` and `Persist team snapshot`, which pushed
snapshot commit `3815f355`). Its **audit job 154929357097 failed at its only failing step,
`Independent audit`**; `Enforce audit scope and read gate` and `Persist audit snapshot` were
**skipped**, the integrate job was **skipped**, and resilience job 154929782188 **succeeded**
and dispatched this resume. No `cycle/core/evaluation/50229837146/audit` ref and no
`results/audit/evaluation/CYCLE_50229837146_GATE.json` exist.

**This cycle's new evidence class:** failed audit-job **log bytes are retrievable** with the
workflow checkout credential (302 → signed blob → 200), superseding the "logs unavailable
unauthenticated (403)" limitation every earlier resume had to record as unsatisfiable. The
unauthenticated 403 itself still stands and is recorded in the capture manifest.

Captured verbatim (`results/evaluation/orchestration/50233797072_github_api/audit_job_154929357097_run50229837146.log`,
sha256 `2e06930b650747203c338e5b8831fb7663c3af4e73ea67e9ea30419278b9bad4`):

```
05:38:16 bash .github/scripts/run-ox-with-retry.sh run --model "$LEX_MODEL" --agent independent_auditor
05:38:16 LEX_MODEL_POOL size=4 slot=50229837146 requested=opencode/x-preview-f-free selected=opencode/deepseek-v4.1-flash-free index=3
05:38:22 Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.
05:38:32 OpenCode failed without transient/auth signature (rc=1)
05:38:32 ##[error]Process completed with exit code 1.
```

The **identical signature** on the previous audit leg (run 50226896931, job 154916407440,
log sha256 `5ea4b496bc2b5d43b9ebcb86f0e44006050fe54b497b51276300f5a39c7c62d1`):
`selected=opencode/nemotron-3.5-lightning-free index=1`, same `Free usage limit`, same `rc=1`.

**Diagnosis: `AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT` (confidence LOG_PROVEN).**
It is **not** an auditor verdict (no gate file was ever written, so no `REVISE`/`BLOCKED` can be
claimed), not write scope (exit 3), not MVP-state validation (exit 69), not zero-delta repair
(rc 67), not work-quantum expiry (rc 78), not a product defect and not an evaluation-lane defect.
`Free usage limit` does not match the wrapper's transient NETWORK_RE signature, so no retry runs.
Factory-wide requirement 20 applies verbatim: a provider death is not a verdict.

**Control-plane items (recorded, never edited — `.github/**` and `state/model_health.json` are
outside this lane's write scope):**

1. The audit-leg model pool comes from `state/model_health.json healthy_models`, but a PASS probe
   does not guarantee agent-session quota: two consecutive audit legs died on the free-usage limit
   for two **different** healthy-listed models (nemotron-3.5-lightning-free 05:07:36Z,
   deepseek-v4.1-flash-free 05:38:22Z). Intended fix: health probe exercising a real session, or
   excluding quota-blocked models.
2. Audit-leg selection is `sha256(run_id) mod 4` over the healthy pool; for slot `50233797072`
   the index is **1 → `opencode/nemotron-3.5-lightning-free`**, the model already shown
   quota-limited at 05:07:36Z. **This run's audit leg is therefore exposed to the same class**;
   recorded as exposure, not edited away.
3. Future resumes should capture job logs with the checkout credential in-process (as
   `evaluation/orchestration_capture_50233797072.py` does) instead of treating the unauthenticated
   403 as an unsatisfiable barrier. The credential is never persisted; GitHub's own `***` masking
   is intact in the committed log bytes (verified: no `ghs_`/`github_pat_` material).

## 2. Snapshot verified from committed bytes (H2)

| Check | Result |
| --- | --- |
| HEAD == snapshot ref | `3815f355` ✅ |
| State twins byte-identical | `state/evaluation.json` == `evaluation/state/evaluation.json` ✅ |
| evidence_refs | 946 → **964** after this run's additive stamp; `evidence_refs_n == len()`; **0 duplicates** ✅ |
| Nested-refs guard (committed `evaluation/nested_evidence_refs_guard.py`) | **6 unresolved / 0 top-level** = baseline (1716 worktree, 19 cross-lane mount, 2 branch-history, 3 disclosed historical) ✅ |
| State-integrity gate (pre-update) | `ALL_CHECKS_PASS` **13/13** ✅ |
| Write-scope scan | `SCOPE_CHECK_PASS`, 0 out-of-scope paths, HEAD still the resume base ✅ |
| v68 item-(1) correction note | `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256 `b10eeb3a…5dc48d`, referenced in state, **preserved, not re-derived** ✅ |
| Accepted product gate | `results/audit/evaluation/CYCLE_40258497460_GATE.json` `PASS` / `safe_to_integrate`, `accepted_run_id 40258497460` ✅ |
| Posture flags | `human_gate_ready / machine_gate_ready / ready_for_owner_session / owner_decision_required / packet_admitted` all **FALSE** ✅ |
| Workflow MVP-state validation condition | `direction_version == 68` and `cycle_status != INITIALIZED` ✅ |
| Predecessor pack (50229837146 ← 50226896931) | summary `1a2d2dc6…d5cbe7` / post-update record `11304d72…eb9a4a` byte-identical to freeze pins; its claimed self-hashes all match ✅ |
| Frozen rubrics re-hashed (no edit) | `RULES_LABEL.json 4457e971…4608`, `RULES_GEOMETRY.json a7452748…a633`, `VERDICT_CONTRACT.json b9cdb894…f414c` ✅ |

Predecessor claim-bearing artifacts were read-only inputs; nothing was edited to make a check pass.

## 3. v68 ordered item (2): CONDITIONAL RE-MEASURE — **NOT_YET_DISCRIMINATING**

The committed instrument `evaluation/v68_item2_precondition_gate.py` (sha256 `9c2b78c8…ed3d2`)
was re-executed against the current accepted product mount (`fe3e1030`) →
`results/evaluation/v68_item2_precondition_gate/50233797072.json`:

* **P1 rejection/incumbent leg landed = TRUE** (marker tokens present in
  `product/query/counter_evidence_span.py`, `v68_delivery.status LANDED`).
* **P2 full flagship family regenerated = FALSE** — multiset-superset deficit
  **`server/served`: frozen 4 vs post-repair 3 (deficit 1)**; all other roles satisfied.
* **P3 packet-of-record 39319405429 non-vacuous = FALSE** — **0 scored counter candidates**
  (`VACUOUS_NO_COUNTER_CANDIDATES`).
* Decision rule `EXECUTE_ITEM2 iff P1 AND P2 AND P3` → **NOT_YET_DISCRIMINATING**.
  **No falsifier, no D2 path-scope probe, no universal-174k benchmark, no synthetic stand-in
  was executed; no bar, rubric, threshold, verdict contract or serve posture was touched.**

**Instrument control `C1_frozen_family_pins_match` failed and is diagnosed, NOT repaired**
(`results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json`):
exactly **1 of 18** pins mismatches — `population_FROZEN.mount_state_product_json`, the product
mount's `state/product.json` sha256 pinned when hypothesis
`V68_ITEM2_PRECONDITION_GATE_48875118218` was frozen. The product lane has legitimately advanced
through accepted cycles since; every frozen **family bundle** pin, the frozen `RULES_LABEL`
digest and the accepted instrument digest still match byte-for-byte, and pins_before == pins_after
(during-execution stability holds). C1 conflates execution stability with hypothesis-pin currency
against a moving accepted mount. Editing C1 after seeing the result would be the post-hoc control
change the protocol forbids, so the instrument is left untouched; the sanctioned fix (a NEW
hypothesis/freeze pair under a named run id re-pinning the current accepted mount, with the
C1 split stated BEFORE execution) is recorded as this lane's next instrument item. **Decision
impact: none** — P2 and P3 are each independently false, so the frozen rule yields
NOT_YET_DISCRIMINATING either way. The instrument's `INTEGRITY_FAILURE` verdict is reported
**as measured** and is not re-labelled as a pass or as a decision.

## 4. Reused test evidence (H4)

`evaluation/run_reused_multiling_prov_tests_50233797072.py` re-executes the lane's
ALREADY-COMMITTED suites unchanged under the committed `no_pytest_runner` shim (no pytest in this
image; the shim is an UPPER BOUND — unsupported constructs count NOT-RUN, never passed):

* multilingual/provenance group: **43 pass / 1 fail / 4 unsupported** — per-file tuples
  **match run 50229837146 exactly** (`prior_50229837146_per_file_all_match: true`, drift `{}`).
* resume-contract group: 61 pass / 7 fail (see disclosure).
* F-3B append-only honored: `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json`
  restored to committed bytes `07dff416…3ca0`, re-exec output re-homed as
  `…/50233797072_local_reexec.json` (byte-identical content).

**Pre-existing failures (disclosed, never edited to pass):**
`test_mount_provenance_gate.py` 8 pass / 1 fail / 4 unsupported (standing);
`test_state_preservation_guard.py` stale run-identity;
run-bound stamp fixtures / snapshot-diff baselines in
`test_operational_resume_50206893193 / 50214784018 / 50217553813 / 50223369084 / 50229837146`
(each asserts `git diff <its own snapshot head>` contains nothing but state files, which becomes
false once its own snapshot is committed — structural, pre-existing);
plus this run's own contract file failing on its FIRST pass only because the state update,
post-update records and final gates did not exist yet at that moment (ordering), re-run after
the pack completed.

## 5. Standing negatives restated unchanged

LABEL_SOUND **5/65 unmet**, GEOMETRY_SOUND **0/3 unmet**, both **DO-NOT-SERVE** orders stand,
`continue_recommended=false`, `accepted_run_id 40258497460`, `audit_status
PENDING_INDEPENDENT_AUDIT`, F-3B ruling carried forward (restore/re-home of
`results/evaluation/frozen_cache_integrity/39164900837.json` present with its
`_pre_restore` / `_post-restore-9b61dcf8` siblings), frontier-counter-evidence-content-filter
**TERMINATED**. No serve verdict issued, no human decision raised, no posture flag changed.

## 6. Artifacts of this run (all additive)

Freeze/hypothesis · `evaluation/orchestration_capture_50233797072.py` + capture manifest and the
two audit logs · `evaluation/operational_resume_50233797072.py` (pre/post verification) ·
`evaluation/run_reused_multiling_prov_tests_50233797072.py` + reused-test artifact ·
`evaluation/state_update_50233797072.py` (state stamp, canonical nested-refs guard invocation,
integrity gates, write-scope scan, C1 diagnosis) ·
`tests/evaluation/test_operational_resume_50233797072.py` · this report ·
`results/evaluation/operational_resume_50229837146/*` ·
`results/evaluation/v68_item2_precondition_gate/50233797072*.json`.

**Claim ceiling:** operational-resume verification of the persisted snapshot of run 50229837146 —
orchestration-failure root cause from log bytes, snapshot byte integrity, v68 item-(1)
preservation, v68 item-(2) precondition reporting, test-suite reuse. No quality measurement, no
frozen-bar result, no serve or human-gate claim.
