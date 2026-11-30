# FAST-MVP retrieval / counter-authority RECALL@K benchmark — run 46341648668

- **Verdict: `PRODUCT_FALSIFIED_RECALL_LOSS` (exit 1)** on the current accepted product head `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (accept product cycle **40284658455**).
- Machine record: `results/evaluation/fast_mvp_retrieval_recall_benchmark/46341648668.json` (sha256 `226f7042f5d3a53d3762fdeb54bb356f469eabd62655ba72b938d80f33761737`).
- Side-by-side: `results/evaluation/fast_mvp_retrieval_recall_benchmark/46341648668_COMPARISON_40261335674.json`.
- Direction v68. Offline, `network_calls = 0`, 24/24 cached envelopes replay with status 200. No universal-174k work.

## 1. Discriminating question and freeze

The instrument `evaluation/fast_mvp_retrieval_recall_benchmark.py` (sha256 `fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283`) was run unchanged. Its last accepted execution, run 40261335674, pinned product head `5fb312e4a71c99dce0ed6fbd2d3fce9a88ad6e68`. The mounted accepted product head is now `7be4480e`; both halves of factory-wide requirement 4 were checked this run: `/tmp/lex_accepted/product/results/audit/product/CYCLE_40284658455_GATE.json` reads `gate=PASS / safe_to_integrate=true / required_fixes=[]`, and `origin/lab/product` contains `7be4480e accept product cycle 40284658455`. Disclosed publication lag: `/tmp/lex_accepted/product/state/product.json` still reads `accepted_run_id = CYCLE_40269774540`; the two acceptance halves, not that pointer, decide the head.

Freeze-first records were written before execution:

- hypothesis `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_46341648668_HYPOTHESIS_V1.json` (sha256 `67c6e629ca9343cb685cad64c8f8572401ebc62aea989f548f7d17ce68acf65c`)
- freeze `evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_46341648668_FREEZE_V1.json`

Frozen inputs were re-hashed by the instrument before and after execution and did not drift: original hypothesis `a9fe256c…`, amendments `ce1a481d…`/`13f2eca1…`, spec `187b0e54…`, protocol digest `e1a0b18d…`, 24-envelope cache manifest `ffc78e55…`, accepted multilingual/provenance suite `tests/evaluation/test_retrieval_benchmark.py` sha256 `558e1f1b…`. No threshold, k, ground-truth id, population member, control or verdict contract was edited.

## 2. Measured result

The frozen rule is unchanged: exit 0 iff (a) every discriminating cell `product_retention@20 >= input_retention@20`; (b) micro-aggregate `product_hits@20 >= input_hits@20`; (c) no language with `input_hits@20 > 0` has `product_hits@20 < input_hits@20`.

| measured | value |
|---|---|
| verdict / exit | `PRODUCT_FALSIFIED_RECALL_LOSS` / 1 |
| cells / discriminating / not measured | 24 / 10 / 14 |
| aggregate `all` | input_hits **17** vs product_hits **15** of present_denominator 18 (retention 0.9444 → 0.8333) |
| aggregate `baseline` | input 5 → product 3 (n_cells 3) |
| aggregate `counter` | input 12 → product 12 (n_cells 7), **no counter-channel loss** |
| language `fr` / `de` / `it` | 4→3 false / 12→11 false / 1→1 true |
| controls | 10 recorded, 9 passed, `failed_controls = []`; the only failing row is `C7b_duplicates_reported_only` (V1_2 amendment; never gates) |
| rerank latency (reported only) | present in `rerank_latency_reported_only`; no threshold invented |

Two cells lose frozen authority IDs that the product's own candidate input kept in the top-20:

- `baseline:business-judgment-rule:de`: retention 1.0 → 0.0; `bger_4A_219_2015`, `bger_4A_603_2014`;
- `counter:petty-theft-dismissal:fr`: retention 1.0 → 0.6667; `ge_gerichte_CAPH_107_2004`.

This is a known-relevant-channel reranking loss (5 → 3); the counter channel shows no loss (12 → 12). It is exactly the retrieval-first failure the product mission forbids: a map cannot reveal an authority the retrieval/reranking layer dropped.

## 3. Pre-registered side-by-side against accepted run 40261335674

| field | 40261335674 (head `5fb312e4`) | 46341648668 (head `7be4480e`) | identical |
|---|---|---|---|
| verdict / exit | PRODUCT_FALSIFIED_RECALL_LOSS / 1 | PRODUCT_FALSIFIED_RECALL_LOSS / 1 | yes |
| claim rule, n_discriminating, aggregate, losses_by_cell, language_leg | — | — | **yes (all compared fields identical)** |
| failed_controls / n_controls / n_controls_passed | [] / 10 / 9 | [] / 10 / 9 | yes |
| frozen digests | `a9fe256c…` / `187b0e54…` | `a9fe256c…` / `187b0e54…` | yes |
| per-cell hits/retentions | 24 cells | 24 cells | **0 of 24 cells differ** |

H1 as pre-registered is **confirmed**: the defect persists on the newer shipping bytes. This is a confirmation on never-before-measured product bytes, not a second independent falsification of a different defect. Latency and numeric environment are published reported-only; they never soften either verdict.

## 4. Reuse-first and verification (executed, not only described)

- `tests/evaluation/test_retrieval_benchmark.py` (multilingual / provenance, protocol digest `e1a0b18d…`, **not edited**): shim re-execution `SHIM_PASS` 2 passed / 0 failed; record `results/evaluation/orchestration/46341648668_pytest_shim_multilingual.json`.
- `tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py`: `SHIM_PASS` 7/0; record `..._shim_recall.json`.
- `tests/evaluation/test_fast_mvp_current_head_ca_falsifier.py` + `tests/evaluation/test_counter_evidence_quality_benchmark.py`: `SHIM_PASS` 14 passed / 0 failed / 1 unsupported (unsupported never counted as passed); record `..._shim_ca.json`.
- Reusable comparison instrument `evaluation/fast_mvp_recall_run_compare.py` (new, lane namespace) produced the side-by-side record; it re-derives no frozen metric.
- Reusable pin verifier `evaluation/verify_run_artifact_pins.py` re-hashed every frozen artifact and the current run's own hypothesis/freeze/result/comparison files: `ALL_PINS_MATCH`, zero failures; record `results/evaluation/orchestration/46341648668_pin_verification.json`. It modified no frozen artifact and re-derived no frozen metric.
- `evaluation.lane_suite`: `PASS` 88/89 (pytest absent, standing disclosure), record `results/evaluation/lane_suite/46341648668.json`; `evaluation.state_integrity_gate`: `ALL_CHECKS_PASS` 11/11, record `results/evaluation/orchestration/46341648668_state_integrity_gate.json`.
- The shim runner is not pytest: pytest is absent in this image and unsupported cases are never counted as passes.

## 5. Environment and network disclosure (factory-wide requirement 30)

Packages installed before execution in `/tmp/opencode/venv_eval` from the free public index: Python 3.14.4, numpy **2.5.5**, scipy 1.18.1, scikit-learn 1.9.1. Run 40261335674 recorded numpy 2.5.4 on Python 3.12.3; this drift is disclosed, and **no** version-parity, BLAS, thread-count or cross-machine byte-identity claim is made. Non-measurement network: the three pip installs only; zero OpenCaseLaw, model, embedding or paid-API calls. Measurement network: 0.

## 6. Claim ceiling and ordered-work status

This run proves only that, on these 24 cached FR/DE/IT cells with the frozen ID sets at k=20, the current product reranking order drops three authorities its own input order kept. It does not prove absolute retrieval quality, any frozen bar met, serving readiness, or jurist utility.

| v68 ordered item | status this cycle |
|---|---|
| (1) bypass-clause correction of record | already discharged elsewhere; not re-run, 40105794124 measurement unchanged |
| (2) conditional post-repair re-measure | **NOT_YET_DISCRIMINATING**; not executed (no post-repair content bundle scored, no `d2_path_scope_probe`, no packet-of-record bytes, no synthetic stand-in) |
| (3) standing falsification record | **KEPT** unchanged; this recall measurement supersedes nothing |
| (4) non-blocking fixes of `CYCLE_39965089504_GATE.json` | reported only where those counts are quoted; not quoted here |
| (5) no re-derivation of closed work | honoured: no D2 profile, no bypass diagnosis, no 174k benchmark |

Posture flags stay false (`human_gate_ready`, `machine_gate_ready`, `ready_for_owner_session`), `owner_decision_required = false`, both DO-NOT-SERVE orders stand, no packet admission is certified, and the comparative map-versus-ranked-list half stays NOT SCORED.

## 7. Recommendation

The concrete next step belongs to Core Product: treat the reranking recall loss as an open product defect at head `7be4480e` and re-measure with the same frozen instrument after any retrieval/reranking change. For this lane, `continue_recommended = false` until Product changes the reranking code or unlocks ordered item (2). This cycle is **PENDING_INDEPENDENT_AUDIT**; it is not accepted evidence before the independent gate, and its own run id is not used as `accepted_run_id`.
