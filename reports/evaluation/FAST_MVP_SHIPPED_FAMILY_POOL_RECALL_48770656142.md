# Fast-MVP shipped-family known-authority pool recall — run 48770656142

- Direction: v68 · verdict: **MEASURED** · result: **SHIPPED_FAMILY_POOL_REACH_HELD**
- exit code **0** · falsification_proven: **False**
- Controls: **7/7 held** (`C1`–`C7`)
- Product mount head: `de704d48d7235736b17e4d50f6e6617c3c0459c8`
- Requirement-4 both halves met: **True** (`accepted_run_id=CYCLE_40284658455`, `accepted_commit=7be4480e…`, gate `PASS` / `safe_to_integrate=true` / `required_fixes=[]`)
- Artifact: `results/evaluation/fast_mvp_shipped_family_pool_recall/48770656142.json`
- Freeze: `evaluation/FAST_MVP_SHIPPED_FAMILY_POOL_RECALL_48770656142_HYPOTHESIS_V1.json` + `…_FREEZE_V1.json` (rev 2), committed **before** execution
- Reuse suites: `results/evaluation/orchestration/48770656142_reused_tests_multiling_prov.json`

## 1. The question

On the **51 shipped bundles** Product presents as its ordered-work-(1)+(2) success
(every `results/product/{offline,server}_slice/*/*.bundle.json` carrying
`provenance.counter_evidence_span.content_filter`), does each admitted bundle's
retrieved decision pool still contain

- the **FROZEN known relevant authority ids**, and
- the **FROZEN known contrary/limiting authority ids**

of the frozen question that bundle serves — and does the shipped family cover
the three required query languages?

Admissibility is **filename-stem set identity** with a frozen slug: 48 offline
bundles are admissible, the 3 `server/served` fixtures are **excluded** (not
failures). There is no analyst subject mapping of any kind, which is why this
is not a re-issue of the retracted `product_counter_recall` — that retraction
was caused by an analyst query→bundle mapping. This measures **pool presence
(the retrieval leg) only** and claims nothing about the counter channel's
behaviour.

## 2. Leg A — claim-bearing pool recall: **HELD**

| frozen slug | admitted bundles | authority reach | counter reach |
|---|---|---|---|
| business-judgment-rule | 10 | **5/5** (1.00) | **4/4** (1.00) |
| corporate-criminal-liability | 9 | **2/2** (1.00) | 5/6 (0.833) — absent `bstger_BG.2016.5` |
| petty-theft-dismissal | 9 | 1/2 (0.50) — absent `bger_4A_228_2015` | 8/9 (0.889) — absent `ch_vb_JAAC_68.7__` |
| rent-default | 20 | n/a (frozen authority set is empty) | 7/9 (0.778) — absent `gr_gerichte_PZ_2006_125`, `zh_mietgericht_MB170006-L` |
| **total** | **48** | **8/9** | **24/28** · combined **32/37** |

- **H_A1** (counter reach ≥ 1 for every slug with a non-empty counter set): **holds on all 4 slugs**, `falsified=false`.
- **H_A2** (authority reach ≥ 1 for every slug with a non-empty authority set): **holds on all 3 slugs**, `falsified=false`.

Per-bundle reach is **uniform inside every slug** (min = median = max): every
one of the 10 BJR bundles reaches 4/4 counter ids, all 9 CCL bundles reach
5/6, all 9 petty-theft bundles reach 8/9, all 20 rent-default bundles reach
7/9. No single shipped bundle is a zero-reach outlier.

**Derived disclosure (from the artifact's recorded best ranks, no re-execution).**
Restricting to the frozen `top_k.baseline = 50`, counter reach becomes
**22/28** and authority reach **8/9** (combined **30/37**). The only ids that
exist in the shipped 100-row pool but **not** in any bundle's top-50 are
`bger_4A_130_2023` (best rank 76) and `bger_4A_642_2016` (best rank 76),
both business-judgment-rule counter ids. Every other present id is reached at
rank ≤ 44; the deepest authority hit is `bger_4A_62_2024` at rank 44.

**This is the first measurement of frozen known-id reach on Product's own
shipped bytes.** It is a *positive* result: the shipped family has **not**
lost its known relevant or known contrary/limiting authority reach.

## 3. Leg B — query-language coverage (REPORTED_ONLY): `QUERY_LANGUAGE_COVERAGE_INCOMPLETE`

| frozen slug | fr | de | it |
|---|---|---|---|
| business-judgment-rule | 10 | 0 | 0 |
| corporate-criminal-liability | 9 | 0 | 0 |
| petty-theft-dismissal | 9 | 0 | 0 |
| rent-default | 20 | 0 | 0 |

Cells covered **4/12**. Each slug carries exactly **one distinct query
string**, and all four are French. This **extends** the finding of accepted-adjacent
cycle 48445475600 (15-member probe family = 2 result sets, FR+DE, no IT) to the
shipped family — where the query set is even narrower (FR only, no DE).

Reported-only: it does not affect the exit code, because its expected answer is
already documented for a different population and making it claim-bearing would
have pre-decided this cycle.

## 4. Leg C — pool composition (REPORTED_ONLY)

| frozen slug | union rows | distinct ranked sequences | decision languages in pool | source rows valid | duplicate ids |
|---|---|---|---|---|---|
| business-judgment-rule | 1000 | **3** | de 520 · fr 220 · it 80 · und 180 | **FAIL** 180/1000 offenders | **FAIL** 2 cores × 4 bundles |
| corporate-criminal-liability | 900 | 1 | de 639 · fr 117 · it 144 | pass 0/900 | pass |
| petty-theft-dismissal | 900 | 1 | de 774 · fr 126 | pass 0/900 | pass |
| rent-default | 2000 | **4** | de 1281 · fr 577 · it 142 | pass 0/2000 | pass |

Two findings worth carrying forward, both **report-only** here:

1. **Effective diversity of the shipped family is higher than the probe family
   of record.** The 48 admissible bundles collapse to **9 distinct ranked
   result sets** (BJR 3, rent-default 4, CCL 1, petty-theft 1), versus the 2
   distinct result sets found in the 15-member probe family by cycle 48445475600.
   The shipped population is therefore a *better* discrimination target than the
   one that was found invalid.
2. **Source validity and duplicate suppression fail on business-judgment-rule
   only.** 180/1000 union rows carry `language='und'` (18 per bundle, all
   offenders reported with that single reason), and two alnum-cores are
   duplicated across four bundles under two id spellings of the same decision —
   `bge_113 II 52` ↔ `bge_BGE_113_II_52` and `bge_121 II 97` ↔
   `bge_BGE_121_II_97`. The other three slugs are clean on both checks.

Note the pools are multilingual even though every shipped query is French
(de/fr/it/und rows in all four pools) — query-language coverage and
result-language composition are different things and are reported separately.

## 5. Controls

| control | result |
|---|---|
| C1_frozen_spec_pin | holds — spec re-hashed `187b0e54…` before **and** after; module constant agrees |
| C2_matcher_pin_and_nonvacuity | holds — `gates.py`/`frozen.py` unchanged across the run; documented id-match self-test matches `bge_4A 219/2015` → `4a2192015` and rejects an unrelated id |
| C3_population_integrity | holds — 51 members, `members_sha256=c680b854…`, role counts exactly as frozen, 0 unreadable members |
| C4_admissible_pairs_exist | holds — 48 admitted, 4 slugs with counter sets, 3 with authority sets |
| C5_set_relation_discipline | holds — present/absent partition every frozen id set (see repair_1) |
| C6_union_equals_concat_match | holds — per-bundle union == concat match == accepted-gate hits for all 4 slugs, both id sets |
| C7_currency_requirement4_product_pointer | holds — `CYCLE_40284658455` / `7be4480e…` / gate PASS |

## 6. Provenance of the one instrument repair (negative result preserved)

Execution **#1** returned `NOT_MEASURED_VACUOUS` (exit 2) with
`controls_failed=['C5_set_relation_discipline']`. The defect was in the C5
*implementation*, not in the frozen rule: it compared
`sorted(present) + sorted(absent)` against `sorted(frozen_ids)`, i.e. two
separately sorted lists concatenated, against one globally sorted list — so any
alphabetical interleaving of present and absent ids was reported as a false
partition failure.

- Preserved verbatim: `results/evaluation/fast_mvp_shipped_family_pool_recall/48770656142.execution1_NOT_MEASURED_VACUOUS.json`
- Repair (`repair_1`, recorded in the FREEZE record, freeze **revision 2**): sort the union, plus disjointness / union-equality / length-equality assertions; regression test `test_c5_partition_predicate_handles_interleaved_ids` added.
- **Unchanged by the repair:** hypothesis file and digest, population selection rule, admissibility rule, member inventory, frozen ground truth, leg A/B/C measurement logic, imported matcher/gates/classifier, verdict vocabulary, falsification bar, exit codes, every other control.
- **No claim-bearing outcome existed before the repair** — a vacuous run is never a claim — and the repair rewrites only a boolean over already-produced lists, so it cannot alter any measured number.

## 7. Claim ceiling and posture

**One narrowly scoped thing only:** whether the retrieved decision pool of
Product's own shipped bundle family still reaches the frozen known relevant
authority ids and the frozen known contrary/limiting authority ids for the
frozen question each bundle serves, plus the query-language coverage, source
validity, duplicate composition and decision-language composition of those
shipped pools — all read-only from frozen inputs.

It does **not**: claim usefulness to a jurist; re-classify any decision as
supporting or contrary; measure the counter channel's behaviour; measure
latency, reproducibility or clustering; make any claim about a population other
than the frozen 51 shipped bundles; re-run `run_bar_gates`, the D2 letterhead
profile, the bypass diagnosis, the standing falsification record or any
universal-174k benchmark; make any live network call; edit any frozen bar,
rubric, threshold, predicate or verdict contract.

**Posture stays fail-closed:** `packet_admitted=false`, `machine_gate_ready=false`,
`human_gate_ready=false`, `ready_for_owner_session=false`,
`owner_decision_required=false`; both DO-NOT-SERVE orders stand. A `HELD`
falsifier is evidence that the retrieval leg survived this measurement — it is
**not** an acceptance, and it lifts nothing.

## 8. What this changes for the lane

- v68 ordered item (2) remains **`NOT_YET_DISCRIMINATING`** (14/15: the frozen
  family still lacks a 4th post-repair `server/served` bundle) — unchanged by
  this cycle, and this cycle does not re-adjudicate it.
- The shipped family is now a **measured, valid, higher-diversity** target
  (9 distinct result sets vs 2) for a follow-up content/counter leg, whereas the
  15-member probe family was found invalid by 48445475600.
- The two concrete Product-side gaps this measurement surfaces, both outside
  the frozen falsification bar and therefore report-only: **business-judgment-rule
  source validity (180 `und` rows) and duplicate id spellings**, and the
  **FR-only shipped query set** (4/12 language cells).
