# FAST-MVP retrieval / counter-authority RECALL@K benchmark — run 47052569794

- **Verdict: `PRODUCT_FALSIFIED_RECALL_LOSS` (exit 1)** — the frozen recall-loss rule is violated on the current accepted product head.
- Instrument: `evaluation/fast_mvp_retrieval_recall_benchmark.py` (sha256 `fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283`), re-executed unchanged.
- Product mount head: `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` — accepted product cycle **40284658455**, both halves of factory-wide requirement 4 verified (`results/audit/product/CYCLE_40284658455_GATE.json` gate=PASS / safe_to_integrate=true / required_fixes=[], and `origin/lab/product` head `7be4480e` = `accept product cycle 40284658455`).
- Direction: v68. `network_calls = 0` (offline cache replay only, 24/24 cells status 200 from cache).
- Freeze-first: hypothesis + freeze committed at `4a8848a5` **before** the first commit containing this run's result.
  - Run hypothesis `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_47052569794_HYPOTHESIS_V1.json` sha256 `642dcab84b3bba5195cb42a831129502a91a9eb231ebba5319bcac93399f0587`
  - Freeze record `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_47052569794_FREEZE_V1.json`
  - Frozen inputs re-hashed and matching before execution: spec `187b0e54…`, frozen hypothesis `a9fe256c…`, amendments `ce1a481d…` / `13f2eca1…`, accepted test protocol digest `e1a0b18d…`, cache manifest (24 envelopes) `ffc78e55…`.

## 1. Why this cycle was not zero delta

The most recent execution of this exact instrument is `results/evaluation/fast_mvp_retrieval_recall_benchmark/40261335674.json` (record sha256 `0e4bbdd1…`), which pins `product_mount_head = 5fb312e4…` (accepted product cycle 40247189361). That execution was itself a confirmation on bytes newer than the prior record 40153908549 (head `e53662be…`).

The current accepted product head is `7be4480e` (accept cycle 40284658455), newer than both. The frozen recall-loss rule had never been evaluated on these bytes. Re-executing the same frozen instrument on these bytes is the smallest executable experiment that can falsify the product's retrieval/reranking leg.

Nothing else in this run duplicates accepted work: ordered item (2) is **not** executed (frozen 15-member family still 14/15, accepted adjudication 40258497460), no post-repair content bundle is re-scored, no `d2_path_scope_probe` runs, no packet-of-record bytes are scored, the benchmark of record (mapping-free falsifier, `PRODUCT_FALSIFIED`, measurement of record 40182692670) is not re-run, and no universal-174k benchmark is run.

**Cycle class: `CONFIRMATION_ON_NEW_ACCEPTED_BYTES`.** This is not a re-derivation of closed work: the accepted product head advanced `5fb312e4 -> 7be4480e` and these bytes had never been measured by this instrument. Because the result is identical to 40261335674 (0/24 cells differ), the honest reading is that the defect persists unchanged on the new accepted bytes; it does not establish a new defect and does not re-derive the D2 profile, the bypass diagnosis, the benchmark of record or ordered item (2). A further same-question cycle would be zero delta, so `continue_recommended = false`.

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
| blocking controls | 9/10 passed, `failed_controls = []` (C7b duplicates is REPORTED-ONLY under the frozen V1_2 amendment and never gates) |
| rerank latency (reported-only) | mean 0.007220 s, max 0.075331 s over 24 cells; no frozen latency threshold exists and none was invented |

Cells that lose ground truth under the product ordering:

- `baseline:business-judgment-rule:de` — input retention 1.0 → product retention **0.0**; `loss_vs_input` = `bger_4A_219_2015`, `bger_4A_603_2014`.
- `counter:petty-theft-dismissal:fr` — input retention 1.0 → product retention 0.667; `loss_vs_input` = `ge_gerichte_CAPH_107_2004`.

The loss sits in the **known-relevant / baseline** leg (5 → 3), not in the counter-authority leg (12 → 12): the product reranker, not the OpenCaseLaw search layer, drops frozen authorities its own candidate input had already kept in the top-20. That is exactly the failure the Master Prompt's retrieval-first doctrine forbids ("a visualization cannot reveal an authority that retrieval failed to find").

## 3. Pre-registered side-by-side against the prior run 40261335674

Machine record: `results/evaluation/fast_mvp_retrieval_recall_benchmark/47052569794_COMPARISON_40261335674.json`.

| field | 40261335674 (head `5fb312e4`) | 47052569794 (head `7be4480e`) | identical |
|---|---|---|---|
| verdict | PRODUCT_FALSIFIED_RECALL_LOSS | PRODUCT_FALSIFIED_RECALL_LOSS | yes |
| exit_code | 1 | 1 | yes |
| claim (rule, aggregate, losses_by_cell, language_leg, n_discriminating_cells) | — | — | **yes (byte-equal)** |
| failed_controls / n_controls / n_controls_passed | [] / 10 / 9 | [] / 10 / 9 | yes |
| frozen hypothesis + spec digests | `a9fe256c…` / `187b0e54…` | `a9fe256c…` / `187b0e54…` | yes |
| per-cell input/product hits and retentions | 24 cells | 24 cells | **0 of 24 cells differ** |

H1 as pre-registered is **confirmed**: the reranking recall-loss defect observed at `e53662be` and `5fb312e4` persists unchanged at the shipping head `7be4480e`. Because every compared field is identical, this run publishes both verdicts side by side and hides neither; it is a confirmation on never-before-measured bytes, not a second independent falsification of a different defect.

## 4. What this run does NOT claim

- It does not claim absolute retrieval quality, that "retrieval works", any frozen bar met, serving readiness or jurist utility; a PASS would only ever have meant "no loss observed on the discriminating cells".
- It does not move, re-derive or re-tune any frozen bar, rubric, threshold, k value, population predicate or verdict contract (`RULES_LABEL` `4457e971…`, `RULES_GEOMETRY` `a7452748…` untouched; `no_new_thresholds = true`).
- It does not lift either accepted DO-NOT-SERVE order, does not certify packet admission (`packet_admitted = false`), and does not re-issue the retracted parity claim of run 39111232991 (`product_counter_recall` was not run).
- It does not re-run the benchmark of record on packet-of-record 39319405429, does not re-run the D2 profile or the bypass diagnosis, and does not execute ordered item (2).
- `human_gate_ready = false`, `machine_gate_ready = false`, `ready_for_owner_session = false`, `owner_decision_required = false`. The comparative map-versus-ranked-list half stays NOT SCORED.
- Corpus docs are `gates.row_text` (title + regeste + snippet) from the per-cell OCL cache, not the product's production `full_text` pipeline; the claim is scoped to those rows.
- No cross-machine byte-identity is asserted. The numeric libraries are version-pinned equal to the prior records (numpy 2.5.4 / scipy 1.18.1 / scikit-learn 1.9.1) but the Python interpreter differs (3.14.4 here vs 3.12.3 there); the interpreter difference is disclosed and did not change any compared field.

## 5. Reused assets (REUSE-FIRST)

- Frozen multilingual ground truth and 24-cell FR/DE/IT × baseline/counter cache — reused by re-hash, never re-derived.
- Accepted multilingual / provenance suite `tests/evaluation/test_retrieval_benchmark.py` (protocol digest `e1a0b18d…`, sha256 `558e1f1b…`), **not edited**, re-executed under the documented no-pytest shim: `SHIM_PASS` (2 passed, 0 failed; record `results/evaluation/orchestration/47052569794_pytest_shim_multilingual.json`, protocol digest printed and matched).
- `tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py` → `SHIM_PASS` 7 passed / 0 failed (`…_shim_recall.json`).
- `tests/evaluation/test_fast_mvp_current_head_ca_falsifier.py` + `tests/evaluation/test_counter_evidence_quality_benchmark.py` → `SHIM_PASS` 14 passed / 0 failed / 1 unsupported (`…_shim_ca.json`); unsupported is never counted as passed.
- Full lane suite: `python3 -m evaluation.lane_suite --out results/evaluation/lane_suite/47052569794.json` → **PASS 88/89 checks** (293.5 s; the single non-pass is the standing pytest-absent SKIP), exit 0.

**Provenance-guard hygiene (documented, not a benchmark edit).** `evaluation/nested_evidence_refs_guard.py` gained one `DISCLOSURE_PARENT_KEYS` entry, `required_fixes_source`, so the explicitly annotated historical pointer `$.github_run_advance_40246705199.required_fixes_source` (`CYCLE_40246705199_GATE.json`, a prior repair round's mounted verification copy absent from this tree) is classified as a disclosed historical ref instead of an unresolved current ref. No benchmark, bar, threshold, predicate or verdict contract was touched. After the fix the guard returns `NESTED_REFS_RESOLVED`, 0 unresolved (3 disclosed historical refs).

## 6. Environment and network disclosure (factory-wide requirement 30)

The producer image ships Python **3.14.4** and no `numpy`/`scipy`/`sklearn`, which `product.query.retrieval`'s import chain requires (`product/query/qmap.py:6`, `product/query/relevance.py:15`). Three free public-index packages were installed **before** execution: numpy **2.5.4**, scipy **1.18.1**, scikit-learn **1.9.1** — the exact numeric-library versions recorded by the prior runs 40153908549 and 40261335674. The interpreter version differs from those records (3.14.4 vs 3.12.3); that difference is disclosed and no interpreter or cross-machine byte-identity is claimed. No BLAS build, thread count or `PYTHONHASHSEED` pin is claimed.

Non-measurement network this run: three `pip install`s and `git fetch`/`git ls-remote` during reconnaissance; **zero** OpenCaseLaw, retrieval, embedding, model or paid-API calls. The measurement itself ran with `network_calls = 0`.

## 7. Ordered-work status (v68)

| item | status |
|---|---|
| (1) bypass-clause correction of record | **DISCHARGED** (`reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`); not re-run, measurement unchanged |
| (2) conditional post-repair re-measure | **NOT_YET_DISCRIMINATING** — the rejection/incumbent leg is landed, but the frozen 15-member family is 14/15 (accepted adjudication 40258497460); full protocol not executed, no synthetic stand-in, packet-of-record not scored, standing falsification not re-run |
| (3) standing falsification record of record | **KEPT**, untouched; this run adds a separate pre-registered recall measurement on new bytes and supersedes nothing |
| (4) the three non-blocking required fixes of `CYCLE_39965089504_GATE.json` | reported only where quoted; not quoted here |
| (5) no re-derivation of closed work | **HONOURED** — frozen bench, D2 profile and bypass diagnosis were not re-derived; no 174k benchmark run |

## 8. Recommendation

The concrete next step belongs to Core Product: treat the reranking recall loss as an open product defect — the current accepted head `7be4480e` still drops `bger_4A_219_2015`, `bger_4A_603_2014` (DE, business-judgment-rule) and `ge_gerichte_CAPH_107_2004` (FR, petty-theft-dismissal) out of the top-20 that its own input order kept, and the loss is in the known-relevant channel (5 → 3), not the counter channel. The product also needs to regenerate the 15th frozen-family member to unlock ordered item (2).

For this lane: `continue_recommended = false` — after this run there is no further same-question cycle with a discriminating purpose until Product changes either the retrieval/reranking code or the item-(2) family. This cycle is **PENDING_INDEPENDENT_AUDIT**; no claim here is promoted to accepted evidence before that audit. `accepted_run_id` remains `40258497460` (both halves of requirement 4 verified); cycle 40265377500 is accepted on both halves as an operational/test cycle and is disclosed rather than silently advanced.
