# OPERATIONAL RESUME — run 50297161508 (snapshot 50294918476) — AUDIT-READY

- **Lane:** evaluation (query-map MVP) · **Direction:** v68 · **Mode:** OPERATIONAL RESUME · **Run:** 50297161508
- **Resumed snapshot:** run **50294918476**, team ref `refs/heads/cycle/core/evaluation/50294918476/team`, head `b95f0e93bd7ebe0d835b7890ca7cdf6c2ae0b240` (commit `evaluation cycle 50294918476 repair 0`, 25 files)
- **Freeze (committed before any claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_50297161508_HYPOTHESIS_V1.json` (sha256 `8b3df069070304cbdc0095e4b2b95acadefb5d35357b9ec92d9701c069314b2c`) + `evaluation/OPERATIONAL_RESUME_50297161508_FREEZE_V1.json` (sha256 `38b0df13f6602f7e511d74341d87df2c6752bc748f6155ffd362b90024148018`), committed first as `4d1605dd`
- **Machine verdict:** `results/evaluation/operational_resume_50297161508/verification_50297161508.json` → `SNAPSHOT_50294918476_VERIFIED_AUDIT_READY`
- **Claim ceiling:** operational-resume diagnosis (**root cause now ESTABLISHED from the committed job-log body**, previously INFERENCE), snapshot preservation, workflow-validation reproduction, reused-test execution, v68 item-(1)/(2) deliverable verification, one ordered direction-pin advance, and additive state closure. **No retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision.**

## 1. Diagnosis of the orchestration/validation failure — now ESTABLISHED

Machine record: `results/evaluation/operational_resume_50297161508/diagnosis_50297161508.json`.
Raw bytes: `results/evaluation/orchestration/50294918476_github_api/` (5 captures + `MANIFEST.json`, 41,492 bytes).

Unlike the predecessor resumes (no token available), this producer image **has** a workflow-provided read credential, so the failing job's **log body** was captured instead of inferred. Everything below is quoted from committed bytes.

| Observation | Value |
|---|---|
| Run 50294918476 | `status=completed`, `conclusion=failure`, attempt 1 |
| Team job `155134144234` | **SUCCESS** — step 7 `Validate active MVP producer state` success, step 9 `Enforce lane write scope` success, step 10 `Persist team snapshot` success → head `b95f0e93` pushed. Producer validations were **not** skipped. |
| Audit job `155140991711` | **FAILED** at step 5 `Independent audit`; steps 6 `Enforce audit scope and read gate` and 7 `Persist audit snapshot` **SKIPPED** |
| Root cause (from `logs_job_155140991711_audit.txt`) | `LEX_MODEL_POOL size=4 slot=50294918476 requested=opencode/x-preview-f-free selected=opencode/nemotron-3.5-lightning-free index=1` → `LEX_OX_ATTEMPT=1/8 quantum=2700s` → **`Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.`** → `OpenCode failed without transient/auth signature (rc=1)` → `##[error]Process completed with exit code 1.` |
| Why it was not retried | rc=1 without a transient/auth signature is outside the wrapper's retry set (rc 75 / `NETWORK_RE`); attempt 1 of 8, quantum 2700 s never reached |
| Resilience / Integrate | `155141590801` success / `155141592213` **skipped** |
| Audit gate | `results/audit/evaluation/CYCLE_50294918476_GATE.json` **absent**; audit branch ref `refs/heads/cycle/core/evaluation/50294918476/audit` **absent** (team ref present) |
| Accept commit | absent — `git log --all --grep='^accept evaluation cycle 50294918476'` → NONE; `origin/lab/evaluation` head `84ad0cee` |
| Re-dispatch mechanism | `jq -r '.continue_recommended // true'` evaluates to `true` while `.continue_recommended` is `false` (factory-wide requirement 13, dead code); the durable stop remains the portfolio `.status` field, out of lane scope |

**Evidence class.** The failing job, step, exit code and error string are **ESTABLISHED**; only the counterfactual (whether another pool slot would have succeeded) is not. This is an **operational/control-plane defect class** (factory-wide requirement 20): a free-usage quota exhaustion killed the independent-auditor session before it could write a gate. It is **not** an audit verdict, **not** a product defect, **not** a human-gate problem. `.github/**` is recorded, never edited; **no gate file is producer-authored**. The snapshot is **AUDIT-READY (auditable), not AUDITED** — status stays `PENDING_INDEPENDENT_AUDIT`.

**Capture hygiene (disclosed, not hidden).** Three attempts failed and are recorded in the MANIFEST rather than dropped: the unauthenticated GET (HTTP 403 rate limit on the shared runner IP), a urllib fetch that forwarded `Authorization` across the signed-blob redirect (Azure `AuthenticationFailed`, discarded and re-fetched with `curl`, which does not forward credentials cross-host), and the check-run/annotation endpoints (HTTP 200 but empty — no check-run was ever published for a job that died at step 5). Credential bytes are not committed anywhere; all calls were GET; no GitHub state was written.

## 2. Snapshot preservation — all 25 files, no restart needed

`results/evaluation/operational_resume_50297161508/snapshot_verification.json` → `SNAPSHOT_50294918476_PRESERVED`:
25/25 paths resolve at `b95f0e93`, sha-stable across two in-run recomputations, byte-identical to the freeze record, all inside the lane write scope, zero `.github/**`, `results/audit/**` or `evaluation/frozen_bars/**` paths. The **only** mutation of a snapshot path is the documented additive state pass (§7), verified as *additive only*: 0 keys removed, 0 evidence_refs removed, twins byte-identical. Nothing was restarted; the persisted snapshot was audited in place.

## 3. The two workflow validations, reproduced offline (post-write tree)

| Skipped step | Artifact | Verdict |
|---|---|---|
| `Validate active MVP producer state` (`test -s state/evaluation.json` + `jq -e '(.direction_version // -1) == 68 and (.cycle_status // "INITIALIZED") != "INITIALIZED"'`) | `results/evaluation/operational_resume_50297161508/state_validation_50297161508.json` | **PASS** (`test -s` PASS, `jq -e` PASS) |
| `Enforce lane write scope` (`git status --porcelain -uall` allow-list) | `results/evaluation/operational_resume_50297161508/write_scope_50297161508.json` | **PASS**, 0 out-of-scope paths |

Predicates are quoted from the checked-out `.github/workflows/core-lane.yml` (recorded, never edited).

## 4. v68 ordered work

- **Item (1) — report-only correction of record: PRESERVED, re-verified, not re-run.** `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` is byte-exact at sha256 `b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d`. Recomputed this run (`results/evaluation/operational_resume_50297161508/item1_claim_recheck.json`): bundle sha256 `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9`, `applied=true`, `n_candidates=1`, `n_selected=0`, `n_abstained=1`, `abstained_ids=["gr_gerichte_ERZ 2010 25"]`, `abstention_reasons={"pivot_absent":1}`; the four defective rows (`gr_gerichte_ERZ 2010 25`, `bge_BGE_110_II_391`, `ge_gerichte_CAPH_107_2004`, `bge_BGE_121_III_260`) are all present as verified scored rows in the 40105794124 record; the aggregate is `n_enriched=5`, `n_defective=4`, `D2=2/D3=2/D4=1`, one sound row `bstger_SK.2023.49`, verdict `SOUND_COUNTER_ROW_PRESENT`, `falsification_proven=false`. The companion instrument verdict **`CORRECTION_NOT_CONFIRMED`** (`exit_code=1`, `failed_claims=[CC6_accepted_code_path_file_line, CC7_51d306c_diff_provenance]`) is published verbatim, and `51d306c` remains **unresolvable** in the product mount (gap still disclosed in `reports/evaluation/ITEM1_CORRECTION_FOLLOWUP_50294918476.md`). **No falsifier execution.**
- **Item (2) — conditional re-measure: `NOT_YET_DISCRIMINATING`, not executed.** Re-run this run with the accepted instrument `evaluation/v68_item2_precondition_gate_v2.py` (sha256 `57e052d5…`, controls all hold, `network_calls=0`) → `results/evaluation/v68_item2_precondition_gate/50297161508_recheck.json`: **P1=true, P2=false** (set relation `server/served` frozen 4 vs post-repair 3, deficit 1; frozen total 15 / post-repair 52), **P3=false** (0 scored counter candidates). Rule is `EXECUTE_ITEM2 iff P1 AND P2 AND P3`, so no falsifier, no D2 probe, no synthetic stand-in and no 174k rerun was executed. Apart from `generated_at_utc`/`elapsed_s` the record is identical to the accepted `50285987016_recheck.json`. Product mount unchanged at `fe3e1030`.
- **Item (3) — standing falsification record of record: untouched.** `PRODUCT_FALSIFIED` on packet-of-record 39319405429 with the 4-gate set remains the benchmark of record; the counter-authority yield negative (2/4 frozen questions, frozen marker rule on **this lane's own producer**) stays recorded as such and is **never** quoted as a measurement of Core Product's counter channel.
- **Item (4) — report-only required fixes of `CYCLE_39965089504_GATE.json`: not triggered.** This cycle quotes no count from that gate, so nothing is quoted silently; the standing note in `state/evaluation.json` is unchanged.
- **Item (5) — no same-question re-derivation.** No frozen bench, no D2 profile, no bypass diagnosis, no 174k benchmark was re-run.

## 5. Ordered direction-pin advance (v67 → v68) — applied with the disclosed convention comment

`tests/evaluation/test_audit_correction_verification.py` carried a stale LIVE pin `assert state["direction_version"] == 62` while `state/evaluation.json` reads 68. The factory direction states this advance is **EXPECTED**, must be applied with the lane's disclosed convention comment, is **not** a new defect and must not consume a repair round.

- **Measured before the edit:** `results/evaluation/orchestration/50297161508_pytest_shim_audit_pin_pre_advance.json` — `test_state_file_has_mandatory_fields` **FAILED** on the stale pin (1 passed / 3 failed cases).
- **Applied:** pin advanced 62 → 68 with a comment recording it as the **NINTH** advance in the established convention chain (49→50, 50→52, 52→55, 55→56, 56→57, 57→58, 58→60, 60→61, 61→62, 62→68), stating that 63…67 were never applied because intervening cycles pinned state directly.
- **Measured after:** `results/evaluation/orchestration/50297161508_pytest_shim_audit_pin_post_advance.json` — `test_state_file_has_mandatory_fields` now **PASSES** (2 passed / 2 failed cases).

**Deviation from this run's own freeze, published as a finding.** The freeze's `out_of_scope_locked` said "no predecessor test file written". The ordered v68 pin advance requires editing exactly this one test file; it was therefore applied under the direction's explicit instruction and is disclosed here rather than silently absorbed. No frozen benchmark, rubric, incumbent, threshold or success rule is touched; the state file's `direction_version` (68) is authoritative.

## 6. Reused multilingual/provenance tests (executed, failures preserved)

`pytest` is absent (`python3 -m pytest` → `No module named pytest`), so the documented shim `evaluation/no_pytest_runner.py` was used. **Case-level counts** (see §6a for an instrument quirk):

| Record | File | Result |
|---|---|---|
| `results/evaluation/orchestration/50297161508_pytest_shim.json` | `tests/evaluation/test_multilingual_counter_probe_validity.py` | 6 pass / **1 fail** / 1 unsupported |
| same | `tests/evaluation/test_mount_provenance_gate.py` | 8 pass / **1 fail** / 4 unsupported |
| same | `tests/evaluation/test_operational_resume_50297161508.py` (this run's contract test) | **10 pass / 0 fail** |
| `..._audit_pin_pre_advance.json` / `..._audit_pin_post_advance.json` | `tests/evaluation/test_audit_correction_verification.py` | 1/3 → 2/2 after the ordered pin advance |

The two reused-file failures are the **same two successor-invalid pin-drift failures** already measured by run 50294918476, reproduced here unchanged:

- `test_full_evaluation_proves_benchmark_invalidity` — `['input pin drift before execution', 'input pin drift after execution', 'control failure']`: the frozen 48445475600 pins no longer match the moved accepted product mount (`fe3e1030`).
- `test_check_provenance_on_the_committed_tree_does_not_re_derive` — bare `AssertionError`: the frozen 39231573047 provenance relation no longer holds on the live mount.

Five fixture-dependent cases are **UNSUPPORTED** by the shim and counted as not-run, never as passed. No failure was suppressed and no predecessor test file was edited to make a case pass (the single edit is the ordered pin advance of §5, disclosed).

### 6a. Two negative results about the instrument and the state, preserved

1. **Shim aggregate counter quirk (measured, not edited).** `no_pytest_runner.py` sums `n_failed` at the top level as *failing FILES* while `n_passed` sums *passing CASES* (`n_failed = sum(r.get("status") == "FAIL" for r in results)`). The printed line `verdict: SHIM_FAIL (2 passed, 1 failed, …)` for the single-file audit-pin run therefore mixes units. Every count quoted in this report is taken from the per-file `cases` arrays. The instrument is not edited (its behaviour is part of the accepted shim record family); this note is the disclosure.
2. **One directory-typed evidence_ref in state (pre-existing, not charged to this run).** `test_evidence_refs_exist` fails on `results/evaluation/orchestration/50277477502_github_api`: the path **exists as a directory**, so `Path(ref).is_file()` is false, while the lane's nested-ref checker uses `exists()` and reports it resolving. The ref is present identically in the snapshot at `b95f0e93` (verified), so it is a **pre-existing state defect surfaced by the reused test**, not introduced here. It is **not** mutated: removing it would breach this run's "no evidence_ref removed" assertion and the additive-state contract. Recorded as a carry-forward repair item for the next state-hygiene cycle.
3. `test_frozen_benchmark_tests_pass` fails only because `python -m pytest` is absent in this image — the standing environment disclosure, unchanged.

## 7. State: additive, chain-linked, duplicate-free, resolving

One additive pass (`evaluation/state_update_50297161508.py`): keys **230 → 235**, `evidence_refs` **1147 → 1165**, **no key and no ref removed or reordered** (asserted in the script before write). `state_sha256` moved `624d5aea763a22521bb11120d627a3098d93057cca47c06877b6424646bace89 → 02734b356b939754301c894491dfe8385df1e9c11edfdaa7c795332d8853caeb`; both twins byte-identical. `accepted_run_id` stays `40258497460`, `continue_recommended=false`, `cycle_status=COMPLETE`, `direction_version=68`, and `human_gate_ready`, `machine_gate_ready`, `packet_admitted`, `ready_for_owner_session`, `owner_decision_required` all remain **false**.

Nested evidence refs (`evaluation/nested_evidence_refs_check_50294918476.py`, factory-wide requirement 38): the pre-final-write run is preserved at `results/evaluation/orchestration/50297161508_nested_evidence_refs_PRE_FINAL_WRITE.json` (6 refs not yet authored, as expected); the final run after all artifacts exist is `results/evaluation/orchestration/50297161508_nested_evidence_refs.json`.

## 8. Posture and frozen inputs

No frozen bar, rubric, threshold, predicate or verdict contract was edited — re-hashed this run: `RULES_LABEL.json` `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608`, `VERDICT_CONTRACT.json` `b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c`, item-(2) instrument `57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca`. No bar moved; no serve verdict issued; both DO-NOT-SERVE orders stand; admission stays fail-closed; no human decision is raised. No universal-174k benchmark was rerun. Network this cycle = **5 authenticated read-only GitHub REST GETs** (41,492 bytes committed under `results/evaluation/orchestration/50294918476_github_api/` with a sha256 MANIFEST); no retrieval, legal-content or model-provider calls; no GitHub state written.

## 9. What is still open (unchanged from the direction)

- **Core Product's P0** is the rejection/incumbent leg plus full-family regeneration; item (2) becomes executable only when P2 and P3 turn true.
- **This lane has no further non-product-dependent deliverable**: after item (1) (already published) a cycle that repeats the frozen bench, the D2 profile or the bypass diagnosis is zero delta and must be recorded as operational, not as evidence.
- The snapshot is audit-ready; acceptance still requires an independent auditor to write `results/audit/evaluation/CYCLE_<run>_GATE.json` (never producer-authored) and an `accept evaluation cycle <run_id>` commit on `origin/lab/evaluation`.

---

**AUTHORED BY RUN 50297161508** — operational resume of snapshot 50294918476; no claim-bearing predecessor file edited, no gate file authored, nothing frozen touched.
