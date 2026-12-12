# Cross-lingual counter-authority branch benchmark — run 48938731826

- Lane: **evaluation** · direction: **v68** · verdict: **CROSSLINGUAL_COUNTER_BRANCH_PRESENT** (exit 1)
- Product mount head: `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
- Freeze record: `evaluation/CROSSLINGUAL_COUNTER_BRANCH_48938731826_FREEZE_V1.json` (sha256 `81b234c4459d…`)
- Result: `results/evaluation/crosslingual_counter_branch_benchmark/48938731826.json`

## 1. Frozen question and rule

On the frozen 24-cell multilingual OpenCaseLaw cache, does a counter-intent pass
issued in the question's record language reach every known contrary/limiting
authority that the trilingual (FR/DE/IT) counter union reaches? If not, a
single-language adversarial pass silently hides known counter authority in another
official language.

Frozen decision rule: `CROSSLINGUAL_COUNTER_BRANCH_PRESENT` iff for at least one
measurable question `union_hits ⊋ record_language_hits`; otherwise
`NO_CROSSLINGUAL_COUNTER_BRANCH`. No threshold is invented: the branch is strict
set difference on frozen ids.

## 2. Per-question result

| question | record lang | known | fr | de | it | union | record-lang | cross-lingual-only | branch |
|---|---|---|---|---|---|---|---|---|---|
| rent-default | fr | 9 | 1 | 1 | 0 | 2 | 1 | 1 | True |
| corporate-criminal-liability | fr | 6 | 0 | 3 | 0 | 3 | 0 | 3 | True |
| business-judgment-rule | fr | 4 | 0 | 1 | 0 | 1 | 0 | 1 | True |
| petty-theft-dismissal | fr | 9 | 3 | 3 | 1 | 6 | 3 | 3 | True |

Cross-lingual-only ids (reachable by a non-record-language counter pass):

- **rent-default**: zh_mietgericht_MB170006-L
- **corporate-criminal-liability**: bge_BGE_146_IV_68, so_gerichte_BKBES.2026.74, so_gerichte_STBER.2011.32
- **business-judgment-rule**: zh_handelsgericht_HG120149
- **petty-theft-dismissal**: bge_BGE_121_III_467, bge_BGE_138_I_113, so_gerichte_ZZ.1990.7

## 3. Decision-language decomposition (matched known-counter rows)

- **rent-default** decision-language counts: `{"de": 2}`; cross-lingual matches: 1
- **corporate-criminal-liability** decision-language counts: `{"de": 3}`; cross-lingual matches: 0
- **business-judgment-rule** decision-language counts: `{"de": 1}`; cross-lingual matches: 0
- **petty-theft-dismissal** decision-language counts: `{"de": 2, "fr": 5}`; cross-lingual matches: 2

## 4. v68 ordered item (2) precondition gate

- Verdict: **NOT_YET_DISCRIMINATING**
- P1 rejection/incumbent leg landed: **True**
- P2 full flagship family regenerated: **False** (`{"offline/rent-default": {"deficit": 0, "frozen_members": 11, "multiset_superset": true, "post_repair": 21}, "server/served": {"deficit": 1, "frozen_members": 4, "multiset_superset": false, "post_repair": 3}}`)
- P3 packet-of-record non-vacuous: **False** (`VACUOUS_NO_COUNTER_CANDIDATES`)

When the gate is `NOT_YET_DISCRIMINATING`, the standing falsification, the
51-bundle content bench, the D2 profile, the bypass diagnosis and
`d2_path_scope_probe` are NOT re-run by this cycle.

## 5. Controls

- **C1_frozen_pins_match**: PASS — spec, rules, gate/frozen modules, fast-MVP helper and the 24-file cache manifest re-hash to their freeze pins
- **C2_non_vacuity**: PASS — there is at least one frozen known-counter id and at least one reached id across the trilingual union
- **C3_branch_set_algebra_and_planted_controls**: PASS — crosslingual_only == union - record_language_hits on every slug; the decision rule returns BRANCH for a planted branch and NO_BRANCH for a planted non-branch
- **C4_decision_language_labels_valid**: PASS — every matched known-counter row carries a row language in {fr,de,it}
- **C5_offline_cache_only**: PASS — every one of the 24 cells was served from the committed cache; no network call was made
- **C6_no_174k_benchmark**: PASS — No universal-174k, citation-heritage, HNSW or cross-lingual-alignment benchmark is run. Offline cache replay only.
- deterministic repeat identical: **True**

## 6. Claim ceiling

One relative, non-calibrated, retrieval-layer claim on the frozen 24-cell multilingual OpenCaseLaw cache: for each frozen question, whether the counter-intent pass issued in that question's record language reaches a strict subset of the known counter authorities reached by the union of the FR/DE/IT counter passes, and which reached authorities require a non-record-language pass. It is a measurement of the LANE-OWNED frozen counter-intent retrieval population, NOT of Product's shipped counter channel or counter-emission stage. It does not claim absolute retrieval quality, a frozen bar met, label soundness, serving readiness, jurist utility, map utility, or any live-network property (network_calls=0). The item-(2) precondition gate is reported beside it and only says whether the v68 conditional re-measure is executable on the current mount. Posture stays fail-closed: packet_admitted=false, human_gate_ready=false, machine_gate_ready=false, owner_decision_required=false.

## 7. What was not run

- the frozen 51-bundle content bench; the D2 letterhead profile; the bypass
  diagnosis; the standing item-(3) falsification; `d2_path_scope_probe`;
- any universal-174k benchmark; any live OpenCaseLaw/network call.

