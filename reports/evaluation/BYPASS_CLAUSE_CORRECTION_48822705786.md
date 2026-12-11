# Bypass-clause correction of record (v68 item 1, run 48822705786)

**Scope:** report-only correction. No frozen bar/rubric/threshold/verdict edited. No re-measure of frozen falsifier. No serve verdict.

## Superseded explanation (target)
The 40105794124 FAST-MVP falsifier reading carried the explanatory clause that the product path still set `fixture_generation=True` and bypassed the landed filter (stale bypass clause). This is superseded as explanation only; the 40105794124 measurement remains unchanged.

## Accepted evidence (named)
- Accepted product head (lineage): `8b5b08dddeda482961ecfd432a5b5b40675b92ab` (accepted cycle 40100397058 / accept 8b5b08dd). Mount inspected at HEAD `b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50` (`/tmp/lex_accepted/product`).
- Product code path: `product/query/pipeline.py:1339` is `if adversarial_retrieval:`; `apply_verified_span_selection(...)` is called at `product/query/pipeline.py:1343` (no `fixture_generation` gate). The prior `not fixture_generation and adversarial_retrieval` guard is absent. (Commit 51d306c landed the routing change per accepted lineage.)
- Named bundle: `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json`
  - sha256: `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9`
  - `provenance.counter_evidence_span.applied = true`
  - `n_selected = 0`
  - `n_candidates = 1`
  - `abstained_ids = ['gr_gerichte_ERZ 2010 25']`
  - `abstention_reasons = {'pivot_absent': 1}`

## Residual (binding)
Routing leg is CLOSED (span seam runs; provenance proves it). The remaining residual is **rejection/incumbent handling**: on pivot_absent abstention the incumbent evidence is left in place. In the named bundle, `gr_gerichte_ERZ 2010 25` remains `counter_evidence_verified=true` (`candidate-limiting`) with D2 letterhead evidence head (`Kantonsgericht von Graubünden / Dretgira chantunala dal Grischun / Tribunale cantonale dei Grigioni ...`, offset-0 header). Thus the defective row remains verified because the incumbent is left in place.

## Measurement status
The 40105794124 aggregate measurement (4/5 enriched bundles defective; D2 2, D3 2, D4 1; 1 sound row bstger_SK.2023.49; falsification_proven=false; controls C1-C4 hold) is **unchanged**. This note corrects explanation only.

## Discriminating follow-up gate
Item (2) NOT_YET_DISCRIMINATING until Product lands rejection/incumbent-leg fix and regenerates full flagship offline/server slice family (15 bundles). Then rerun frozen protocol (instrument sha aac86527...) + d2_path_scope_probe on named post-repair family and packet-of-record 39319405429 bytes.
