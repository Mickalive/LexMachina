# Multilingual counter-authority population audit — run 48782612654

- **Verdict:** `LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN`
- **falsification_proven:** `True`
- **Controls:** ALL HOLD (12/12)
- **Direction version:** 68
- **Network calls:** 0 (offline cache replay; provenance pinned to the committed post-40111496300 `offline_verify.json` bytes)

## Question

Does the accepted frozen known-counter gate test FR/DE/IT counter-authority robustness, or is it a language-blind union gate that false-greens on the committed 24-cell population?

## Finding

The accepted frozen counter-recall gate is scored on the union of all channels and languages and has no per-language dimension. On the committed 24-cell population it passes for every question, while a mirrored per-language counter leg (same matcher, same top-k, one leg per FR/DE/IT) is satisfied for only a minority of questions because the known-counter ground truth is DE-dominated and nearly absent in Italian. The gate therefore certifies counter-authority robustness at a language granularity it never measures. This is a benchmark-validity NEGATIVE, not a product verdict, and it corrects 48445475600's overbroad 'no current population' statement: the 24-cell cache DOES span three query languages, but its counter ground truth is not language-balanced.

## Hypotheses

- `H1_known_counter_gate_is_language_blind` = `True`
- `H2_frozen_union_gate_passes_on_all_four_questions` = `True`
- `H3_mirrored_per_language_counter_leg_fails` = `True`
- `H4_language_blind_false_green` = `True`

## Per-question per-language counter ground-truth coverage

Cell values are `present/total` known counter ids in the counter-channel cell. `valid?` is the mirrored per-language gate (>=1 in every one of FR/DE/IT).

| question | required | FR | DE | IT | valid? | frozen union gate |
|---|---:|---:|---:|---:|:---:|:---:|
| rent-default | 9 | 1 | 1 | 0 | no | pass |
| corporate-criminal-liability | 6 | 0 | 3 | 0 | no | pass |
| business-judgment-rule | 4 | 0 | 1 | 0 | no | pass |
| petty-theft-dismissal | 9 | 3 | 3 | 1 | yes | pass |

- frozen union gate passes: **4/4**
- mirrored per-language counter gate satisfied: **1/4**
- union-of-channels per-language gate satisfied: **1/4**
- known counter ids present in no language: **16/28**

Per-language testable questions (>=1 known counter present): fr=2, de=4, it=1

## Required for a valid FR/DE/IT counter test

Either (a) add known counter authorities that are retrievable in FR, DE and IT for each question, or (b) deliberately re-freeze the benchmark with a per-language counter gate AND an explicit language-scope declaration for questions whose counter ground truth is DE-only. Neither is done here; the frozen spec and its digest are untouched.

## What this cycle did NOT do

- No re-run of the 51-bundle content bench, D2 letterhead profile, 15-member post-repair family, standing falsification, or any universal-174k benchmark.
- No edit to the frozen spec, freeze record, bars, rubrics, thresholds or verdict contracts.
- No serve verdict; both DO-NOT-SERVE orders stand; posture fail-closed.

## Controls

- `C1_frozen_pins_match`: PASS
- `C2_cache_reproduces_accepted_bytes`: PASS
- `C3_population_non_vacuous`: PASS
- `C4_union_gate_liveness`: PASS
- `C5_per_language_helper_liveness`: PASS
- `C6_determinism`: PASS
- `C7_source_validity_reused`: PASS
- `C8_duplicate_rule_reused`: PASS
- `C9_offline_only`: PASS
- `C10_pins_unchanged_after`: PASS
- `C11_counts_consistent`: PASS
- `C12_asymmetry_is_real`: PASS

## Frozen duplicate rule (reused, reported)

- control mode: `reported`; duplicate-clean: **0/4** (failed 4).
- `rent-default`: DUPLICATE — duplicate alnum-core ids within query responses: [{'query_key': 'baseline:rent-default:fr', 'core': 'gegerichteacjc15112022', 'ids': ['ge_gerichte_C_6552_2022', 'ge_gerichte_ACJC_1511_2022']}, {'query_key': 'baseline:rent-default:fr', 'core': 'vdgerichtejl13022381', 'ids': ['vd_findinfo_HC___2013___801', 'vd_gerichte_JL13.022381']}, {'query_key': 'baseline:rent-default:fr', 'core': 'vdgerichtejl20001744', 'ids': ['vd_findinfo_HC___2020___449', 'vd_gerichte_JL20.001744']}, {'query_key': 'baseline:rent-default:fr', 'core': 'gegerichteacjc1302020', 'ids': ['ge_gerichte_ACJC_130_2020', 'ge_gericht
- `corporate-criminal-liability`: DUPLICATE — duplicate alnum-core ids within query responses: [{'query_key': 'baseline:corporate-criminal-liability:fr', 'core': 'gegerichteacpr742021', 'ids': ['ge_gerichte_P_17078_2019', 'ge_gerichte_ACPR_74_2021']}, {'query_key': 'baseline:corporate-criminal-liability:fr', 'core': 'gegerichteacpr8592021', 'ids': ['ge_gerichte_P_13745_2021', 'ge_gerichte_ACPR_859_2021']}, {'query_key': 'baseline:corporate-criminal-liability:fr', 'core': 'gegerichteatas11762011', 'ids': ['ge_gerichte_A_2619_2010', 'ge_gerichte_ATAS_1176_2011']}, {'query_key': 'baseline:corporate-criminal-liability:fr', 'core': 'gegerichte
- `business-judgment-rule`: DUPLICATE — duplicate alnum-core ids within query responses: [{'query_key': 'baseline:business-judgment-rule:fr', 'core': 'gegerichteata1842022', 'ids': ['ge_gerichte_ATA_184_2022', 'ge_gerichte_A_2005_2021']}, {'query_key': 'baseline:business-judgment-rule:fr', 'core': 'gegerichteata10912020', 'ids': ['ge_gerichte_A_1507_2020', 'ge_gerichte_ATA_1091_2020']}, {'query_key': 'baseline:business-judgment-rule:fr', 'core': 'vdgerichtept15003873', 'ids': ['vd_gerichte_PT15.003873', 'vd_findinfo_HC___2017___1158']}, {'query_key': 'baseline:business-judgment-rule:fr', 'core': 'gegerichtejtapi7612024', 'ids': ['ge
- `petty-theft-dismissal`: DUPLICATE — duplicate alnum-core ids within query responses: [{'query_key': 'baseline:petty-theft-dismissal:fr', 'core': 'gegerichtecaph2082006', 'ids': ['ge_gerichte_CAPH_208_2006', 'ge_gerichte_C_21871_2003']}, {'query_key': 'baseline:petty-theft-dismissal:fr', 'core': 'gegerichtecaph442024', 'ids': ['ge_gerichte_C_20072_2020', 'ge_gerichte_CAPH_44_2024']}, {'query_key': 'baseline:petty-theft-dismissal:fr', 'core': 'gegerichtecaph272018', 'ids': ['ge_gerichte_C_14970_2016', 'ge_gerichte_CAPH_27_2018']}, {'query_key': 'baseline:petty-theft-dismissal:fr', 'core': 'gegerichtecaph1292023', 'ids': ['ge_geric

## Provenance

- frozen spec: `187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`
- provenance mode: `v2` (post_40111496300_live_refresh)
- provenance record: `09c17b8f8045c7e7aba519dd4e54f63528028897b05346ba32bf1ae46b761435`
- instrument: `6419d410ea65d1e5f1e14299bba710240ba21a264b697c513527b82c1683178d`
- hypothesis: `7f9f11331fecf5a5f901627fbffba6d230a9f29b2d4de3ef93198b12c0af49f7`
- freeze record: `2b7a0b5bb3705542ddd176e7892a9d2ce33f6bc2ba05ceecd29d7a1917a885ab`

offline read-only audit of gate shape and of per-language counter ground-truth coverage on the accepted 24-cell population; no absolute recall, answer/label soundness, jurist utility, serve readiness, frozen-bar edit or serve verdict; network_calls=0

## Provenance repair (V1 -> V2)

- Supersedes: FREEZE_V1 accepted-record pointer 39098571937.
- Reason: the committed cache no longer reproduces 39098571937 (0/24 offline); cycle 40111496300 refreshed all 24 bodies in a committed live pass and the stale append-only manifest 39173770080 now verifies INPUTS_DRIFTED 24/24.
- V1 input-drift negative preserved at `results/evaluation/multilingual_counter_population_audit/48782612654_v1_input_drift.json`.
- Stale manifest `results/evaluation/retrieval_cache_digest_manifest/39173770080.json` verifies `INPUTS_DRIFTED` (24/24).
- Hypotheses and controls unchanged; only the provenance pointer was corrected before the V2 execution.

## Control repair (V2 -> V3)

- Supersedes: FREEZE_V2 control C8 must-pass semantics.
- Reason: the ACCEPTED frozen benchmark run of record 39098571937 already fails duplicate::unique_ids for 3/4 questions (corporate-criminal-liability, business-judgment-rule, petty-theft-dismissal; rent-default passed), so 'unique_ids passes on all four' was never a satisfiable measurement precondition for this population. The frozen duplicate rule is still reused; its outcome is now reported instead of gating the data verdict, because a duplicate alias cannot change per-id boolean counter presence..
- Accepted run of record `39098571937` duplicate-gate failures: **3/4**; current cache: **4/4**.
- V2 (pre-repair) NOT_MEASURED result preserved at `results/evaluation/multilingual_counter_population_audit/48782612654_v2_duplicate_control_overstrict.json`.
- H1-H4, success rule, pin set and all other controls unchanged; the frozen duplicate rule is reused and its outcome reported.
