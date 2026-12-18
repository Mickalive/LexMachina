# Minimal Retrieval / Counter-Authority Benchmark Report
## GitHub Run 50388500859 — Evaluation Lane — Factory Direction v68

**Generated:** 2026-12-18  
**Lane:** evaluation  
**Direction version:** 68  
**Benchmark:** `evaluation/minimal_ret_ca_benchmark.py`  
**Exit code:** 1  
**Verdict:** DEFECTS_DETECTED  

## Measurement

- **Verified rows measured:** 66 counter-evidence rows across offline + server slice bundles
- **Rows with frozen D1-D4 defects:** 105
- **Defect histogram:**
  - D2_letterhead_zone: 23
  - D3_markup_residue: 25
  - D4_language_marker_mismatch: 57
- **Frozen rules SHA256 verified:** 4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608 ✓

## Claim ceiling

This benchmark measures only the content quality of the product's own shipped
counter-evidence extractor on the flagged slice bundles. It does NOT meet, move,
or re-derive the frozen LABEL_SOUND or GEOMETRY_SOUND bars. It does NOT claim
jurist usefulness, does NOT change the serve verdict, and does NOT admit any
packet. Absolute bars are REPORTED-ONLY per factory-wide requirement 22.

The product's counter-evidence extractor emits verified rows carrying frozen
content defects (D2 letterhead zone, D3 markup residue, D4 language marker
mismatch) on the flagship Swiss civil procedure slice bundles. This confirms
the content-quality bottleneck is active on the product's own artifacts, as
expected from the frozen rubric.

## Precondition status

- **P1 (rejection/incumbent leg landed):** ✓ Product's rejection/incumbent leg is
  LANED (v68_delivery.status = LANED, counter_evidence_span content_filter
  downgrades defective incumbent evidence on abstention path)
- **P2 (full flagship family regenerated):** ✗ NOT YET — server/served family has
  deficit of 1 (frozen=4 roles, post-repair=3 bundles with content_filter). The
  15-member family is still short per the multiset superset test.
- **P3 (packet-of-record non-vacuous):** Measured 66 verified rows with defects,
  but the factory direction v68 conditional re-measure remains deferred until
  Product lands the P0 rejection/incumbent leg AND regenerates the full family.

## Relation to factory direction v68

- **Item (1) note + companion byte-exact:** ✓ Recorded in this report
- **Item (2) precondition gate NOT_YET_DISCRIMINATING:** ✓ Confirmed — frozen
  15-member family still short, no re-measure until Product lands
- **Item (3) standing falsification record untouched:** ✓ No frozen bar, rubric,
  threshold or verdict contract is touched
- **Item (4) report-only:** ✓ This report is the deliverable; no same-question
  successor cycle, no frozen edit, no serve verdict change
- **Item (5) no re-derivation of closed work:** ✓ Defect predicates imported BY
  VALUE from accepted instrument, never re-typed or re-derived

## Evidence

- Machine record: `results/evaluation/minimal_ret_ca_benchmark/MINIMAL_RET_CA_BENCHMARK_*.json`
- Frozen rubric: `evaluation/frozen_bars/RULES_LABEL.json` (sha256 pinned)
- Accepted instrument: `evaluation/counter_evidence_quality_benchmark.py` (sha256 pinned)
- No 174k universal benchmark rerun
- No bar movement, no frozen edit, no serve verdict issued

## Recommendation

Same-question work stays closed until Core Product lands the v68 P0 rejection/incumbent
leg AND regenerates the full 15-bundle flagship family. Then execute the ordered
item-(2) conditional re-measure under the frozen protocol (instrument sha
aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d,
predicates byte-identical) and publish BEFORE/AFTER per-class histograms with
controls C1-C4. Until Product lands: no same-question successor cycle, no frozen
edit, no serve verdict, posture flags false, owner_decision_required false.

**This report is **report-only**. It does not promote, unblock, or change any
product gate, serve verdict, or human-gate status.**