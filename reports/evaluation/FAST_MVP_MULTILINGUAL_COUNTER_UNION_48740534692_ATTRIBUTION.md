# Attribution addendum — run 48740534692 (reported-only)

Frozen verdict retained: `PRODUCT_FALSIFIED_MULTILINGUAL_UNION_BURIES_COUNTER_AUTHORITY`.

**Mechanism:** the shipped reranker demoted **4** (arm, id) pairs that the raw union insertion order had already placed inside k=20, while recovering **17** pairs the raw order had missed. The retention gap is a mixed reranker + top-k-window effect over a large multilingual union, not a pure reranker demotion and not a pure retrieval aperture.

| question | present | union rows | input-order reached@20 | reranker demotions |
|---|---:|---:|---:|---:|
| rent-default | 2 | 87 | 1 | 1 |
| corporate-criminal-liability | 3 | 90 | 0 | 0 |
| business-judgment-rule | 1 | 89 | 0 | 0 |
| petty-theft-dismissal | 6 | 85 | 3 | 3 |

| question | arm | ranks of present ids | buried@20 |
|---|---|---|---|
| rent-default | fr | bge_BGE_117_II_415=17, zh_mietgericht_MB170006-L=33 | 1 |
| rent-default | de | bge_BGE_117_II_415=10, zh_mietgericht_MB170006-L=5 | 0 |
| rent-default | it | bge_BGE_117_II_415=28, zh_mietgericht_MB170006-L=35 | 2 |
| corporate-criminal-liability | fr | bge_BGE_146_IV_68=10, so_gerichte_BKBES.2026.74=21, so_gerichte_STBER.2011.32=11 | 1 |
| corporate-criminal-liability | de | bge_BGE_146_IV_68=3, so_gerichte_BKBES.2026.74=16, so_gerichte_STBER.2011.32=2 | 0 |
| corporate-criminal-liability | it | bge_BGE_146_IV_68=5, so_gerichte_BKBES.2026.74=20, so_gerichte_STBER.2011.32=11 | 1 |
| business-judgment-rule | fr | zh_handelsgericht_HG120149=9 | 0 |
| business-judgment-rule | de | zh_handelsgericht_HG120149=9 | 0 |
| business-judgment-rule | it | zh_handelsgericht_HG120149=9 | 0 |
| petty-theft-dismissal | fr | bge_BGE_121_III_467=8, bge_BGE_124_III_25=4, bge_BGE_130_III_28=3, bge_BGE_138_I_113=21, ge_gerichte_CAPH_107_2004=64, so_gerichte_ZZ.1990.7=17 | 2 |
| petty-theft-dismissal | de | bge_BGE_121_III_467=0, bge_BGE_124_III_25=14, bge_BGE_130_III_28=9, bge_BGE_138_I_113=20, ge_gerichte_CAPH_107_2004=74, so_gerichte_ZZ.1990.7=4 | 2 |
| petty-theft-dismissal | it | bge_BGE_121_III_467=8, bge_BGE_124_III_25=7, bge_BGE_130_III_28=3, bge_BGE_138_I_113=37, ge_gerichte_CAPH_107_2004=74, so_gerichte_ZZ.1990.7=17 | 2 |

## Reading

At the frozen FAST-MVP k=20 the shipped composition leaves present known counter authorities outside the served slice (the frozen verdict). This addendum localises the mechanism rather than overturning it: the shipped reranker demoted 4 (arm, id) pairs that the raw union insertion order had already placed inside k=20 (see demoted_pairs), while also recovering 17 (arm, id) pairs the raw order had missed. The retention gap is therefore a mixed reranker + top-k-window effect over a large multilingual union, not a pure reranker demotion and not a pure retrieval aperture. Most missed ids sit just outside k=20; the petty-theft CAPH_107_2004 miss sits far below and is the clearest reranker misrank. A serving window larger than 20 would recover the near-boundary misses; it would not recover the deep miss. No serve verdict is issued.

## Claim ceiling

Post-outcome, reported-only rank/attribution diagnostic on the frozen cached population. It does not alter the frozen verdict, does not re-run the accepted benchmarks, and makes no serve, label-soundness or live-network claim.
