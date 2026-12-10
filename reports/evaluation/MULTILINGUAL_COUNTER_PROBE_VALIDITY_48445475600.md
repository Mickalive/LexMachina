# Multilingual counter-authority probe validity — run 48445475600

- Direction: v68 · verdict: **MEASURED** · result: **MULTILINGUAL_COUNTER_PROBE_INVALID**
- falsification_proven: **True** · exit code 0
- Product mount head: `de704d48d7235736b17e4d50f6e6617c3c0459c8`
- Requirement-4 both halves met: **True** (gate=PASS, accept_half=True, resolved_in=product_mount)

## 1. The question

Do the two evaluation populations v68 item (2) names jointly test the lane directive's FR/DE/IT query robustness for COUNTER-AUTHORITY discovery? Measured on read-only bundle bytes; no content bench, D2 profile, bypass diagnosis, standing falsification or 174k benchmark is re-run.

## 2. Frozen family effective diversity

- members: **15** · distinct query strings: **2** · distinct ranked result sets: **2** · distinct decision-id sets: **2**
- query languages present: **['de', 'fr']** · required: ['de', 'fr', 'it'] · missing: **['it']**

| role | members | distinct result sets | query language | decision languages |
|---|---|---|---|---|
| offline/rent-default | 11 | 1 | fr | {'de': 704, 'fr': 308, 'it': 88} |
| server/served | 4 | 1 | de | {'de': 220, 'fr': 80, 'it': 80, 'und': 20} |

**Reading.** The 15 file members are repeated regenerations of 2 result sets. The family carries 2 distinct queries and no Italian query, so a 'full-family defect histogram' is a measurement over two queries, not a FR/DE/IT robustness test.

## 3. Packet-of-record 39319405429 (multilingual)

- bundles: **3** · query languages: **['de', 'fr', 'it']**
- scored counter-authority candidates: **0** · verified scored rows: **0** · verdict: `VACUOUS_NO_COUNTER_CANDIDATES`

| bundle | query language | n_decisions | counter_status counts |
|---|---|---|---|
| de-kapitalverletzung.bundle.json | de | 182 | {'cited': 5, 'none': 177} |
| fr-bail-entretien.bundle.json | fr | 185 | {'cited': 3, 'none': 182} |
| it-responsabilita-medica.bundle.json | it | 179 | {'cited': 2, 'none': 177} |

**Reading.** This is the only population spanning DE/FR/IT queries, and it carries zero counter-authority candidates and zero verified rows, so the multilingual counter-authority leg is VACUOUS here.

## 4. Combined finding

H1 family collapses to 2 result sets: **True**  
H2 family lacks Italian query: **True**  
H3 packet multilingual but counter-vacuous: **True**  
H4 combined invalid: **True**

**Interpretation.** No current evaluation population jointly (a) spans the three required query languages and (b) carries counter-authority candidates. The content family is 2 queries (FR+DE, no IT); the 3-language packet is counter-vacuous. This is a benchmark-validity NEGATIVE — not a product verdict, not a serve verdict, and it moves no frozen bar.

## 5. Controls

- C1_family_member_sha_pins: holds=**True**
- C2_query_language_classifier_agrees_with_declared_map: holds=**True**
- C3_roles_are_distinguishable: holds=**True**
- C4_collapse_counter_sanity: holds=**True**
- pins_before_and_after_match: holds=**True**

## 6. Claim ceiling and posture

ONE narrowly scoped thing only: a benchmark-validity measurement of the effective DISTINCT query and language coverage of the two evaluation populations named by v68 item (2), plus a requirement-4 currency disclosure of the accepted product pointer. It (a) does NOT re-run the frozen 51-bundle content bench, the D2 profile, the bypass diagnosis, the standing falsification or any 174k benchmark; (b) does NOT edit or move any frozen bar/rubric/threshold/predicate/verdict contract; (c) issues NO serve verdict, lifts NO DO-NOT-SERVE order, admits NO packet and makes NO product-quality claim; (d) makes NO claim that the map helps a jurist; (e) makes NO live network call. Posture stays fail-closed: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, ready_for_owner_session=false, owner_decision_required=false.

Posture stays fail-closed: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, ready_for_owner_session=false, owner_decision_required=false; both DO-NOT-SERVE orders stand.
