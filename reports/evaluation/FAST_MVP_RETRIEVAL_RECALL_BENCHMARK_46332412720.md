# FAST-MVP retrieval / counter-authority RECALL@K benchmark — run 46332412720

- **Verdict: `PRODUCT_FALSIFIED_RECALL_LOSS` (exit 1)** — the frozen recall-loss rule is violated on the current accepted product head `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`.
- Instrument: `evaluation/fast_mvp_retrieval_recall_benchmark.py` (sha256 `fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283`), re-executed unchanged. The `code_fix_after_freeze` list embedded in the result is the instrument's **historical** disclosure from earlier runs; **no code fix was made in this run**.
- Direction: v68. `network_calls = 0` (offline cache replay only, 24/24 cells status 200 from cache).
- Product mount head: `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` — accepted product cycle **40284658455**, both halves of factory-wide requirement 4 verified (`/tmp/lex_accepted/product/results/audit/product/CYCLE_40284658455_GATE.json` gate=PASS / safe_to_integrate=true / required_fixes=[], and `origin/lab/product` contains `7be4480e accept product cycle 40284658455`).
- Freeze-first, before dependency install and before execution (UTC `2026-11-30T01:08:49Z`):
  - run hypothesis `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_46332412720_HYPOTHESIS_V1.json` sha256 `14eb4049246e605f2e9944acc49d3bdaf93f491aa05cd1bc075fda1897ca846d`
  - freeze record `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_46332412720_FREEZE_V1.json` sha256 `63ed79703b8841f529a202c122a3ad22dc14643c5af34ed25e5a62348052b7e3`
  - frozen inputs re-hashed and matching before execution: spec `187b0e54…`, global hypothesis `a9fe256c…`, amendments `ce1a481d…` / `13f2eca1…`, accepted test protocol digest `e1a0b18d…`, cache envelope count 24 (disclosure below).
  - result: `results/evaluation/fast_mvp_retrieval_recall_benchmark/46332412720.json` sha256 `62c95748967dba481462246d5c176206f123ea7029636cecf6dc40178f79a553`, generated `2026-11-30T01:09:23Z`. Freeze ordering is by recorded UTC and file creation; no commit has been requested in this run.

## 1. Why this cycle was not zero delta

This exact rank-sensitive recall benchmark has claim-bearing runs only at product heads `e53662be` (accepted run 40153908549) and `5fb312e4` (run 40261335674). The current accepted product head is `7be4480e` (accept product cycle 40284658455), which **has never been scored by this instrument**. Re-scoring the same frozen cells on that head is a new-bytes measurement, not a re-derivation of the bypass diagnosis, the D2 profile, the packet-of-record falsification or the post-repair family work.

The local clone is shallow (`git rev-parse --is-shallow-repository=true`) and object `5fb312e4` is unavailable locally, so this run **does not assert** a retrieval/reranking source diff between `5fb312e4` and `7be4480e`; the new head itself is the never-before-measured delta. The v68 rejection/incumbent leg is present at the current head (`product/query/counter_evidence_span.py`, including `_content_rejection_sweep` and the P0 downgrade path), and H1 was pre-registered two-sided so that a null would be published as a CHANGE, never as "retrieval works".

## 2. Result (frozen claim rule, unchanged)

Frozen rule: exit 0 iff (a) every discriminating cell `product_retention@20 >= input_retention@20`; (b) micro-aggregate `product_hits@20 >= input_hits@20`; (c) no language with `input_hits@20 > 0` has `product_hits@20 < input_hits@20`.

| measured | value |
|---|---|
| verdict / exit | `PRODUCT_FALSIFIED_RECALL_LOSS` / 1 |
| cells / discriminating / not measured | 24 / 10 / 14 |
| aggregate `all` | input_hits **17** vs product_hits **15** of present_denominator 18 (input retention 0.9444, product retention 0.8333) |
| aggregate `baseline` channel | input_hits **5** → product_hits **3** (n_cells 3) |
| aggregate `counter` channel | input_hits **12** → product_hits **12** (n_cells 7) — **no loss** |
| language leg `fr` | input 4 → product 3, holds=**false** |
| language leg `de` | input 12 → product 11, holds=**false** |
| language leg `it` | input 1 → product 1, holds=true |
| blocking controls | 9/10 passed, `failed_controls = []` (C7b duplicates REPORTED-ONLY under frozen V1_2; original-V1 blocking reading is `NOT_MEASURED_VACUOUS` exit 2 and is published alongside, never substituted) |
| rerank latency (reported-only) | mean 0.003535 s, max 0.029818 s over 24 cells; no frozen latency threshold exists and none was invented |

Cells that lose ground truth under the product ordering:

- `baseline:business-judgment-rule:de` — input retention 1.0 → product retention **0.0**; `loss_vs_input` = `bger_4A_219_2015`, `bger_4A_603_2014`.
- `counter:petty-theft-dismissal:fr` — input retention 1.0 → product retention 0.667; `loss_vs_input` = `ge_gerichte_CAPH_107_2004`.

The loss sits in the known-relevant / baseline leg (5 → 3), not in the counter-authority leg (12 → 12): the product reranker, not the OpenCaseLaw search layer, drops frozen authorities its own candidate input had already kept in the top-20. This is the retrieval-first failure the Master Prompt forbids ("a visualization cannot reveal an authority that retrieval failed to find").

## 3. Pre-registered side-by-side against BOTH prior runs

Machine records:

- `results/evaluation/fast_mvp_retrieval_recall_benchmark/46332412720_COMPARISON_40261335674.json` sha256 `a93e8b6c1c16d1b56b6ee7044b1d0e733f7efba1519d2f105d0a614c4ebd5a25`.
- `results/evaluation/fast_mvp_retrieval_recall_benchmark/46332412720_COMPARISON_40153908549.json` sha256 `f35133af3ee1de1f7a8d52cf0e902fe01d07dbe99aa1ba8516c7b302f388d8a5`.

| field | 40153908549 (`e53662be`) | 40261335674 (`5fb312e4`) | 46332412720 (`7be4480e`) |
|---|---|---|---|
| verdict | PRODUCT_FALSIFIED_RECALL_LOSS | PRODUCT_FALSIFIED_RECALL_LOSS | PRODUCT_FALSIFIED_RECALL_LOSS |
| exit_code | 1 | 1 | 1 |
| claim (rule, aggregate, losses_by_cell, language_leg, n_discriminating_cells) | — | — | **byte-equal to both** |
| failed_controls / n_controls / n_controls_passed | [] / 10 / 9 | [] / 10 / 9 | [] / 10 / 9 |
| frozen hypothesis + spec digests | `a9fe256c…` / `187b0e54…` | same | same |
| per-cell claim fields (excluding reported-only `rerank_seconds`) | 24 cells | 24 cells | **0 of 24 cells differ from either** |

H1 as pre-registered is **CONFIRMED**: the reranking recall-loss defect observed at `e53662be` and `5fb312e4` persists unchanged at the shipping head `7be4480e`. This is a confirmation on never-before-measured bytes, not a second independent falsification of a different defect. The only per-cell field that differs is `rerank_seconds` (reported-only latency: mean 0.006588 / max 0.074814 in 40261335674 vs 0.003535 / 0.029818 here); it is excluded from the comparison exactly as in the `40261335674_COMPARISON_40153908549` precedent and remains in both committed result records.

## 4. What this run does NOT claim

- It does not claim absolute retrieval quality, that "retrieval works", any frozen bar met, serving readiness or jurist utility; a PASS would only ever have meant "no loss observed on the discriminating cells".
- It does not move, re-derive or re-tune any frozen bar, rubric, threshold, k value, population predicate or verdict contract; `no_new_thresholds = true`, `no_174k_benchmark_rerun = true`.
- It does not lift either accepted DO-NOT-SERVE order, does not certify packet admission (`packet_admitted = false`), and does not re-issue the retracted parity claim of run 39111232991.
- It does not re-run the benchmark of record on packet-of-record 39319405429, does not re-run the D2 profile or the bypass diagnosis, and does not execute ordered item (2).
- `human_gate_ready = false`, `machine_gate_ready = false`, `ready_for_owner_session = false`, `owner_decision_required = false`. The comparative map-versus-ranked-list half stays NOT SCORED.
- Corpus docs are `gates.row_text` (title + regeste + snippet) from the per-cell OCL cache, not the product's production `full_text` pipeline; the claim is scoped to those rows.
- No cross-machine byte-identity is asserted: only version-level numeric-environment parity for the three pinned packages with the compared records.

## 5. Reused assets (REUSE-FIRST)

- Frozen multilingual ground truth and 24-cell FR/DE/IT × baseline/counter cache — reused by re-hash, never re-derived. The inherited cache manifest pin `ffc78e55…` did not record its concatenation algorithm; recomputing with the explicit algorithm `sha256(sorted(relative_path + "\0" + file_sha256 + "\n"))` gives `bdd11c06…`. **No equivalence claim is made** between the two digests; cache bytes are unchanged and the instrument's own C2 control re-hashes raw envelopes at execution. No frozen value was edited.
- Accepted multilingual / provenance suite `tests/evaluation/test_retrieval_benchmark.py` (protocol digest `e1a0b18d…`, sha256 `558e1f1b…`), **not edited**, re-executed under the documented no-pytest shim: `PYTHONPATH=/tmp/lex_accepted/product python3 -m evaluation.no_pytest_runner --run-id 46332412720 --test-file tests/evaluation/test_retrieval_benchmark.py --out results/evaluation/orchestration/46332412720_pytest_shim_multilingual.json` → `SHIM_PASS` (2 passed, 0 failed, 0 skipped, 0 unsupported).
- `tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py` → `SHIM_PASS` 7 passed / 0 failed / 0 skipped / 0 unsupported (`results/evaluation/orchestration/46332412720_pytest_shim_recall.json`).
- The per-run comparison artifacts were generated from the two committed result records with the pre-registered field list; `rerank_seconds` is the only excluded cell field and the exclusion is recorded in both artifacts.
- Full active lane suite: `python3 -m evaluation.lane_suite --out results/evaluation/lane_suite/46332412720.json` → **PASS 88/89 checks** in 150.61 s (0 failed, 1 skipped: standing pytest-absent disclosure), exit 0. The single skip is not counted as a pass and no new threshold was introduced.
- State claim path: `python3 -m evaluation.state_integrity_gate --run-id 46332412720 --out results/evaluation/orchestration/46332412720_state_integrity_gate.json` → **ALL_CHECKS_PASS 11/11**, exit 0, including root/lane parity on `accepted_run_id`, `direction_version` and `github_run`. Both `state/evaluation.json` and `evaluation/state/evaluation.json` were updated **additively** (prior `next_recommendation` preserved under `prior_next_recommendation_before_46332412720`; no key or `evidence_refs` entry removed). The lane mirror's historical `evidence_tier: EXPLORATORY` was left untouched; this producer cycle is `PENDING_INDEPENDENT_AUDIT`, so no unaudited claim was promoted.
- Nested-evidence guard `results/evaluation/orchestration/46332412720_nested_refs/46332412720_nested_evidence_refs.json`: **0 top-level unresolved refs** out of 267; the full walk reports 473 ref-shaped strings with 458 worktree / 10 cross-lane-mount / 2 branch-history / 2 disclosed-historical resolved and **1 nested UNRESOLVED** at `$.github_run_advance_40246705199.required_fixes_source`. That one is a pre-existing annotated historical reference preserved byte-for-byte under AGENTS.md #6 — it is disclosed, never deleted or silently rewritten, and no ref added by this cycle is unresolved. The guard exits 1 on that pre-existing annotation; the state-integrity gate (which checks top-level refs) passes.

## 6. Environment and network disclosure (factory-wide requirement 30)

The producer image ships no `numpy`/`scipy`/`sklearn`, which `product.query.retrieval`'s import chain requires (`product/query/qmap.py:6`, `product/query/relevance.py:15`). Three free public-index packages were installed **after the freeze and before execution**: numpy **2.5.4**, scipy **1.18.1**, scikit-learn **1.9.1** — version-identical to the numeric environment recorded by 40261335674 and accepted 40153908549. This run's Python is **3.14.4** on **Linux-7.0.0-1020-azure-x86_64-with-glibc2.43**, while the compared records report Python **3.12.3** on **Linux-6.17.0-1022-azure-x86_64-with-glibc2.39**; that difference is disclosed, not hidden, and no cross-machine byte-identity is claimed. No BLAS build, thread count or `PYTHONHASHSEED` pin is asserted. Non-measurement network this run: three `pip install`s only; **zero** OpenCaseLaw, retrieval, embedding, model or paid-API calls; the measurement itself ran with `network_calls = 0`.

## 7. Ordered-work status (v68)

| item | status |
|---|---|
| (1) bypass-clause correction of record | **DISCHARGED** (`reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`); not re-run, measurement unchanged |
| (2) conditional post-repair re-measure | **NOT_YET_DISCRIMINATING** — rejection/incumbent leg landed at `7be4480e`, but byte check before freeze found the frozen 15-member family preserved 15/15 with only 3 post-repair `server_slice/served` bundles against 4 frozen server roles (14/15 coverage). Full protocol NOT executed; no synthetic stand-in; packet-of-record not scored; standing falsification not re-run |
| (3) standing falsification record of record | **KEPT**, untouched; this run adds a separate pre-registered recall measurement on new bytes and supersedes nothing |
| (4) the three non-blocking required fixes of `CYCLE_39965089504_GATE.json` | reported only where quoted; not quoted here |
| (5) no re-derivation of closed work | **HONOURED** — frozen bench, D2 profile and bypass diagnosis were not re-derived; no 174k benchmark run |

## 8. Recommendation

**PIVOT_WITHIN_MISSION** at the lane level is not needed; the concrete next steps belong to Core Product: (a) regenerate at least one more post-repair `server/served` bundle at a rejection-leg head so the frozen family is 15/15, which unlocks ordered item (2); and (b) treat the reranking recall loss as an open product defect — the current accepted head still drops `bger_4A_219_2015`, `bger_4A_603_2014` (DE, business-judgment-rule) and `ge_gerichte_CAPH_107_2004` (FR, petty-theft-dismissal) out of the top-20 that its own input order kept, and the loss is in the known-relevant channel (5 → 3), not the counter channel.

For this lane: `continue_recommended = false` — after this run there is no further same-question cycle with a discriminating purpose until Product changes either the retrieval/reranking code or the item-(2) family. This cycle is **PENDING_INDEPENDENT_AUDIT**; `accepted_run_id` is not advanced by this producer run, and no claim here is promoted to accepted evidence before an independent audit.
