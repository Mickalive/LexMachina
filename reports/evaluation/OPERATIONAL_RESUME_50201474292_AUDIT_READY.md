# OPERATIONAL RESUME — run 50206893193 (snapshot of run 50201474292) — AUDIT-READY

**Lane:** evaluation · **Direction version:** 68 · **Mode:** OPERATIONAL RESUME
**Resumed snapshot:** run `50201474292`, team ref `origin/cycle/core/evaluation/50201474292/team` = `e63f5d0f17c1acd7086cda1ac2b8c23e4f2e33b9`
**Lab head (unmoved):** `origin/lab/evaluation` = `84ad0cee2119a6f8f287efd4e1f76849000eead6`
**Verdict of this run:** `SNAPSHOT_50201474292_VERIFIED_AUDIT_READY` (exit 0, no failed hypothesis, no failed control)
**Audit status:** `PENDING_INDEPENDENT_AUDIT` — `accepted_as_evidence=false`. This pack can **never** satisfy factory-wide requirement 4 for `50201474292` or for any chain run.

> **Claim ceiling.** This is an operational-verification pack. It proves (a) the provider-quota root cause of run `50201474292`'s audit leg from the audit job's own log bytes, (b) that the snapshot's completed work still verifies from committed bytes without re-executing any benchmark, and (c) that no snapshot artifact was altered. It is **not** new benchmark evidence, scores no frozen bar, issues no serve verdict, and leaves every posture flag false.

---

## 1. Root cause of the orchestration/validation failure (H1)

Run `50201474292` (workflow_dispatch, run_number 36725, head_sha `8d31467a7cc87393fb7bec746d87e30c3af95ff6`, run_attempt 1) concluded **failure**. Pinned captures in `results/evaluation/orchestration/50206893193_github_api/` (all HTTP 200, manifest sha `829f9963…`) show:

| job | id | window (UTC) | conclusion | detail |
|---|---|---|---|---|
| team | 154823657648 | 01:29:17 → 02:06:37 | **success** | every step success incl. `Validate active MVP producer state`, `Enforce lane write scope`, `Persist team snapshot`; **0 annotations** |
| audit | 154840767345 | 02:06:56 → 02:07:59 (**63 s**) | **failure** | only failed step `Independent audit`; `Enforce audit scope and read gate` + `Persist audit snapshot` **skipped**; 1 annotation: `Process completed with exit code 1.` (`.github` line 72) |
| integrate | — | — | **skipped** | downstream of the audit leg |
| resilience | — | 02:08:02 → 02:08:12 | success | dispatched this resume `50206893193` |

**Exact production error — read from the audit job's own log bytes (HTTP 200, authenticated capture):**

```
02:07:42.0649267Z LEX_MODEL_POOL size=4 slot=50201474292 requested=opencode/x-preview-f-free selected=opencode/mimo-v2.6-flash-free index=0
02:07:42.0649975Z LEX_OX_ATTEMPT=1/8 quantum=2700s
02:07:46.8634497Z Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.
02:07:57.0816135Z OpenCode failed without transient/auth signature (rc=1)
```

**Root cause:** an audit-leg **provider free-usage quota** death. The independent-auditor session was killed by `Free usage limit reached` two tool calls in, 63 s into the audit job, before any gate could be written. The producer leg of the same run was fully green.

**Class:** factory-wide **requirement 20 — PROVIDER QUOTA / ORCHESTRATION** — *not* an audit verdict, *not* a product defect, *not* a benchmark defect, *not* a human-gate problem, *not* a model-pool health problem (pool was healthy: 4 models, `last_checked_run 50205615651`).

**Distinct from the predecessor's failure:** run `50200808488` failed its **own team job** at `Enforce lane write scope` (exit 3, producer-authored auditor-namespace files). Run `50201474292` **passed** that guard and died one leg later on provider quota — two different failure classes in the same chain.

**Improvement over earlier packs:** predecessor packs could only record *"mode-C bare exit 1, job logs HTTP 403 unauthenticated"*. The job-log endpoint returns **HTTP 200 under the workflow token**, so the exact production error is now read from bytes rather than inferred. (A first capture attempt without the cross-host redirect fix returned 403 for the log endpoints only; the fix drops the `Authorization` header on GitHub's 302 to blob storage, exactly like curl's default — recorded in `evaluation/orchestration_capture_50206893193.py`.)

**Requirement-4 status of 50201474292:** **NOT ACCEPTED** — no `refs/heads/cycle/core/evaluation/50201474292/audit` ref exists and `results/audit/evaluation/CYCLE_50201474292_GATE.json` exists in no worktree and no git ref. The snapshot is evidence-of-work, never accepted evidence.

---

## 2. What was verified (H2) — from committed bytes, no benchmark re-executed

Record: `results/evaluation/operational_resume_50201474292/verification.json`

* **16/16 expected pins re-hash byte-identically**, including the predecessor's report `3d6ed24c…`, its verification records `2ed1cb57…` / `77b6a156…`, its hypothesis `29ef78d7…`, instrument `7fc85a44…`, state updater `69d8cb7c…`, the committed benchmark record `4fd30226…`, its reproduction record `10239eeb…`, the correction note `b10eeb3a…`, the standing falsifier `fd25345b…`, the two producer-authored audit-namespace files `aee32921…` / `d8e3b29c…`, this run's capture manifest `829f9963…` and both frozen rubrics `4457e971…` (RULES_LABEL) / `a7452748…` (RULES_GEOMETRY).
* **Reproduction equality:** the predecessor's recorded reproduction still equals the committed benchmark record field-by-field (verdict `BENCHMARK_VALID_NO_FALSIFICATION`, exit 0, `falsification_proven=true`, and all three legs' exit codes / verdicts / label + geometry payloads equal). Classification: `OPERATIONAL_VERIFICATION_REPRODUCTION` re-derived from committed bytes — direction v68 item (5): repeating the frozen bench is operational, never new evidence, so **the bench itself was NOT re-executed**.
* **Predecessor verdicts:** both `verification.json` and `verification_post_update_recheck.json` of `50200808488` read `SNAPSHOT_50200808488_VERIFIED_AUDIT_READY`, exit 0, `failed_hypotheses=[]`.
* **Fresh accepted-gate re-runs on the committed tree:** `evaluation.state_integrity_gate` → `ALL_CHECKS_PASS` (11 checks, 0 failed); `evaluation.nested_evidence_refs_guard` → 6 unresolved / **0 top-level unresolved**, exactly the predecessor's disclosed baseline (`6 / 0`), i.e. no new unresolved ref introduced.
* **Snapshot state bookkeeping recomputes:** `evidence_refs_n == len == 764`, twins byte-identical, stamped `github_run 50201474292`, `direction_version 68`, posture all false.

---

## 3. Preservation (H3)

`git diff --name-status e63f5d0f` for this run:

* **0 snapshot files modified, deleted or renamed** — the only permitted modifications, the two sanctioned state copies, had not yet been written at first execution.
* **0 out-of-scope files added** — every path added since the snapshot sits inside the lane write scope (`evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/`, `state/evaluation.json`, `data/evaluation/`), transcribed from `origin/main:.github/workflows/core-lane.yml`.
* All snapshot files still present; `origin/lab/evaluation` unmoved at `84ad0cee`; snapshot head is an ancestor of this run's head.

Two disclosed harness defects of this run's **own** instrument were found by execution and corrected under a freeze amendment (§7); both attempt records are preserved, never deleted.

### 3.1 Side effects detected and reversed (recorded, not hidden)

The post-state-update verification pass caught **two live side effects of this run** and both were fixed, re-verified and preserved as records:

1. **Neighbour-sweep replay-record rewrite (repeat of the incident already recorded by run 50201474292).** Importing `tests/evaluation/test_operational_resume_50189253107.py` re-executes that run's instrument as a live import, which rewrote its own committed record `results/evaluation/operational_resume_50189253107/replay_50185398798_verification.json` (`ref_sources.lab_evaluation: "local" → "captured_remote_refs"`, one `diff_paths_observed` entry dropped; 6 insertions / 10 deletions). Detected by H3 (3 modified paths instead of 2), restored byte-for-byte with `git checkout e63f5d0f -- <path>` (restored sha `b2ec9993…` == snapshot blob sha), recorded in `results/evaluation/operational_resume_50201474292/side_effect_incident_replay_record_restored.json`. **No bytes lost, no frozen or claim-bearing file edited; the suite is not re-run after restoration.** The failing neighbour test itself stays recorded as a negative result.
2. **A mis-cited record path in this run's own state block.** The nested-refs guard went 6 → 7 unresolved because the state updater cited `…_pytest_shim_predecessor_50196463343.json` while the shim wrote `…_pytest_shim_test_operational_resume_50196463343.json` — a self-inflicted cited-but-missing path, exactly the defect class O6 exists to detect. Fixed in the updater (and its detail text corrected: the 50196463343 pin was **already red at the snapshot**, measured pre-update at 7 passed / 1 failed, not turned red by this run's stamp advance); guard re-run → **6 unresolved / 0 top-level**, the predecessor baseline. Record: `results/evaluation/operational_resume_50201474292/negative_guard_7_vs_6_mis_cited_record.json`.

The failing pass that caught both is preserved as `verification_post_update_attempt1_failed.json` (`INTEGRITY_FAILURE`, `failed_hypotheses=[H2,H3]`); the corrected post-update recheck passes with `modified_or_deleted_snapshot_files` = exactly the two state files.

---

## 4. v68 ordered work — status

| # | item | status this run |
|---|---|---|
| 1 | report-only bypass-clause correction | **VERIFIED, NOT RE-RUN.** `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` re-hashes at `b10eeb3a…`; the standing falsifier `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` (`fd25345b…`) is preserved and **not re-executed**. Superseding explanation of record remains bundle `8b5b08dd` (`counter_evidence_span.applied=true`, `n_selected=0`, `pivot_absent`). |
| 2 | conditional re-measure iff Product landed rejection/incumbent leg AND full family regenerated | **NOT_YET_DISCRIMINATING.** Frozen precondition gate re-run on the current accepted product mount `fe3e1030`: **P1 true, P2 false, P3 false** → frozen rule `EXECUTE_ITEM2 iff P1 AND P2 AND P3` yields NOT_YET_DISCRIMINATING; **no conditional re-measure executed**, no synthetic stand-in. The gate's own verdict is `INTEGRITY_FAILURE` on the single stale frozen input pin `mount:state/product.json` (expected `5638e579…` pinned at mount `b8190ef9`, actual `31100e10…` at `fe3e1030`; 17/18 pins match, before==after) — **recorded, never smoothed, nothing frozen re-frozen.** Record: `results/evaluation/v68_item2_precondition_gate/50206893193.json`. |
| 3 | standing falsification record | **UNCHANGED.** No falsifier, d2 probe or D2 profile re-executed this run. |
| 4 | required fixes, report-only | **REPORT-ONLY.** §8. |
| 5 | no new same-question cycle re-deriving closed work | **HELD.** No benchmark, no falsifier, no 174k rerun; verification re-derived from committed bytes only. |

---

## 5. Orchestration chain (O5, reported only)

| run | team | audit | integrate | class | requirement 4 |
|---|---|---|---|---|---|
| 50198420080 | success | failure at `Independent audit` (bare exit 1; logs 403 in that pack) | skipped | provider/quota-class | NOT accepted |
| 50200808488 | **failure** at `Enforce lane write scope` (exit 3) | skipped | skipped | producer write-scope violation | NOT accepted |
| 50201474292 | **success** (scope guard PASS, snapshot `e63f5d0f`) | **failure** at `Independent audit` (`Free usage limit reached`, rc=1) | skipped | provider quota (req. 20) | NOT accepted |
| 50206893193 | this operational resume | — | — | — | PENDING_INDEPENDENT_AUDIT |

None of the chain runs has both halves of requirement 4 (audit-branch gate **and** an `accept evaluation cycle <run_id>` commit), so none is accepted evidence. Note `results/audit/evaluation/CYCLE_50200808488_GATE.json` exists as a **producer-authored self-check proposal with no audit branch** — a gate file alone is not a gate of record.

## 6. Claim corrections in the snapshot (O6, reported only)

All repository paths cited by `reports/evaluation/OPERATIONAL_RESUME_50200808488_AUDIT_READY.md` resolve, **0 unexpected missing**. Three non-path tokens are classified and excluded rather than silently dropped: the git-ref shorthands `refs/heads/cycle/core/evaluation/50200808488/{audit,team}` and the product-mount pin name `mount:state/product.json`. The two paths its §5 documents as absent on purpose (`results/evaluation/retrieval_counter_authority_benchmark/50200808488.json`, `reports/evaluation/RETRIEVAL_CA_BENCHMARK_50200808488.md`) remain absent. **No new miscited path is introduced by this pack; originals untouched.**

## 7. Freeze-first chain and disclosed amendments

1. **Freeze** `evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json` (sha `58bb67c9…`) pinned before any claim-bearing execution: hypothesis `0f5d0e33…`, instrument `c7c7c35c…`, test `57eadaf3…`, capture manifest `829f9963…`, snapshot head `e63f5d0f…`. Committed as `5be9cec5` *before* the instrument's first run. No frozen bar, rubric, threshold, predicate or verdict contract was created, edited or moved.
2. **Amendment** `evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_AMENDMENT_V1.json` (sha `85911a4b…`) — the freeze file itself was **not edited**. Two harness defects of this run's own instrument, both discovered by execution, both confined to reported-only/preservation bookkeeping:
   * **Attempt 1** (`verification_attempt1_h3_scope_bug.json`, exit 2, `failed=["H3"]`): H3 compared `git diff --name-only` against a two-entry allow-list and misclassified this run's own freeze-first additions as preservation violations. Fixed by parsing `--name-status` and splitting added vs modified/deleted/renamed; modifications must still be exactly the two state files (never relaxed), and an **added** assertion requires every addition to be inside the lane write scope.
   * **Attempt 2** (`verification_attempt2_o6_extractor_false_positive.json`, exit 0 but O5/O6 reporting `all_pass=false`): O5 used gate-**file** existence as requirement-4 half I (true for the producer-authored gate of `50200808488`), and O6's regex over-matched three non-path tokens. Fixed by requiring audit-ref **and** gate file, plus disclosed token classification.
   * Net effect: assertions added, **0 removed**; both corrections make the pack **stricter**, never looser. `success_rule_frozen` byte-identical; both rubric shas unchanged.

## 8. Required fixes — report only (item 4)

1. **Audit leg needs a quota-reliable model or a quota-aware retry.** `Independent audit` died on `Free usage limit reached` with `LEX_OX_ATTEMPT=1/8` because the retry script treats `rc=1` without a transient/auth signature as final. Either the pool should exclude exhausted models for the audit leg, or a provider-quota signature must be retryable. *(Control plane `.github/**`: recorded, never edited from this lane.)*
2. **The v68 item-(2) precondition gate's frozen input pin `mount:state/product.json` is stale** (`5638e579…` pinned at mount `b8190ef9` vs `31100e10…` now). The gate reports `INTEGRITY_FAILURE` while its precondition triple still reads true/false/false. Whoever owns the freeze should re-pin it; this lane does not touch frozen inputs.
3. **The audit job's `always()`-guarded persist can publish after a failed check** — already recorded by predecessor packs; unchanged.
4. **pytest is still absent in the producer image** (standing disclosure); the lane continues to run its tests through `evaluation/no_pytest_runner.py`, which counts unsupported constructs as NOT-RUN, never passed.

## 9. Test execution (pytest ABSENT — shim run, honest counts)

Records: `results/evaluation/orchestration/50206893193_pytest_shim*.json`; summary `results/evaluation/operational_resume_50201474292/test_execution_summary.json`.

| suite | verdict | detail |
|---|---|---|
| `tests/evaluation/test_operational_resume_50206893193.py` (this pack) | **SHIM_PASS** | 10 passed, 0 failed, 0 unsupported (first run was 9/10: the contract test requires the literal token `PROVIDER` in this report; the report was amended to name the class **PROVIDER QUOTA / ORCHESTRATION** — a report correction, never a test weakening: no assertion removed or relaxed) |
| `test_nested_evidence_refs_guard.py` | SHIM_PASS | 2 passed, 2 fixture tests UNSUPPORTED/NOT-RUN |
| `test_state_integrity_gate.py` | SHIM_PASS | 2 passed, 10 fixture tests UNSUPPORTED/NOT-RUN |
| `test_benchmark_retrieval_counter_authority.py` | SHIM_PASS | 5 passed, 1 UNSUPPORTED/NOT-RUN |
| `test_state_preservation_guard.py` | SHIM_FAIL | **pre-existing**: `test_root_and_lane_state_carry_the_same_run_identity` hard-pins `accepted_run_id=40159747851` and `github_run='40258497460'` (string); both already false on snapshot `e63f5d0f`. Other tests PASS. **Not edited** — weakening a frozen contract test is forbidden. |
| `test_operational_resume_50196463343.py` | SHIM_FAIL | **pre-existing at snapshot**: pins run identity to 50198420080/50196463343; already red on `e63f5d0f` (stamped 50201474292). 7 other assertions pass. **Not edited.** |
| `test_operational_resume_40094203248.py` | SHIM_FAIL | pre-existing (needs `run_identity_history`, direction 67, `accepted_run_id='40084716045'`) |
| `test_operational_resume_50189253107.py` | SHIM_FAIL | pre-existing control-plane drift (3 checks read only `origin/main:.github` + a pinned record) |

Negative results are preserved as evidence; no failing test was edited, skipped or deleted.
**Totals: 8 suites run — 4 SHIM_PASS, 4 SHIM_FAIL, 0 failing tests new this run, 0 tests edited, 0 skipped or deleted.** Neighbour suites were executed *before* the state update (run stamps still `50201474292`), so every neighbour failure is attributable to the snapshot or to a pre-existing pin, not to this run's stamp advance. Full detail: `results/evaluation/operational_resume_50201474292/test_execution_summary.json`.

## 10. State bookkeeping

`evaluation/state_update_50206893193.py` writes **both** `state/evaluation.json` and `evaluation/state/evaluation.json` byte-identically, additively: run stamps → `github_run=proposed_run_id=50206893193`, `resumed_run_id=50201474292`, `direction_version=68`; `accepted_run_id` **stays 40258497460** (both halves re-read this run: `results/audit/evaluation/CYCLE_40258497460_GATE.json` gate `PASS` / `safe_to_integrate=true` in tree, accept commit `64208e15` ancestor of lab head — the recorded reasoned non-advance stands; reversing it would be a silent re-adjudication); `evidence_refs_n` recomputed **764 (snapshot) → 805** (de-duplicated, `n == len`, all refs resolve); `audit_status=PENDING_INDEPENDENT_AUDIT`; `cycle_status` unchanged; `continue_recommended=false`; all posture flags false. Every self-check in `results/evaluation/operational_resume_50201474292/state_integrity_post_update.json` is true (twins byte-identical, counts consistent, baseline keys preserved, `accepted_run_id_advanced=false`).

## 11. Standing negatives — unchanged, preserved verbatim

* `LABEL_SOUND` **not met: 5/65 = 0.076923** · `GEOMETRY_SOUND` **not met: 0/3** · both **DO-NOT-SERVE** orders stand.
* `PACKET_ADMITTED`, `MACHINE_GATE_READY`, `HUMAN_GATE_READY`, `READY_FOR_OWNER_SESSION` all **false**.
* Comparative map-vs-ranked-list measurement: **half vacuous** (0 scored counter candidates).
* Defective bundles: **4 of 5** (D2 2, D3 2, D4 1); the single sound row is `bstger_SK.2023.49`.
* Counter-authority yield negative (2 of 4 frozen questions) stands; nothing is quoted as a measurement of Core Product's counter channel.
* v67 bypass clause remains superseded as an explanation by bundle `8b5b08dd`.

## 12. Control-plane observations — recorded, never edited

1. Audit-leg provider quota kills the auditor session mid-run (req. 20) — §1.
2. Retry script treats `rc=1` without a transient/auth signature as final, so `1/8` attempts never happen for this class — §8.1.
3. `always()`-guarded persist can publish after a failed check (predecessor observation, unchanged).
4. Job logs are reachable with the workflow token; earlier packs recorded 403 because their environment had no token — capture script documents this.

**No `.github/**` file, no frozen bar, rubric, threshold, predicate or verdict contract was created, edited or moved by this run. No serve verdict was issued. No human decision was raised. No posture flag changed.**

---

*Produced by `evaluation/operational_resume_50206893193.py` under `evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json` + `…FREEZE_V1.json` (+ disclosed amendment). Records: `results/evaluation/operational_resume_50201474292/`.*
