# FAST-MVP rank-fusion (RRF) benchmark — run 47728627507

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP (offline, network_calls=0)
**Verdict:** `RRF_INSUFFICIENT_AT_BUDGET` (exit 1)
**Controls:** 11/12 pass; the one non-passing control is C8, `REPORTED_ONLY`
(frozen-cache duplicate cores), which cannot favour any arm. `failed_controls=[]`.
**Claim-bearing run:** `47728627507` · **Audit:** `PENDING_INDEPENDENT_AUDIT`
(`accepted_as_evidence=false`)
**Product mount:** `/tmp/lex_accepted/product` @
`7d92530c1495822c3c7adc068409ac8f3f619480` (accept product cycle 47627550928,
"cluster focus"; **newer** than the `7be4480e` head used by the prior FAST-MVP
cycles — control C11 confirms the B/C/M reach unions are unchanged).

---

## 1. The question this cycle had to answer

Cycle `47323519861` measured the counter-preserving remedy (CPM) and found
`REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE`: a frozen counter quota recovers
the counter channel's reach but drops baseline-authority ids. It handed the
lane one untested composition: **rank fusion** of the two independently reranked
channel heads. This cycle measures the cheapest, most standard such composition
— **reciprocal rank fusion (RRF)** — offline, on the same frozen cache and the
same list budget, before Product invests in a live multi-channel implementation.

Frozen question: *at the fixed list budget k=20, does a frozen offline RRF of the
two independently reranked channel heads (B = baseline pool + user query,
C = counter pool + counter query) reach every frozen known counter authority the
dedicated counter channel (C) reached alone on every question, while also
reaching every frozen known counter and relevant authority the baseline channel
(B) reached?*

It is a new composition measurement, not a re-run of any prior bench. The B/C/M
reach unions are recomputed only to satisfy control C11 (exact reproduction of
the committed `47292473016` record on the new product head).

## 2. What was frozen before execution

Freeze-first commit `391adb1a8`.

* Hypothesis `evaluation/FAST_MVP_RANK_FUSION_47728627507_HYPOTHESIS_V1.json`
  sha256 `663760a6fd8060fafb627fe91f3e85995972e88530792f0f46e6d069e9e0e08c`.
* Freeze record `evaluation/FAST_MVP_RANK_FUSION_47728627507_FREEZE_V1.json`
  sha256 `f58105ea2266d7d4660fc1390c77ff8b3a96a823b5d1c7e8bc8014eb7f7cf07f`.
* Instrument `evaluation/fast_mvp_rank_fusion_benchmark.py`
  sha256 `97a130061c689e3b0d457a41515933210108c6b639b6bdb274a7882ff2a10e04`.
* Contract tests `tests/evaluation/test_fast_mvp_rank_fusion_benchmark.py`
  — 11/11 pass.

**Population.** The same 4 frozen questions × baseline|counter × fr|de|it = 24
cached OpenCaseLaw cells, 28 frozen `known_counter_ids` (0+3+1+... per the frozen
spec's 28 total) and 9 frozen `authority_ids`. Frozen spec
`evaluation/retrieval_gate/frozen_retrieval_benchmark.json` sha256
`187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`; cache
manifest `8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047`.
Label soundness is not re-verified.

**k:** 20 primary; 10 reported-only.

**Arm.** `RRF(b,c) = Σ 1/(rrf_k + rank)` over B's and C's reranked id lists,
first k unique non-empty ids in fused order (`rrf_k = 60` primary; 0/10/60 in
sensitivity). This is an **offline proxy** for multi-channel fusion, not the
live product's union.

**Metrics.**
* `recover_counter`: on every question, C's frozen counter reach ⊆ RRF counter
  reach.
* `noharm_counter` / `noharm_relevant`: B's frozen counter / relevant reach ⊆
  RRF counter / relevant reach, per question.
* `success`: recover AND noharm on every question.
* Verdict precedence: `RRF_SUCCESS_AT_BUDGET` →
  `RRF_RECOVERS_COUNTER_BUT_TRADES_BASELINE` →
  `RRF_INSUFFICIENT_AT_BUDGET` (chosen).

Reach uses the accepted `reach_and_present` row-core helper. An exact-`decision_id`
re-implementation is `REPORTED_ONLY` and can never set a gate or verdict.

**Pre-freeze disclosure.** Before freezing we inspected only (a) the frozen pool
structure and raw/product ranks, (b) the committed `47292473016` B/C/M reach
unions and their reproduction on the current mount, and (c) syntax/import
checks. The RRF verdict, the splice frontiers and every per-question success
flag were **not** observed before the freeze (see `pre_freeze_disclosure` in the
freeze record).

## 3. Result

Primary RRF (k=20, rrf_k=60): **`success=false`, `all_recover=false`,
`all_noharm=false` → `RRF_INSUFFICIENT_AT_BUDGET`.**

| question | recover (vs C) | noharm counter (vs B) | noharm relevant (vs B) | missing id |
|---|---|---|---|---|
| corporate-criminal-liability | ✅ | ✅ | ✅ | — |
| rent-default | ❌ | ✅ | ✅ | C only: `zh_mietgericht_MB170006-L` |
| business-judgment-rule | ✅ | ✅ | ❌ | B relevant: `bger_4A_219_2015` |
| petty-theft-dismissal | ✅ | ❌ | ✅ | B counter: `ar_gerichte_KG_ARGVP_2005_3462` |

So label-free RRF **fails in three distinct ways on three different questions**:
it (i) fails to lift a counter-only German authority (`zh_mietgericht_...`) into
the fused top-20 on rent-default, (ii) displaces a baseline relevant authority
(`bger_4A_219_2015`) on business-judgment-rule, and (iii) displaces a
cross-language single-channel baseline counter (`ar_gerichte_KG_ARGVP_2005_3462`)
on petty-theft-dismissal. This is the same loss mode that motivated the
counter-preserving remedy, reproduced under a different composition rule.

**RRF sensitivity (reported-only).** rrf_k ∈ {0, 10, 60} all yield the same
verdict; no rrf_k rescues the three losses. The losses are therefore structural
to rank fusion on this frozen population, not a tuning artifact.

## 4. Diagnostics (REPORTED-ONLY, never product claims)

These diagnostics bound *whether headroom exists*; they are not candidate
products.

* **Oracle reach-protected splice** (uses frozen labels, an **upper bound**):
  q=15/20 succeeds on all four questions with no missing counter or relevant ids
  in every case. Headroom **does** exist at k=20 if the composition is allowed to
  know which ids matter.
* **Label-free overlap-protection splice** (no labels; protects ids that appear
  in both channels): q=15/20 recovers all counter ids and preserves all baseline
  *relevant* ids, but still **drops `ar_gerichte_KG_ARGVP_2005_3462`** on
  petty-theft-dismissal (`noharm_counter=false`). The simple label-free proxy
  therefore reproduces the RRF failure on exactly the cross-language case.
* **Exact-id divergence (reported-only):** `bstger_BG.2016.5` is exact-only on
  corporate-criminal-liability/de for B, C and M; the accepted row-core reach
  also counts it. This cannot favour an arm (it is identical across B/C/M) and
  is recorded, not gated.

**Reading.** RRF is measured to its boundary. The oracle splice shows the list
budget is sufficient, and the overlap splice shows *a* label-free protection
signal is insufficient on cross-language ids. The remaining question — what
label-free importance signal protects single-channel cross-language baseline
ids — is a **product/hypothesis choice**, not another mechanical re-run of the
same composition family.

## 5. Controls

C1 frozen-spec digest · C2 cache raw-sha rehash (24/24 cells) · C3 non-vacuity
(28 counter, 9 authority) · C4 determinism (replay + reranker identical) ·
C5 source-validity · C6 offline/no-network (24/24 from cache) · C7 pins
before/after · C9 metric liveness · C10 named-anchor presence
(`ge_gerichte_CAPH_107_2004`, product rank 22) · C11 M-reproduction
(prior `47292473016` sha `fc6677023084d12c46fccfe81f08cd98e57917ac9c5dde24bb01c3dc781dc093`)
· C12 fusion-construction validity — **all pass**. C8 duplicate-core check is
`REPORTED_ONLY` and non-blocking; `failed_controls=[]`.

## 6. Replication and reproducibility

* Replication artifact
  `results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507_replication.json`
  sha256 `7b4202f49046d8ac7dff21a639235ff298fb64baea98a3b820f7bc6fc8473935`;
  the second execution is structurally identical to the first.
* Reproducibility comparison `..._REPRODUCIBILITY.json` sha256
  `5603b00eb43e97117b1f27095626441fb560525a9ea0b54676f51390381cccb1` reports
  `differing_keys=[]` after excluding timing/environment/rehash fields.

## 7. Reused multilingual / provenance / contract suites

Per the dispatch instruction to reuse existing suites, run via
`evaluation/run_reused_multiling_prov_tests_47728627507.py` →
`results/evaluation/orchestration/47728627507_reused_tests_multiling_prov.json`.

* Multilingual / provenance / boilerplate: **71/72** — the single failure is the
  **pre-existing** `test_mount_provenance_gate.py::test_check_provenance_on_the_committed_tree_does_not_re_derive`
  (state lacks the `mapping_free_recall_falsifier.product_mount_head` pointer;
  this run touched no provenance source). Disclosed, not a regression.
* FAST-MVP contract suites (incl. the new rank-fusion suite): **63/63**.
  (A separate, unrelated `tests/evaluation/test_state_preservation_guard.py`
  also fails on a stale hard-coded `accepted_run_id == 40159747851`; it was
  already failing at freeze commit `391adb1a8` where the accepted run was
  `40258497460` — pre-existing, not touched by this cycle, and not part of the
  reused suite above.)
* Disclosure side-effect: the disclosure suite writes over the tracked
  `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json`.
  Its committed bytes were restored (sha `07dff416…`, identical) and the live
  output was re-homed under `47728627507_local_reexec.json` per the F-3B
  append-only rule.

## 8. What this cycle does and does not claim

Establishes: on the frozen 4-question/24-cell population at k=20, a frozen
offline RRF proxy of the two reranked channel heads does **not** recover frozen
counter authority while preserving frozen baseline counter and relevant
authority; the failure is insensitive to rrf_k and reproduces the
cross-language loss mode. An oracle splice shows budget headroom exists; a
simple label-free overlap splice does not capture it.

Does **not** claim: live product union behaviour, the actual live RRF
implementation, absolute retrieval quality/recall, answer correctness, label
soundness, jurist/visual utility, serving readiness, or any live network
property. No frozen bar/rubric/threshold/predicate/verdict contract was edited;
no universal-174k benchmark was run; `network_calls=0`.

## 9. Reproduction

```bash
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python -m evaluation.fast_mvp_rank_fusion_benchmark \
  --run-id 47728627507 \
  --out results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/run_reused_multiling_prov_tests_47728627507.py
```
