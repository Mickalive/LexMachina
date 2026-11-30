# Frozen-anchor profile coverage benchmark — run 46351043072

- Verdict: **PROFILE_COVERAGE_GAP_CONFIRMED** (exit 1)
- Direction: v68 (evaluation), FAST MVP MODE
- Product mount head: `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (accepted cycle 40284658455)
- results/audit/product/CYCLE_40284658455_GATE.json gate=PASS safe_to_integrate=true required_fixes=[] (in the mount tree) AND mount head commit subject 'accept product cycle 40284658455'
- Ordered item (2) precondition: **NOT_YET_DISCRIMINATING (ordered item (2) protocol not executed: member-for-member regeneration of the named frozen family is 14/15; no synthetic stand-in is substituted, d2_path_scope_probe is not re-run as the ordered re-measure, packet-of-record 39319405429 is not scored and the standing falsification is not re-run)**
- Ordered item (2) leg half: **LANDED**

## 1. Profile coverage over the shipped query set

Claim under test (verbatim, Core Product's own disclosure):

> Disclosures published per leg (never hidden): frozen-profile resolution - rent-default -> fr-bail-entretien (correct), corporate-criminal-liability -> responsabilite-penale-entreprise-102cp (correct), business-judgment-rule -> fr-bail-entretien (domain mismatch - frozen-rules profile coverage gap), petty-theft-dismissal -> None.

Source: reports/product/CYCLE_40005362253.md (Disclosures published per leg paragraph), read at freeze time on the accepted product mount

Transfer: "the frozen-rules profile coverage gap (BJR -> fr-bail-entretien, petty-theft -> None) is evaluation-lane freeze scope, never product-side re-derivation"

| slug | n bundles | recomputed profile | recorded profile | reproduces | coverage class | legal_area overlap | domain overlap |
|---|---|---|---|---|---|---|---|
| business-judgment-rule | 10 | `fr-bail-entretien` | `['fr-bail-entretien']` | True | **ZERO_LEGAL_AREA_OVERLAP** | 0 | 1 |
| corporate-criminal-liability | 9 | `responsabilite-penale-entreprise-102cp` | `['responsabilite-penale-entreprise-102cp']` | True | **INDETERMINATE_NO_LEGAL_AREA** | 0 | 5 |
| petty-theft-dismissal | 9 | `None` | `['None']` | True | **UNRESOLVED** | 0 | 0 |
| rent-default | 18 | `fr-bail-entretien` | `['fr-bail-entretien']` | True | **COVERED** | 2 | 2 |
| served | 3 | `kuendigung-mietrecht` | `['kuendigung-mietrecht']` | True | **INDETERMINATE_NO_LEGAL_AREA** | 0 | 3 |

- Observed hole set (this run): `['business-judgment-rule', 'petty-theft-dismissal']`
- Disclosed hole set (Product): `['business-judgment-rule', 'petty-theft-dismissal']`
- hole minus disclosed: `[]`; disclosed minus hole: `[]`
- Coverage classes: `{"COVERED": ["rent-default"], "INDETERMINATE_NO_LEGAL_AREA": ["corporate-criminal-liability", "served"], "UNRESOLVED": ["petty-theft-dismissal"], "ZERO_LEGAL_AREA_OVERLAP": ["business-judgment-rule"]}`
- Shipped slug set `['business-judgment-rule', 'corporate-criminal-liability', 'petty-theft-dismissal', 'rent-default', 'served']` vs frozen anchor keys `['de-kapitalverletzung', 'fr-bail-entretien', 'it-responsabilita-medica', 'kuendigung-mietrecht', 'responsabilite-penale-entreprise-102cp']`; intersection by key: `[]` (the shipped set and the anchor keys are different namespaces, so resolution runs through the query fallback path)

## 2. Downstream counter-authority cost (read from committed provenance)

| slug | reason(s) | content_filter leg | n_candidates | n_selected | n_downgraded | n_abstained | span selection never ran |
|---|---|---|---|---|---|---|---|
| business-judgment-rule | `[]` | `[]` | 10 | 0 | 10 | 10 | False |
| corporate-criminal-liability | `[]` | `[]` | 9 | 0 | 0 | 9 | False |
| petty-theft-dismissal | `['no_frozen_anchor_profile_for_query']` | `['content_only_no_anchor_profile']` | 0 | 0 | 9 | 0 | True |
| rent-default | `[]` | `[]` | 18 | 0 | 18 | 18 | False |
| served | `[]` | `[]` | 3 | 0 | 3 | 3 | False |

Legal correctness of a profile assignment is NOT measured here; no such claim is made.

## 3. Ordered item (2) precondition (SET RELATION, requirement 16)

- Frozen probe family members: 15
- Post-repair bundles found: 49
- Member-for-member regeneration: 14/15 (`{"offline/business-judgment-rule": 0, "offline/corporate-criminal-liability": 0, "offline/petty-theft-dismissal": 0, "offline/rent-default": 11, "server/served": 3}`)
- Every frozen role has a post-repair bundle: True; per-role multiplicity parity: False
- Roles frozen family: `{"offline/rent-default": 11, "server/served": 4}`
- Roles post-repair: `{"offline/business-judgment-rule": 10, "offline/corporate-criminal-liability": 9, "offline/petty-theft-dismissal": 9, "offline/rent-default": 18, "server/served": 3}`
- Item (2) full protocol: **NOT_YET_DISCRIMINATING (ordered item (2) protocol not executed: member-for-member regeneration of the named frozen family is 14/15; no synthetic stand-in is substituted, d2_path_scope_probe is not re-run as the ordered re-measure, packet-of-record 39319405429 is not scored and the standing falsification is not re-run)**

The scoring/falsification half of the accepted post-repair instrument was NOT executed; the standing falsification was NOT re-run (ordered item (5)).

## 4. Hypothesis checks, controls and pins

- H1_recomputed_resolution_reproduces_recorded_provenance: **True**
- H2_every_shipped_query_resolves_to_a_frozen_profile: **False**
- H3_the_coverage_hole_is_exactly_the_disclosed_two: **True**
- H4_coverage_hole_has_a_measured_counter_authority_cost: **True**
- H5_controls_all_hold: **True**
- H6_pins_identical_before_after: **True**

- C1_frozen_rubric_sha: holds=True observed=`{"expected": "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608", "mount": "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608", "repo": "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"}`
- C2_resolver_is_non_vacuous_on_a_frozen_key: holds=True observed=`{"resolved": true}`
- C3_resolver_never_invents_a_profile: holds=True observed=`{"resolved": false}`
- C4_resolution_is_deterministic: holds=True observed=`{"identical": true, "run1": true, "run2": true}`
- C5_shipped_queries_are_read_from_bytes_not_typed: holds=True observed=`{"n_bundles": 49, "unreadable": []}`
- pins before: True (77 checks); pins after: True (77 checks)
- resolver loaded from `/tmp/lex_accepted/product/product/query/counter_anchor.py` sha256 `11c7feaf2c6632878dbdc3dfa8cb6aef5874c72676497e90230ada9fe237bd92`; frozen rules sha256 `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608`
- numeric environment: `{"numpy": "2.5.5", "platform": "Linux-7.0.0-1020-azure-x86_64-with-glibc2.43", "pytest": "ABSENT", "python": "3.14.4", "scipy": "1.18.1", "sklearn": "1.9.1", "thread_env": {"MKL_NUM_THREADS": null, "OMP_NUM_THREADS": null, "OPENBLAS_NUM_THREADS": null}}`

## 5. Product-facing success criteria (REPORT-ONLY, never a frozen bar)

- coverage_complete: **False**
- no_zero_yield_from_missing_profile: **False**
- per_slug_coverage_class: **{'business-judgment-rule': 'ZERO_LEGAL_AREA_OVERLAP', 'corporate-criminal-liability': 'INDETERMINATE_NO_LEGAL_AREA', 'petty-theft-dismissal': 'UNRESOLVED', 'rent-default': 'COVERED', 'served': 'INDETERMINATE_NO_LEGAL_AREA'}**
- note: **REPORT-ONLY product-facing success criteria. Computed and published; NEVER scored as a frozen bar and NEVER able to move one.**

## 6. Ordered-work status and claim ceiling

- item_1_correction_of_record: DISCHARGED (accepted cycle 40133253347); not re-run, not touched
- item_2_conditional_remeasure: NOT_YET_DISCRIMINATING (ordered item (2) protocol not executed: member-for-member regeneration of the named frozen family is 14/15; no synthetic stand-in is substituted, d2_path_scope_probe is not re-run as the ordered re-measure, packet-of-record 39319405429 is not scored and the standing falsification is not re-run)
- item_2_leg_half: LANDED
- item_3_standing_falsification_record: UNCHANGED; benchmark of record PRODUCT_FALSIFIED on packet-of-record 39319405429 still stands; NOT re-run by this instrument
- item_4_non_blocking_required_fixes_of_CYCLE_39965089504: reported wherever this lane quotes those counts, never silently
- item_5_no_zero_delta_rederivation: this cycle is NOT a re-derivation: the population, head and claim sources are NEW (mount head 7be4480ed / accepted cycle 40284658455) and the profile-coverage measurement has never been executed in this lane before
- item_6_product_transferred_profile_gap: MEASURED HERE - the frozen-rules profile coverage gap Core Product marked 'evaluation-lane freeze scope' is now an executable frozen measurement with controls, a verdict vocabulary and a committed result

Two narrowly scoped things only: (1) a SET-RELATION re-adjudication of v68 ordered item (2)'s precondition against the CURRENT accepted product bytes; (2) an executable, reproducible measurement of how the shipped query set is covered by the FROZEN anchor-profile set RULES_LABEL.json question_anchors, together with the counter-authority span-selection cost of any coverage hole as read from the bundles' OWN committed provenance. It (a) never re-derives, edits, re-tunes or 'clarifies' the frozen rubric, any bar, threshold, predicate or verdict contract; (b) never asserts that any decision IS supporting, contrary or limiting; (c) never re-runs the standing falsification, scores packet-of-record 39319405429 or issues a serve verdict; (d) never decides WHICH anchor profile a query should have - it reports what the committed resolver returns on the committed inputs and what the shipped provenance already records; (e) runs no universal-174k benchmark. Posture stays fail-closed: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, ready_for_owner_session=false, owner_decision_required=false.

- Posture: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, ready_for_owner_session=false, owner_decision_required=false.

