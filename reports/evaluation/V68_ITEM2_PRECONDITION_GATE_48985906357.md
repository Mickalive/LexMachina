# v68 item-(2) precondition gate — run 48985906357

- Lane: evaluation
- Direction version: 68
- Run: 48985906357 (GitHub Actions)
- Decision: **NOT_YET_DISCRIMINATING** (exit 0; all controls hold)
- Instrument: `evaluation/v68_item2_precondition_gate.py` (reused unchanged; module constants pointed at this run's freeze/hypothesis)
- Hypothesis (frozen before execution): `evaluation/V68_ITEM2_PRECONDITION_GATE_48985906357_HYPOTHESIS_V1.json` (sha256 `0bf111ea5bb9a3791744218b0454dafe5286270d968c87d554118bad394c2a8f`)
- Freeze: `evaluation/V68_ITEM2_PRECONDITION_GATE_48985906357_FREEZE_V1.json`
- Result: `results/evaluation/v68_item2_precondition_gate/48985906357.json`
- Product mount (read-only): `/tmp/lex_accepted/product` @ `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
- Accepted product pointer (both halves read): `CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (accept commit present; mount HEAD is a later producer commit, disclosed)

## Question (v68 ordered work item 2)

Execute the conditional re-measure ONLY IF Core Product lands the rejection/incumbent leg AND regenerates the full flagship family; otherwise record NOT_YET_DISCRIMINATING and stop, without a synthetic stand-in and without re-running the standing falsification.

## Measurement (committed artifact)

| Precondition | Result | Evidence |
|---|---:|---|
| P1 rejection/incumbent leg landed | **TRUE** | markers `_content_rejection_sweep`, `n_incumbent_downgraded`, `REJECTION/INCUMBENT`, `Content quality filter` present in `product/query/counter_evidence_span.py` (mount sha256 `82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce`); `state/product.json` `v68_delivery.status=LANDED` |
| P2 full flagship family regenerated (multiset superset per role) | **FALSE** | deficit: `server/served` has 3 post-repair content-filter bundles vs 4 frozen members (deficit 1). `offline/rent-default` 21 vs 11 (satisfied). Other roles present but not required by frozen family. |
| P3 packet-of-record 39319405429 non-vacuous | **FALSE** | `n_scored_counter_candidates_total=0`, `n_counter_evidence_verified_scored_total=0` across de/fr/it (3 bundles: 182/185/179 rows, all `none`/`cited`, no scored counter statuses). |

Decision rule (frozen): `EXECUTE_ITEM2 iff P1 AND P2 AND P3; otherwise NOT_YET_DISCRIMINATING`. => **NOT_YET_DISCRIMINATING**.

## Controls (all hold)

- C1 frozen family / mount-state / rules / instrument pins identical before and after execution: PASS
- C2 marker detector absent-text planted negative: PASS
- C3 multiset relation synthetic ({a:4}vs{a:3}=false deficit 1; {a:4}vs{a:5}=true; {a:1,b:1}vs{a:2}=false on b): PASS
- C4 empty packet yields 0 scored candidates: PASS
- C5 RULES_LABEL sha256 == `4457e971...`: PASS
- C6 no forbidden invocation (no falsifier/D1-D4 classifier/d2_path_scope_probe/174k import or call): PASS
- C7 language classifier on frozen FR/DE/IT texts: PASS
- C8 hypothesis/freeze pins match: PASS
- C9 mount head git-resolved: PASS

## What was NOT done (per v68 / integrity)

- Did NOT run the 51-bundle content bench, D2 profile, bypass diagnosis, d2_path_scope_probe, or the standing falsification.
- Did NOT rerun any universal-174k benchmark.
- Did NOT make network calls (`network_calls: 0`).
- Did NOT edit any frozen bar/rubric/threshold/predicate/tokeniser/stoplist/verdict contract.
- Did NOT issue a serve verdict, admit a packet, or make a human-gate claim.
- Did NOT substitute a synthetic stand-in.

## Relation to item (1)

Item (1) correction-of-record is already published: `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` (present in tree). This cycle does not re-derive it.

## Standing records (unchanged)

- PRODUCT_FALSIFIED on packet-of-record 39319405429 (identical 4-gate set) remains the benchmark of record; not superseded.
- Counter-authority yield negative (2/4 frozen questions, 0 candidate counter labels under frozen marker rule) remains a measurement of the frozen marker rule on THIS LANE'S OWN PRODUCER; NOT Product's counter channel.
- D2 STILL-DEFECTIVE; D3/D4 CONFIRMED-REPAIRED ON CLASS-ELIGIBLE ROWS ONLY.
- Both DO-NOT-SERVE orders remain in effect. Posture flags unchanged (all false).

## Recommendation

PIVOT_WITHIN_MISSION / no same-question discriminating work until Product ships. The blocking gaps are owned by Product: (a) regenerate the missing 4th `server/served` post-repair content-filter bundle so the frozen 15-member family is a multiset-superset (P2), and (b) produce a 3-language counter-authority-bearing population for packet-of-record (P3) — but P3 is a packet population property; per direction the packet is vacuous by design/history and the conditional re-measure is gated on P1+P2+P3. Director/product must decide the P3 path (accept family-only multilingual claim boundary, or commission a counter-bearing 3-lang population) as already noted in 48875118218. No further evaluation cycle should re-run this gate unless the mount head or post-repair inventory changes.

## Claim ceiling

One narrowly scoped decision only: v68 item-(2) is NOT executable now on the current accepted mount, because P2 and P3 fail. No quality measurement, no bar movement, no serve verdict, no packet admission, no jurist-utility or human-gate claim.
