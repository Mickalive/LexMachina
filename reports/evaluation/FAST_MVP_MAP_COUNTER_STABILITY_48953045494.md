# FAST-MVP query-map counter retention & same-input cluster reproducibility

- **Run:** 48953045494 (GitHub), lane `evaluation`, factory direction **v68**
- **Branch:** `lab/evaluation`
- **Mount:** `/tmp/lex_accepted/product` @ `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
  (accepted pointer `CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`)
- **Verdict (v2, claim-bearing):** `MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT`
  (exit 1) — counter-authority retention **holds**; the shipped cluster partition is
  **not a function of the served decision set**.
- **V1 (preserved):** `NOT_MEASURED_VACUOUS` (exit 2), two control-scope defects.
- **Audit:** `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`.
  No serve verdict, no packet admission, no human-gate claim, no bar movement,
  no universal-174k benchmark, no network calls.

## Why this cycle

v68 ordered item (2) is a **conditional re-measure** that is still gated:
on the current mount the post-repair `content_filter` family has
**server/served 3 < 4** and packet-of-record `39319405429` remains
counter-vacuous, so item (2) is `NOT_YET_DISCRIMINATING`. Items (1)/(4) are
report-only and item (3) is closed. Per the FAST-MVP directive this cycle
builds the smallest *new* executable retrieval/counter-authority benchmark that
can falsify the query-map product, reusing the accepted frozen matcher.

No existing benchmark measured the **shipped map** itself: `fast_mvp_counter_reach_benchmark`
and the frozen retrieval bench measure retrieval, `product_counter_recall`
measured one served packet (v56, `FAIL_PARITY_REGRESSION`), and
`post_repair_family_ca_falsifier` measured counter-evidence quality. The open
product question is: *does the shipped map drop a known counter authority, and
does its cluster partition reproduce?*

## Population (frozen before v2 execution)

All `*.bundle.json` under `offline_slice/` + `server_slice/` carrying
`provenance.counter_evidence_span.content_filter` (the v68 post-repair
generation), **52 bundles**, each sha256 recorded in the result:

| slug | query | bundles | same-query reference |
|---|---|---:|---|
| rent-default | FR long (`Sous quelles conditions…`) | 21 | `offline_slice/40247189361-rent-default` |
| rent-default | DE short (`Kündigung Mietvertrag Mietrecht`) | 3 | `server_slice/40247189361/served.bundle.json` |
| corporate-criminal-liability | FR | 9 | `offline_slice/40247189361-corporate-criminal-liability` |
| business-judgment-rule | FR | 10 | `offline_slice/40247189361-business-judgment-rule` |
| petty-theft-dismissal | FR | 9 | `offline_slice/40247189361-petty-theft-dismissal` |

Pre-repair bundles (no `content_filter`) are excluded and counted. The server
short-query → `rent-default` map is a **disclosed analyst assumption** (same
Art. 257d OR subject as the FR baseline); every other query is an exact match
to the frozen spec baseline. Known counter authorities are the frozen spec's
**28** ids; matching uses the accepted
`evaluation.retrieval_gate.gates.match_authorities`, so `bge_BGE_117_II_415`
and `bge_117 II 415` both normalise to `117ii415` (control C5).

## V1 — preserved vacuous result

V1 applied two controls that were under-specified and failed, so the
pre-registered verdict was `NOT_MEASURED_VACUOUS`:

1. **C6:** the rule "exactly one 40247189361 reference per *slug*" failed because
   rent-default has **two** same-query references (offline FR + server DE).
   The rule should be per **(slug, query)**.
2. **C7:** the frozen retrieval `source_validity_rule` language clause
   (`language in {de,fr,it}`) was applied as a map gate; **13/52** bundles carry
   decisions annotated `language="und"` (195 rows).

V1 is kept untouched at
`results/evaluation/fast_mvp_map_counter_stability/48953045494.json`
(sha256 `dfc1e7bc…f212f9c`). V2 corrects the two scopes, keeps R1 unchanged, and
**narrows** S1 to identical-decision-set pairs (stricter, removes the
input-set confound). The correction and pre-freeze disclosure are in the v2
hypothesis.

## V2 result

All 11 gating controls hold; two in-process runs are byte-identical.

### R1 — counter-authority retention: **HOLDS**

For every same-query group, every bundle retains every known counter authority
present in the accepted `40247189361` reference. **0 retention losses** across
52 bundles. `present` counts per reference:

| group | reference present / 28-family |
|---|---:|
| rent-default FR | 7 / 9 |
| rent-default DE (server) | 1 / 9 |
| corporate-criminal-liability | 5 / 6 |
| business-judgment-rule | 4 / 4 |
| petty-theft-dismissal | 8 / 9 |

### S1 — same-decision-set partition reproducibility: **FALSIFIED**

242 eligible pairs share an **identical canonical decision set** within the same
declared group, with distinct bundle bytes. **31/242 (12.8%) have a different
partition.** Exact identity was required; no threshold was tuned.

| slug | same-set pairs | different partition | agreement |
|---|---:|---:|---:|
| rent-default FR | 138 | **30** | 0.868687 |
| business-judgment-rule | 29 | **1** | 0.781414 |
| corporate-criminal-liability | 36 | 0 | 1.0 |
| petty-theft-dismissal | 36 | 0 | 1.0 |
| rent-default DE (server) | 3 | 0 | 1.0 |

The failures concentrate in the **2026-10-25T20:46–20:50 batch**:
`offline_slice/20261025T204600Z/rent-default` and `…205046Z` differ from all
other rent-default bundles (30 pairs), and `20261025T204630Z/business-judgment-rule`
differs from the accepted reference (1 pair).

**Concrete same-input example** (`20261024T185212Z` vs `20261025T204600Z`,
rent-default FR):

- both serve **exactly the same 100 canonical decisions** (symmetric difference 0);
- same declared `map_component=query-conditioned-tfidf-v45`,
  `geometry_variant=incumbent`, same `product_selection.method`,
  `product_rerank.method`, fixture/mode;
- **53/100 decisions receive a different raw `cluster_id`**;
- cluster sizes: `[4,7,35,14,12,10,7,11]` vs `[4,12,27,8,10,17,15,7]`;
- top rerank scores are near-identical (e.g. `0.275632` vs `0.275276`), so this
  is not a retrieval-content difference.

**Why this matters:** the visible map (the thing a jurist sees) is not a function
of the visible decisions. Reloading the same result set can present a different
cluster structure.

### Cause is NOT attributable — provenance gap (D3)

**0/52** bundles carry a commit id. In the example above the pre-selection
`retrieved_pool` differs (165 vs 160, `dropped_after_rerank` 65 vs 60), and the
provenance does not record the clustering input set or any seed. So the
difference is consistent with a code change, run-to-run nondeterminism, or
clustering over a different pre-selection pool — and **the committed artifacts
cannot distinguish these**. The verdict is therefore worded as
"not reproducible on the identical *served* decision set", not "nondeterministic".

### Descriptive signals

- **D2 counter visibility (reference bundles).** The FR rent-default map places
  the key limiting authority `bge_BGE_117_II_415` at rank **2** in a 26-member
  cluster; the DE **server** served map places it at rank **27** and surfaces
  only **1/9** frozen rent-default counter authorities vs **7/9** for the FR
  offline map (different query/population; reported, not gated). In
  business-judgment, `bge_BGE_139_III_24` is rank 4 but flagged `is_outlier`.
- **D4 language metadata.** 13 bundles / 195 decisions carry `language="und"`.
  Reported prominently; not gated (the frozen language clause is scoped to the
  retrieval baseline pool). This is a real provenance/metadata gap.
- **S1b cross-set pairs.** 88 pairs in one group retrieve **different** decision
  sets; 30 have different partitions. Descriptive only — cannot separate
  nondeterminism from input-set dependence.

## Controls (all gating controls pass in v2)

C1 frozen spec sha `187b0e54…`; C2 mount head `fe3e1030…`; C3 identity liveness;
C4 discrimination liveness; C5 id-form liveness (`117ii415`); C6 known ids = 28;
C7a row id/url validity (0 bad rows); C8 duplicate-core control (0 conflicts);
C9 all queries mapped; C10 one same-query reference per group with non-empty
reference presence; C12 two in-process runs identical. V1's C7 language gate is
retained only as descriptive D4, with the scoping justification frozen.

## Contract tests

`evaluation.no_pytest_runner` (pytest absent in this image):
**16 passed, 0 failed, 0 skipped, 0 unsupported** across
`tests/evaluation/test_fast_mvp_map_counter_stability.py` and
`…_v2.py`.
Two *test-only* assertion bugs found on first run were corrected; the instrument
and frozen metric are unchanged (see
`evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_TEST_CORRECTION_V1.json`).

## Claim ceiling

Read-only, offline, on committed accepted bundles at a pinned head. It shows:
(R) the v68 `content_filter` family preserves the known counter authorities of
the same-query accepted reference; (S) the shipped cluster partition is not
reproducible even when the served decision set is identical. It does **not**
measure live retrieval, answer correctness, jurist utility, packet admission or
serve readiness, and it does **not** attribute the partition difference to a
commit.

## Recommendation

**PIVOT_WITHIN_MISSION — Product, then Evaluation.**

1. **Product:** record `commit_id`, the clustering **input set / n_first_map**
   actually clustered, and any seed / version in bundle provenance; then make
   the map partition deterministic for a fixed served set (or canonicalise
   cluster labels so a partition difference is observable from the bundle).
2. **Evaluation:** after Product ships a provenance-carrying regeneration,
   re-run this S1 on the new family. Until then a same-question evaluation
   re-run is zero-delta, so `continue_recommended=false`.
3. The v68 item-(2) conditional re-measure stays blocked (server/served 3 < 4;
   packet of record vacuous); this cycle does not change that.
