# Operational resume 48972627988 -> 48966506651 - audit-ready snapshot

- Lane: evaluation | Direction: **v68** | Mode: FAST MVP operational resume
- Status: **AUDIT_READY_PENDING_INDEPENDENT_AUDIT** (producer-authored; no audit branch, no gate file, no verdict for run `48966506651`)
- Resumed producer snapshot: `327e53c9f8fe02972f1042ce0f331f811edad83d` (branch `cycle/core/evaluation/48966506651/team`; team job success)
- Accepted evaluation run: `40258497460` (unchanged)
- Accepted product mount: `/tmp/lex_accepted/product` @ `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
- Continue recommended: **false** - this is verification/diagnosis, not a new same-question cycle; no standing-falsification re-run; no 174k rerun.

## 1. Diagnosis - the audit starved, the producer did not fail

**Verdict `DIAGNOSIS_CONFIRMED` - 7/7 checks.** Source: public unauthenticated GitHub REST run/jobs/check-run/annotations for run `48966506651` (captured under `results/evaluation/operational_resume_48972627988/api/`).

| job | conclusion | note |
|---|---|---|
| team | **success** | producer lane cycle completed; snapshot persisted |
| audit | **failure** | step `Independent audit` failed after ~46 min |
| integrate | skipped | nothing promoted |
| resilience | success | dispatched this operational resume |

The audit failure is `LEX_WORK_QUANTUM_EXPIRED seconds=2700` with GitHub check-run **exit code 78** (`Process completed with exit code 78.`). The audit steps `Enforce audit scope and read gate` and `Persist audit snapshot` were both **skipped**, so:

- no `results/audit/evaluation/CYCLE_48966506651_GATE.json` exists in the tree (producer snapshot);
- no `origin/cycle/core/evaluation/48966506651/audit` ref exists;
- run `48966506651` issued **no verdict** and promoted nothing.

This is the provider/work-quantum class of factory-wide requirement 20 - **not** a producer validation failure, **not** a gate `REVISE`/`BLOCKED`, **not** a product defect. The correct recovery is an independent **audit re-dispatch**, not a producer repair. The deliverable is intact (section 2).

## 2. Lane deliverable - verified, not re-derived

The producer's v68 PIVOT option (a) benchmark is preserved exactly as committed. `accepted_run_id` is **not** advanced. Its verdict stays `PENDING_INDEPENDENT_AUDIT` / `accepted_as_evidence=false`.

- Committed result: `results/evaluation/v68_pivot_crosslingual_counter/48966506651.json`
  sha256 `7cf19d9f65dd3e7b78668995c24ea100596e5e13ae7133a5537535f43018a9e1` - **`CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY`**, exit 1.
- Comparison: `.../48966506651_COMPARISON.json` sha256 `a1d3118c...`.
- Frozen inputs re-hash after freeze: producer hypothesis `375b93c0...`, producer freeze `ff4d35de...`, retrieval spec `187b0e54...`, cache manifest `8e17b952...` (24 files), accepted suite `558e1f1b...`, instrument `5479bacf...` - all match the producer state block.
- Claim-bearing structure: 4 questions x 3 languages, 28 frozen known-counter ids, H1 added reach **false** on every question, H2 no-burial **false** in 3/12 question/language cells (`corporate-criminal-liability/fr` -> `bger_6B_7_2014`; `business-judgment-rule/de` -> `zh_handelsgericht_HG120149`; `petty-theft-dismissal/it` -> `bge_BGE_130_III_28`). 11 controls, 10 pass; the non-passing control is `C8` `REPORTED_ONLY` (cannot favour either arm).
- Fresh replay of the **producer's own frozen instrument** on the same frozen inputs: **`REPLAY_REPRODUCES`** (5/5 compared fields equal: verdict, exit code, claim, per-question measures, control flags; the only top-level differences are `run_id`, `generated_at_utc`, `numeric_environment`, `rerank_latency_reported_only`). The replay even reproduces across a different numeric environment (numpy 2.5.5 / sklearn 1.10.0 here vs 2.5.4 / 1.9.1 in the producer) - the *discrete* claim is stable; no byte-identity is asserted.
- `DELIVERABLE_VERIFIED` **44/44** checks (`deliverable_verification_48972627988.json`).

This run does **not** create a new scientific claim. It verifies that the committed bytes say what the state block says they say.

## 3. Reuse check - accepted multilingual/provenance suite

`tests/evaluation/test_retrieval_benchmark.py` (sha256 `558e1f1b...`) ran **unchanged** against the accepted mount: **38 passed in 13.59s** (`pytest_reused_accepted_suite_48972627988.json`). This rules out a broken FR/DE/IT population, id/URL validity, duplicate handling or cached replay as the explanation for the producer verdict.

## 4. This run's gates

| check | verdict | record |
|---|---|---|
| orchestration diagnosis | `DIAGNOSIS_CONFIRMED` 7/7 | `diagnosis_48966506651.json` |
| deliverable verification | `DELIVERABLE_VERIFIED` 44/44 | `deliverable_verification_48972627988.json` |
| benchmark replay | `REPLAY_REPRODUCES` 5/5 | `benchmark_replay_comparison_48972627988.json` |
| accepted suite | `PYTEST_PASS` (38 passed) | `pytest_reused_accepted_suite_48972627988.json` |
| targeted suite (incl. new contract test) | `PYTEST_PASS` | `pytest_targeted_48972627988.json` |
| pre-existing red control | `PREEXISTING_RED_CONFIRMED` | `preexisting_red_48972627988.json` |
| state integrity | `ALL_CHECKS_PASS` (exit 0) | `state_integrity_gate_48972627988.json` |
| nested evidence refs | exit 0 | `nested_refs/48972627988_nested_evidence_refs.json` |
| write scope | `SCOPE_CLEAN` (exit 0) | `write_scope_48972627988.json` |

**New durable delta:** `tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py` (7 tests) locks the committed result's verdict, 4x3 population, 28 gt ids, burial cells, 11-control set, pins and offline flags. It reads the committed bytes; it does not re-execute the benchmark.

## 5. Pre-existing red tests (disclosed, not laundered)

Three `tests/evaluation/test_snapshot_audit.py` integration tests are red **on the base snapshot** `84ad0cee` and remain red here:

- `test_readiness_record_passes_on_current_snapshot`
- `test_main_exit_code_is_one_when_a_check_fails`
- `test_accepted_base_coverage_is_disclosed_on_the_live_branch`

Cause: `state/evaluation.json` no longer publishes a `snapshot_audit_<run>` block (and the accepted-base coverage record predates runs `...5600` / `48875118218`). This is a pre-existing accepted-state gap, not this cycle's delta. `preexisting_red_48972627988.json` runs the same nodeids at base `84ad0cee` and at HEAD and records the identical failure set (`PREEXISTING_RED_CONFIRMED`). It is disclosed here and is **not** counted as a new regression.

## 6. Standing disclosures

- The producer's `CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY` is a **negative result**, preserved append-only and **not** lifted to accepted evidence. `accepted_run_id=40258497460` is unchanged.
- The standing falsification record of `40105794124` is **not** re-executed here; both DO-NOT-SERVE orders stand; admission stays fail-closed; `human_gate_ready=false`, `machine_gate_ready=false`, `owner_decision_required=false`.
- No frozen bar, rubric, threshold or verdict contract was read, moved or re-derived; the frozen retrieval spec and cache are re-hashed only.
- **No audit gate file is created here: only the independent auditor may write `results/audit/evaluation/CYCLE_48972627988_GATE.json`.**
- Network this cycle: public GitHub REST run/jobs/check-run/annotations plus one `git ls-remote` audit-ref probe; the benchmark replay reads only the committed 24-cell cache and the accepted mount; no OpenCaseLaw, retrieval, model or benchmark-data call.

## 7. Recommended continuation

Re-dispatch an **independent audit** of this snapshot. `continue_recommended=false` under the current v68 question: the producer pivot is awaiting a verdict, and a further producer cycle that repeats it would be zero delta. The Factory Director decides the successor question.

Total measured verification/execution time: **21.6s** (three verify passes: 21.75s / 21.50s / 21.65s; quantum 2700s), so the audit starvation cannot be blamed on pack size.
