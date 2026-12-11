# FAST-MVP multilingual counter-authority union benchmark — run 48740534692

**Verdict:** `PRODUCT_FALSIFIED_MULTILINGUAL_UNION_BURIES_COUNTER_AUTHORITY` (exit 1)

the shipped reranker leaves a present known counter authority out of the top-k under at least one user language.

## What was measured

Per question: dedupe the FR + DE + IT counter cells into one union pool, then run
the SHIPPED `product.query.relevance.rerank_product_bundle` over that union
against each of the three user-language baseline questions and score the top-20.

Product mount `de704d48d7235736b17e4d50f6e6617c3c0459c8`; k=20; network_calls=0; cache manifest `8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047`.

## Results

| question | known | present | aperture-absent | buried (any arm) | fragile |
|---|---:|---:|---:|---:|---|
| rent-default | 9 | 2 | 7 | 2 | yes |
| corporate-criminal-liability | 6 | 3 | 3 | 1 | yes |
| business-judgment-rule | 4 | 1 | 3 | 0 | no |
| petty-theft-dismissal | 9 | 6 | 3 | 2 | no |

### Per-arm product retention

| question | arm | reached | buried |
|---|---|---:|---|
| rent-default | fr | 1/2 | 1 |
| rent-default | de | 2/2 | 0 |
| rent-default | it | 0/2 | 2 |
| corporate-criminal-liability | fr | 2/3 | 1 |
| corporate-criminal-liability | de | 3/3 | 0 |
| corporate-criminal-liability | it | 2/3 | 1 |
| business-judgment-rule | fr | 1/1 | 0 |
| business-judgment-rule | de | 1/1 | 0 |
| business-judgment-rule | it | 1/1 | 0 |
| petty-theft-dismissal | fr | 4/6 | 2 |
| petty-theft-dismissal | de | 4/6 | 2 |
| petty-theft-dismissal | it | 4/6 | 2 |

### Aperture decomposition (reported, cited to 39587184968)

- **rent-default**: bger_4A_332_2025, bs_appellationsgericht_AG.2014.783, gr_gerichte_PKG_2010_20, gr_gerichte_PZ_2006_125, lu_gerichte_11_05_126, so_gerichte_ZKREK.2004.338, zh_obergericht_NL100149
- **corporate-criminal-liability**: bger_6B_7_2014, bstger_BG.2016.5, zh_obergericht_UE220221
- **business-judgment-rule**: bge_BGE_139_III_24, bger_4A_130_2023, bger_4A_642_2016
- **petty-theft-dismissal**: ar_gerichte_KG_ARGVP_2005_3462, ch_vb_JAAC_68.7__, ge_gerichte_ATAS_1103_2006

### Leave-one-language-out marginal contribution

- rent-default: fr:1, de:1, it:0
- corporate-criminal-liability: fr:0, de:3, it:0
- business-judgment-rule: fr:0, de:1, it:0
- petty-theft-dismissal: fr:2, de:3, it:0

## Controls

| control | holds | detail |
|---|---|---|
| C1_frozen_spec_digest | True | frozen spec sha equals the pre-execution pin |
| C2_cache_replay_integrity | True | 24 cells cache-served, status 200, rows aligned, manifest matches pins |
| C3_non_vacuity | True | at least one known counter id is present across the union pools |
| C4_determinism | True | two reranker runs and two cache replays are identical |
| C5_metric_liveness | True | oracle reaches every present id and empty order reaches none |
| C6_offline_no_network | True | every cell is served from the offline cache |
| C7_prior_reach_reproduction | True | recomputed per-language counter presence sets equal the accepted record |
| C8_source_validity_reported | True | accepted source-row validity gate (reported; duplicates below are reported-only) |
| C9_shipped_hot_path | True | the product arm is the shipped hot-path callable |
| C10_product_mount_currency | True | mount head recorded; validity does not depend on the head because the shipped function is used |

## Claim ceiling

Read-only measurement on the frozen 4-question/24-cell cached OpenCaseLaw population at k=20. It measures whether the SHIPPED product reranker, applied to the deduped FR/DE/IT counter-union pool and one user-language natural-language question, retains the known contrary/limiting authorities present in that pool. The union pool is an offline proxy for the product's three counter-intent texts. It does not measure baseline recall, the accepted per-language retrieval aperture, absolute retrieval quality, label soundness, jurist utility, serving readiness or any live network property (network_calls=0). It edits no frozen bar.
