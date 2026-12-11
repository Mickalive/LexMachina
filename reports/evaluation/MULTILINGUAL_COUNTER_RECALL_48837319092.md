# Multilingual (FR/DE/IT) counter-authority recall benchmark — run 48837319092

- Schema: `lex-evaluation-multilingual-counter-recall/1`
- Verdict: **NOT_MEASURED_CONTROL_FAILURE** (exit 2)
- Falsification proven: **False**
- Controls all hold: **False**
- Population: 4 frozen questions × fr/de/it × baseline/counter = 24 cached OpenCaseLaw queries
- Frozen spec sha256 `187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`
- Cache manifest sha256 `cd33aa15592691254bb85de57151d871e28eff75329879c03c9d4368e12aad4c` (24 envelopes)
- Network calls: 0 (strict offline replay)

## Core finding

The population is vacant (no language reaches any known counter in the counter channel) or a control failed; this must NOT be quoted as a robustness pass.

## Per-question, per-language counter reach (measured, not thresholded)

| question | lang | counter reach | baseline reach | counter marker | counter language coverage |
|---|---|---|---|---|---|
| rent-default | fr | 1/9 | 0/9 | yes | de,fr |
| rent-default | de | 1/9 | 1/9 | yes | de,fr |
| rent-default | it | 0/9 | 0/9 | yes | de,fr |
| corporate-criminal-liability | fr | 0/6 | 1/6 | no | de |
| corporate-criminal-liability | de | 3/6 | 2/6 | no | de |
| corporate-criminal-liability | it | 0/6 | 0/6 | no | de |
| business-judgment-rule | fr | 0/4 | 0/4 | no | de |
| business-judgment-rule | de | 1/4 | 1/4 | yes | de |
| business-judgment-rule | it | 0/4 | 0/4 | no | de |
| petty-theft-dismissal | fr | 3/9 | 0/9 | yes | de,fr,it |
| petty-theft-dismissal | de | 3/9 | 3/9 | no | de,fr,it |
| petty-theft-dismissal | it | 1/9 | 3/9 | no | de,fr,it |

## Question coverage sets

- `rent-default`: counter reach languages `['de', 'fr']`; marker-fire languages `['de', 'fr', 'it']`; partial=**True**; raw union 3/9 vs accepted 40111496300 3 — raw per-language union equals the accepted 40111496300 aggregate
- `corporate-criminal-liability`: counter reach languages `['de']`; marker-fire languages `none`; partial=**True**; raw union 4/6 vs accepted 40111496300 4 — raw per-language union equals the accepted 40111496300 aggregate
- `business-judgment-rule`: counter reach languages `['de']`; marker-fire languages `['de']`; partial=**True**; raw union 1/4 vs accepted 40111496300 1 — raw per-language union equals the accepted 40111496300 aggregate
- `petty-theft-dismissal`: counter reach languages `['de', 'fr', 'it']`; marker-fire languages `['fr']`; partial=**False**; raw union 7/9 vs accepted 40111496300 6 — raw per-language union vs accepted 40111496300 merged-bundle aggregate; the accepted figure is computed on the producer's deduplicated/merged decision set, so a difference is a population-construction effect and is disclosed, not contested

## Controls

- `C1_frozen_spec_sha_unchanged`: **PASS** (expected 187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72)
- `C2_cache_manifest_unchanged`: **PASS** (expected cd33aa15592691254bb85de57151d871e28eff75329879c03c9d4368e12aad4c)
- `C3_offline_cache_pins_match`: **PASS** (expected 24/24 offline cached HTTP-200 replays with matching body sha)
- `C4_query_language_classifier_agrees`: **FAIL** (expected accepted classifier == declared language for all 24)
- `C5_non_vacuity`: **PASS** (expected > 0)
- `hypothesis_pin_matches_freeze`: **PASS** (expected 04b83e32417aa0e797ae39d8e88e0146a1ea07767ab7bdf29f1f053e231973da)
- `pins_before_and_after_match`: **PASS** (expected identical before and after)

## Claim ceiling

Measures the plain OpenCaseLaw result set (the frozen spec's own baseline_definition) plus the explicit counter query per language, matched against the frozen known_counter_ids by the accepted match_authorities helper. It does NOT claim Product's own reranker behaviour, label soundness / absolute recall bars, serve readiness, packet admission, jurist utility, legal relevance of a missed authority, a calibrated counter classifier, or anything about the universal 174k geometry. The counter marker rule is lexical. No frozen bar, rubric, threshold, verdict contract or input is edited.

Machine record: `results/evaluation/multilingual_counter_recall/48837319092.json`

