# FAST-MVP multilingual merge-burial benchmark - run 48929894879

- Lane: **evaluation** | direction: **v68** | verdict: **MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY** (exit 1)
- Product mount: `/tmp/lex_accepted/product` head `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
- Frozen spec: `evaluation/retrieval_gate/frozen_retrieval_benchmark.json` (`187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`)
- Cache manifest: `8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047` (24 files)
- Argument: `python -m evaluation.fast_mvp_multilingual_merge_burial_benchmark --run-id 48929894879`

## Question

On the frozen 4-question x 2-channel x 3-language cached OpenCaseLaw population, at k=20, with the SHIPPED reranker (`product.query.relevance.rerank_product_bundle`), does merging counter-intent rows into the baseline pool and reranking with the user's natural-language question NEWLY lose, in a specific language, known counter authority that the dedicated counter pass reached in that same language?

## Per-language result

| question | lang | measurable | dedicated reach@20 | merged reach@20 | merge-buried ids | burial |
|---|---|:--:|---|---|---|---|
| rent-default | fr | True | 1 | 0 | bge_BGE_117_II_415 | **BURIED** |
| rent-default | de | True | 1 | 1 | - | - |
| rent-default | it | False | 0 | 0 | - | - |
| corporate-criminal-liability | fr | True | 0 | 1 | - | - |
| corporate-criminal-liability | de | True | 3 | 2 | so_gerichte_BKBES.2026.74 | - |
| corporate-criminal-liability | it | False | 0 | 0 | - | - |
| business-judgment-rule | fr | False | 0 | 0 | - | - |
| business-judgment-rule | de | True | 1 | 1 | - | - |
| business-judgment-rule | it | False | 0 | 0 | - | - |
| petty-theft-dismissal | fr | True | 2 | 2 | - | - |
| petty-theft-dismissal | de | True | 3 | 4 | - | - |
| petty-theft-dismissal | it | True | 1 | 2 | - | - |

Counts are set cardinalities; exact id sets, ranks and the per-arm orders are in the machine record.

## Frozen verdict

`MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY` (exit 1). Measurable pairs: 8 / 12. Merge-burial pairs: 1 ['rent-default:fr'].

## Controls

- **C1_frozen_spec_digest** - PASS: frozen.load_frozen() accepted the spec and the on-disk sha matches the pre-execution pin
- **C0_shipped_reranker_import** - PASS: product.query.relevance.rerank_product_bundle imported from the mount
- **C2_cache_integrity** - PASS: all 24 cached cells replayed offline with status 200, from_cache, aligned rows, cache body re-hash == recorded body sha, manifest sha matches the pin
- **C4_determinism** - PASS: the full per-pair measurement was executed twice and is identical
- **C5_non_vacuity** - PASS: at least one measurable pair and at least one frozen known_counter id present somewhere
- **C6_metric_liveness** - PASS: empty ordering reaches zero; an oracle ordering reaches every present frozen known_counter id
- **C7_source_validity** - PASS: accepted gates.source_rows_valid passes for every question's pooled rows
- **C8_merged_construction** - PASS: merged pool = baseline rows + counter-only rows, deduped by exact decision_id
- **C9_offline_cache_served** - PASS: every one of the 24 cells was served from the cache (network_calls=0)
- **C3_pins_before_after** - PASS: spec/hypothesis/instrument/product mount head unchanged before and after

## Reproduction

The shipped reranker imports `numpy` and `scikit-learn`, which the product
declares in `/tmp/lex_accepted/product/product/requirements-query.txt`. This
producer image had neither, so `numpy==2.5.5` and `scikit-learn==1.10.0` were
installed for the run; the versions are recorded in the freeze record and in
`state/evaluation.json`. Reproduce into scratch paths (never over the committed
claim-bearing record):

```
pip install -r /tmp/lex_accepted/product/product/requirements-query.txt
python -m evaluation.fast_mvp_multilingual_merge_burial_benchmark \
  --run-id 48929894879 \
  --out /tmp/merge_burial_repro.json \
  --report /tmp/merge_burial_repro.md
```

If the reranker cannot be imported the instrument returns
`NOT_MEASURED_VACUOUS` (exit 2); it never turns a missing dependency into a
pass.

## Relationship to prior cycles (no re-derivation)

- `39587184968` measured the counter channel per language in INPUT order without the shipped reranker or a merged pool; not re-run.
- `47238138383` measured counter-plan reach as a UNION over fr/de/it; not re-run.
- `47292473016` measured merged-pool burial as a UNION over fr/de/it and published per-language cells; its union verdict is cited, not re-derived. This instrument's frozen verdict is the per-language COMPOSITION-REGRESSION cut that record did not decide.

## Claim ceiling

One narrow, relative, per-language composition claim on a frozen 24-cell offline cache: whether the shipped merged+user-query composition drops counter authority that the dedicated counter pass reached in the same language. It does NOT measure absolute retrieval quality, the live product pipeline, the product's counter-cell reranking, label soundness, the absolute LABEL_SOUND/GEOMETRY_SOUND bars, jurist utility, serving readiness, packet admission or any live network property (network_calls=0). It edits no frozen bar/rubric/threshold/predicate/verdict contract, issues no serve verdict and runs no universal-174k benchmark.

Posture stays fail-closed: `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`. Both DO-NOT-SERVE orders stand. No frozen bar moved.

