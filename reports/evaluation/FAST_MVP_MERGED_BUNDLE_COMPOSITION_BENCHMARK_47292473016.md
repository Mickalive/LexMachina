# FAST-MVP merged-bundle composition benchmark — run 47292473016

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP (offline, network_calls=0)
**Verdict:** `MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY` (exit 1)
**Controls:** 10/11 pass; the one non-passing control is C8, `REPORTED_ONLY` (frozen-cache duplicate cores), which cannot favour any arm.
**Claim-bearing run:** `47292473016` · **Audit:** `PENDING_INDEPENDENT_AUDIT` (`accepted_as_evidence=false`)
**Product mount:** `/tmp/lex_accepted/product` @ `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (accept product cycle 40284658455; unchanged since the prior FAST-MVP cycle)

---

## 1. The question this cycle had to answer

The product does not serve one query channel. It retrieves a broad pool, injects
explicit counter-intent candidates, and then applies **one** shipped rerank
against the user's natural-language question. The FAST-MVP program had measured
the pieces but never that composition:

| prior run | what it measured | what it did not measure |
|---|---|---|
| 47238138383 | counter plan reach in **input** order | no shipped rerank |
| 47065210832 | per-cell retention of the shipped reranker on the counter channel | no merged pool |
| 47068475839 | attribution of the one surviving counter-cell loss | no merged pool |
| 47280734286 | counter-only vs baseline-only product reach, each channel reranked by **its own** query | no merged pool |

This cycle reranks the **merged** baseline ∪ counter pool. It is the
"merged-bundle composition" step that 47280734286 named, executed now on the
same frozen cache and the unchanged product head.

Frozen question: *does the product-facing merged composition still reach every
frozen known counter authority the dedicated counter channel reached alone, and
does it add any over the baseline-only channel?*

## 2. What was frozen before execution

Freeze-first commit `6c55a10e`; hypothesis
`evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json`
sha256 `582598572a8180b3511ce3a54ad8b1ef8be11eac19034686ac732f8f8a2da980`.

* **Population:** the same 4 frozen questions × baseline|counter × fr|de|it =
  24 cached OpenCaseLaw cells. 28 frozen `known_counter_ids` (9+6+4+9), applied
  identically to every arm. Label soundness is not re-verified.
* **k:** 20 primary; 10 reported only.
* **Merged pool (frozen):** baseline rows in baseline return order, then every
  counter-only row (exact `decision_id` dedupe) in counter return order. A
  frozen **offline proxy** for the live product's multi-channel union, not the
  live union itself.
* **Arms:**
  * `B` = baseline pool, shipped reranker, user query;
  * `C` = counter pool, shipped reranker, counter query;
  * `M` = merged pool, shipped reranker, **user query** (product-facing verdict arm);
  * `Mx` = merged pool, shipped reranker, counter query (diagnostic only).
* **H1 (merge-bury falsifier):** on every question `C ∪ ⊆ M ∪`.
* **H2 (no-net-value falsifier):** on at least one question `M ∪ \ B ∪` is non-empty.
* **Verdict precedence:** vacuous → `MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY` →
  `COUNTER_CHANNEL_ADDS_NOTHING_AFTER_MERGE` → `MERGED_BUNDLE_PRESERVES_COUNTER_AUTHORITY_AND_ADDS_NET_REACH`.

A reporting-only instrument defect was found during calibration: the anchor
`product_rank` printed `null` because a row-index helper was fed decision-id
strings. It never affected reach, any set comparison, a control or the verdict.
The calibration artifact is preserved at
`results/evaluation/fast_mvp_merged_bundle_composition_benchmark/47292473016_calibration_v1.json`
(sha256 `011a9dfa…`); freeze amendment V1_1 pins the corrected instrument
(sha256 `5c69bdca…`). Calibration and final differ in exactly five fields: three
reported-only anchor ranks, C10's reported rank, and the freeze-record path.
Every reach set, claim field, cell and question record is identical.

## 3. Result

All 28 frozen ids are present in the merged pools (non-vacuous). Union reach per
question under the shipped reranker:

| question | B baseline | C counter-only | **M merged + user query** | Mx merged + counter query (diag) | departed from C | added over B |
|---|---:|---:|---:|---:|---|---|
| rent-default | 0 | 2 | **1** | 3 | `bge_BGE_117_II_415` | `zh_mietgericht_MB170006-L` |
| corporate-criminal-liability | 3 | 3 | **3** | 4 | `so_gerichte_BKBES.2026.74` | — |
| business-judgment-rule | 1 | 1 | **1** | 1 | — | — |
| petty-theft-dismissal | 5 | 5 | **6** | 6 | — | `bge_BGE_124_III_25` |

**H1 is falsified on 2 of 4 questions.** The product-facing merged composition
loses a known counter authority that the dedicated counter channel reached under
the shipped reranker:

* `rent-default` / fr: `bge_BGE_117_II_415` is counter-product ranked in the top 20
  and merged-counter-query ranked in the top 20, but the merged **user-query**
  rerank drops it out of the top 20.
* `corporate-criminal-liability` / de: `so_gerichte_BKBES.2026.74` is the sole
  counter-only increment reported by 47280734286; it survives both the counter
  query and the merged-counter-query rerank, but the merged **user-query** rerank
  drops it. On this question the merged composition therefore adds **nothing**
  over baseline (`M = B`).

**H2 still holds** (rent-default and petty-theft add a counter authority over
baseline), so this is not `COUNTER_CHANNEL_ADDS_NOTHING_AFTER_MERGE`; it is the
higher-precedence merge-bury falsification.

## 4. Mechanism: it is the user-query stage, not the pool union

The frozen diagnostic decomposition is unambiguous:

* `diagnostic_pool_merge_loss` (`C \ Mx`) is **empty on all four questions** —
  adding baseline rows to the counter pool and reranking with the counter query
  buries nothing.
* `diagnostic_user_query_loss` (`Mx \ M`) carries both departures —
  `bge_BGE_117_II_415` (+ `gr_gerichte_PKG_2010_20`) on rent-default and
  `so_gerichte_BKBES.2026.74` on corporate-criminal-liability.

So the loss is not the union. It is the single **user-question rerank** applied
after early fusion. Under the counter-intent query the same merged pool keeps
the counter authority (Mx = 3 and 4 respectively); under the user question it
falls below the k=20 head.

The named anchor `ge_gerichte_CAPH_107_2004` (`counter:petty-theft-dismissal:fr`)
stays present but buried: counter-product rank 22 (reproducing the pending
47065210832 loss without re-deriving it), merged user-query rank 67,
merged counter-query rank 73. Presence is the only gated property; ranks are
reported, never gated.

## 5. Controls

| control | result |
|---|---|
| C1 frozen spec digest | PASS |
| C2 cache raw-sha rehash + alignment (24/24) | PASS |
| C3 non-vacuity (merged pool) | PASS |
| C4 determinism (2 replays, 2 reranker arms) | PASS |
| C5 source validity (accepted predicate) | PASS |
| C6 offline / no network | PASS |
| C7 pins before/after (hypothesis, spec, mount head) | PASS |
| C8 duplicate cores | **REPORTED_ONLY** (false — known frozen-cache property, all arms) |
| C9 metric liveness (empty=0, oracle reaches present) | PASS |
| C10 named anchor presence | PASS |
| C11 merged construction validity | PASS |

Replication: `47292473016_replication.json` is identical to the primary after
stripping timestamps/environment/rehash/replay/cache-manifest
(`identical_excluding_timing_environment_rehash=true`).

## 6. What this does and does not claim

**Claims:** on the frozen 24-cell cached population at k=20, the shipped
`rerank_product_bundle` applied to the merged baseline+counter pool with the
user's question does not preserve two counter authorities the dedicated counter
channel reached alone, and the mechanism is the user-query rerank stage rather
than the union. This falsifies the frozen H1.

**Does not claim:** absolute retrieval quality/recall; the live product's actual
multi-channel union (the merged pool is an offline proxy); answer correctness;
label soundness; jurist utility; serving readiness; cluster/visual utility; any
live network property; any bar, packet or serve verdict. No frozen bar, rubric,
threshold, predicate or verdict contract was edited, and no prior benchmark was
re-run.

## 7. Hand-off to Core Product

The product-facing composition quietly converts the counter channel's dedicated
reach into baseline-only reach on corporate-criminal-liability and loses a
counter authority on rent-default. Two implementation options are consistent
with this measurement, and Product owns the choice:

1. **Late fusion:** rerank the baseline pool with the user query and the counter
   pool with the counter-intent query, then merge the two ranked lists with a
   quota that keeps the counter-channel top-k visible; or
2. **Counter-preserving merge:** after the user-query rerank of the merged pool,
   splice/retain the counter-channel's top-k counter authorities (the remote-head
   recall pattern already used for federal rows), rather than relying on the
   shared TF-IDF order.

Do **not** disable the federal remote-head-recall splice on this evidence; this
benchmark does not test it.

## 8. Reproduction

```bash
# freeze-first artifacts (committed before execution)
python -m evaluation.fast_mvp_merged_bundle_composition_benchmark \
  --run-id 47292473016 \
  --out results/evaluation/fast_mvp_merged_bundle_composition_benchmark/47292473016.json
# exits 1 with MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY

python -m pytest -q \
  tests/evaluation/test_fast_mvp_merged_bundle_composition_benchmark.py \
  tests/evaluation/test_fast_mvp_counter_channel_value_benchmark.py \
  tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py \
  tests/evaluation/test_fast_mvp_shipping_reranker_recall_benchmark.py
```

Artifacts: `results/evaluation/fast_mvp_merged_bundle_composition_benchmark/`
(`47292473016.json`, `_replication.json`, `_REPRODUCIBILITY.json`,
`_calibration_v1.json`).

## 9. State / ordered work

Ordered item (1) remains discharged; item (2) remains `NOT_YET_DISCRIMINATING`
(the frozen family is still 14/15); item (3) the standing falsification record
is kept and was not re-run; item (4) not re-derived; item (5) honoured — this is
a new composition measurement, not a re-derivation of the frozen bench, the D2
profile or the bypass diagnosis, and it runs no universal-174k benchmark.
`accepted_run_id` stays `40258497460`; this run is `PENDING_INDEPENDENT_AUDIT`,
`accepted_as_evidence=false`; `continue_recommended=false`;
`packet_admitted=false`; `human_gate_ready=false`; `machine_gate_ready=false`;
`owner_decision_required=false`.

## 10. Verification, state update and known pre-existing test state

**Freeze-before-execution.** Hypothesis, instrument and contract test were
committed in `6c55a10e` before the claim-bearing run. The only amendment,
`..._FREEZE_V1_1.json`, is reporting-only (anchor `product_rank` helper) and
pins the corrected instrument `5c69bdca…`; hypothesis sha `58259857…`, freeze
population, metric, controls and verdict rule are unchanged. No frozen spec,
test, bar or prior result was edited.

**Re-execution contract.** `81/81` tests pass across the five FAST-MVP /
multilingual / provenance suites recorded in
`results/evaluation/orchestration/47292473016_reused_tests.json`. A broader
100-test lane run (adding the state-integrity, nested-refs, disclosure and
preservation guards) passes `99/100`. The single failure is **pre-existing**:
`tests/evaluation/test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity`
asserts `accepted_run_id == 40159747851`, but `accepted_run_id` was already
`40258497460` at HEAD `12a0fae8` (the commit that last touched the test). This
cycle did not change `accepted_run_id`; the stale assertion is recorded, not
silently patched, because the failing test is a preservation guard.

**State update.** `evaluation/state_update_47292473016.py` additively updated
both state files: `github_run`/`proposed_run_id` `47280734286 → 47292473016`,
`audit_status`/`current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT`, a new
`fast_mvp_merged_bundle_composition_benchmark_47292473016` block, a
`state_update_47292473016` block, the `next_recommendation` paragraph prepended
with the entire prior text preserved after `PRESERVED PRIOR TEXT:`, and this
run's artifacts appended to `evidence_refs` with `evidence_refs_n` re-derived
(root `320`, lane `227`). No key or ref was removed; `accepted_run_id` stays
`40258497460`; `continue_recommended`, `packet_admitted`, `human_gate_ready`
and `machine_gate_ready` stay `false`.

**State-integrity gate.** `evaluation/state_integrity_gate.py --run-id
47292473016` returned `ALL_CHECKS_PASS`, exit `0`, `11/11` checks, including
`evidence_refs_n` equality and every ref resolving, on the final state
(`results/evaluation/state_integrity_gate/47292473016.json`).
