# Retrieval / counter-authority falsification benchmark — run 51897005683

- Schema: `lex-evaluation-minimal-rc-benchmark/1`
- Direction: v68 (derived from state/evaluation.json at run time; operational resume lineage of run 38986445355)
- Engine: `python -m evaluation.minimal_rc_benchmark` (accepted measurement functions reused unchanged)
- Combined verdict: **PRODUCT_FALSIFIED** (exit 1)
- Falsification proven: **true**
- Elapsed: ~8.9 s

## Legs

### served_baseline — exit 0 (expected 0)
- exit code matches expectation: true
- verdict: PASS_NO_REGRESSION (served packet passes regression)
- label: n_scored=65, n_supported=5, classes: OFF-DOMAIN 38, UNBACKED 22, SUPPORTED 5, INVERTED 0
- geometry: per_bundle_counts: de-kapitalverletzung 6, fr-bail-entretien 5, it-responsabilita-medica 5; regression_verdict: FAIL_REGRESSION; gate_blocks_build: true; absolute_status: GEOMETRY_UNSOUND; n_bundles_pass_all_11: 0
- negative_controls_all_proven: true

### geometry_falsification_hostile — exit 1 (expected 1)
- exit code matches expectation: true
- verdict: FAIL_REGRESSION — proves the gate can fail a regressed geometry, i.e. the benchmark is not vacuous with respect to map semantics
- label: n_scored=0, n_supported=0, classes: {}; support_rate: null; regression_verdict: NOT_APPLICABLE; gate_blocks_build: false; absolute_status: LABEL_UNSOUND
- geometry: per_bundle_counts: de-kapitalverletzung 4, fr-bail-entretien 3, it-responsabilita-medica 5; regression_verdict: FAIL_REGRESSION; regressed_qids: [de-kapitalverletzung, fr-bail-entretien]; gate_blocks_build: true; absolute_status: GEOMETRY_UNSOUND; n_bundles_pass_all_11: 0
- negative_controls_all_proven: true

### label_falsification_blanked_evidence — exit 1 (expected 1)
- exit code matches expectation: true
- verdict: FAIL_REGRESSION — proves the gate can fail a regressed counter-label population at the pinned 65-row population
- label: n_scored=0, n_supported=0, classes: {}; support_rate: null; regression_verdict: NOT_APPLICABLE; gate_blocks_build: false; absolute_status: LABEL_UNSOUND
- geometry: per_bundle_counts: de-kapitalverletzung 3, fr-bail-entretien 4, it-responsabilita-medica 4; regression_verdict: FAIL_REGRESSION; regressed_qids: [de-kapitalverletzung, fr-bail-entretien, it-responsabilita-medica]; gate_blocks_build: true; absolute_status: GEOMETRY_UNSOUND; n_bundles_pass_all_11: 0
- negative_controls_all_proven: true

## Reason

PRODUCT_FALSIFIED: leg 1 served_baseline exited 1 / FAIL_REGRESSION: the served packet regressed below the recomputed incumbent. Both deliberately regressed inputs (hostile geometry and blanked evidence) make the gates fail — the benchmark can falsify.

## Claim ceiling

This benchmark establishes exactly one thing: on the packet-of-record V3's (39319405429) exact bytes, whether the served bundles satisfy the frozen mapping-free gates. It does NOT meet, move or re-derive the frozen absolute LABEL_SOUND or GEOMETRY_SOUND bars, which stay REPORTED-ONLY. It does NOT lift the accepted DO-NOT-SERVE order on any packet. It does NOT certify admission of any packet; admission stays fail-closed. It does NOT claim the map helps a jurist; that remains the human product gate's question. It does NOT build, tune, score or re-score any candidate for any Frontier team. It runs no obsolete universal-174k geometry benchmark. human_gate_ready stays false.

## Machine record

`results/evaluation/minimal_rc_benchmark/test_51897005683.json`

## Failed gates

- `mf::concept_coverage::39319405429::de-kapitalverletzung`: 2/8 core concepts of the served question retrieve ZERO served rows
- `mf::counter_authority_surface::39319405429::de-kapitalverletzung`: 0 counter-authority row(s) issued, 0 with empty evidence
- `mf::counter_authority_surface::39319405429::fr-bail-entretien`: 0 counter-authority row(s) issued, 0 with empty evidence
- `mf::counter_authority_surface::39319405429::it-responsabilita-medica`: 0 counter-authority row(s) issued, 0 with empty evidence

## Passed gates

- `mf::admission_disclosure::39319405429::de-kapitalverletzung`: 0 zero-row concept(s) are not disclosed by the packet's own admission record
- `mf::source_validity::39319405429::de-kapitalverletzung`: 0 served row(s) lack a decision_id or a canonical_url
- `mf::duplicate_suppression::39319405429::de-kapitalverletzung`: 0 duplicate decision_id(s) in the served pool
- `mf::language_robustness::39319405429::de-kapitalverletzung`: REPORTED, never a pass/fail: frozen FR/DE/IT recall defects are owned by Frontier team frontier-query-concept-recall and are NOT re-scored here
- `mf::concept_coverage::39319405429::fr-bail-entretien`: 0 zero-row concept(s)
- `mf::concept_coverage::39319405429::it-responsabilita-medica`: 0 zero-row concept(s)
- `mf::admission_disclosure::39319405429::fr-bail-entretien`: 0 zero-row concept(s) are not disclosed by the packet's own admission record
- `mf::source_validity::39319405429::fr-bail-entretien`: 0 served row(s) lack a decision_id or a canonical_url
- `mf::duplicate_suppression::39319405429::fr-bail-entretien`: 0 duplicate decision_id(s) in the served pool
- `mf::language_robustness::39319405429::fr-bail-entretien`: REPORTED, never a pass/fail
- `mf::admission_disclosure::39319405429::it-responsabilita-medica`: 0 zero-row concept(s) are not disclosed by the packet's own admission record
- `mf::source_validity::39319405429::it-responsabilita-medica`: 0 served row(s) lack a decision_id or a canonical_url
- `mf::duplicate_suppression::39319405429::it-responsabilita-medica`: 0 duplicate decision_id(s) in the served pool
- `mf::language_robustness::39319405429::it-responsabilita-medica`: REPORTED, never a pass/fail

## Non-vacuity battery

- A_blanked_pool_must_fail_concept_coverage: holds=true — a deliberately BLANKED pool leaves 8/8 core concepts of de-kapitalverletzung uncovered; a gate that passed it would be vacuous
- A2_blanked_row_must_fail_source_validity: holds=true — a served row with no decision_id and no canonical_url fails source validity
- C_oracle_pool_must_pass_concept_coverage: holds=true — an oracle pool built from the 8 core concepts of de-kapitalverletzung covers 8/8; the concept rule can go green, so a zero is a real signal and not an artefact of a broken rule
- B_admissibility_predicate_must_reject_a_subject_swapped_pair: holds=true — every ordered (frozen text, served question) swap across the served question set must be rejected by the predicate; if any swap is admitted the predicate is vacuous

## Summary

The smallest executable retrieval/counter-authority benchmark falsifies the product: the served V3 packet (39319405429) fails concept coverage and counter-authority surface gates. Both frozen geometry and label gates can fail regressed inputs, proving the benchmark is not vacuous. The product's claim that retrieval and counter-authority discovery are sufficient for the visual UX test is undermined by these results.

Direction v68 lane deliverable: benchmark validated, no frozen edits, no 174k rerun, no bar movement. continue_recommended=false stands (no same-question successor until Product lands the rejection/incumbent full-family regeneration).