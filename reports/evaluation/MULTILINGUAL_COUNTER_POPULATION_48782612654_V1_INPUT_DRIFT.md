# Multilingual counter-authority population audit — run 48782612654

- **Verdict:** `NOT_MEASURED_VACUOUS`
- **falsification_proven:** `False`
- **Controls:** FAILED (10/12)
- **Direction version:** 68
- **Network calls:** 0 (offline cache replay; reuses the accepted `39098571937` bytes)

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
- `C2_cache_reproduces_accepted_bytes`: FAIL
- `C3_population_non_vacuous`: PASS
- `C4_union_gate_liveness`: PASS
- `C5_per_language_helper_liveness`: PASS
- `C6_determinism`: PASS
- `C7_source_validity_reused`: PASS
- `C8_duplicate_rule_reused`: FAIL
- `C9_offline_only`: PASS
- `C10_pins_unchanged_after`: PASS
- `C11_counts_consistent`: PASS
- `C12_asymmetry_is_real`: PASS

## Provenance

- frozen spec: `187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`
- accepted record: `aaf2587ad192a828c56cb082a74a2d5e944fbb4b2afc58df0b1e6a0f9b75dd66`
- instrument: `f1fdb2a7d546ce0d8538d3ffd81c5992125d5ff37fbd404d3508f9ff0ff8e8f1`
- hypothesis: `7f9f11331fecf5a5f901627fbffba6d230a9f29b2d4de3ef93198b12c0af49f7`
- freeze record: `65b10c47cda81014f7d02980eecdd9d0dc6d1ab277699ee5d56fdd41e6554784`

offline read-only audit of gate shape and of per-language counter ground-truth coverage on the accepted 24-cell population; no absolute recall, answer/label soundness, jurist utility, serve readiness, frozen-bar edit or serve verdict; network_calls=0
