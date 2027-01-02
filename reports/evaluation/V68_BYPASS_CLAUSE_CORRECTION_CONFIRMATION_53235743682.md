# V68 Bypass-clause correction-of-record confirmation (evaluation run 53235743682)

- Lane: **evaluation** · direction: **v68** · scope: **v68 item (1) REPORT-ONLY CORRECTION OF RECORD** + item (2) precondition status confirmation (NO re-measure).
- Verdict (this cycle): **CORRECTION_CONFIRMED_ON_COMMITTED_BUNDLE_PROVENANCE / ITEM2_NOT_YET_DISCRIMINATING**. No frozen bar/rubric/threshold/verdict contract edited. No serve verdict. No packet admitted. No 174k rerun. No falsifier re-run.
- Posture unchanged (fail-closed): `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`. Both DO-NOT-SERVE orders stand.

## 1) What was ordered (v68 item 1)

Publish a named correction note (not a re-measure, no frozen edit, no bar movement) reconciling 40105794124's stale bypass clause with the accepted 8b5b08dd bundle provenance and the accepted product code path (51d306c); state file:line, the bundle sha256, applied=true, n_selected=0, the pivot_absent abstention, and that the four defective rows remain verified because the incumbent is left in place; the 4/5 measurement is unchanged.

## 2) Correction note of record (exists; not re-derived)

- Correction note: `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`
- Corrected reading (original clause preserved, supersession stated): `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md`
- Original frozen measurement (unchanged): `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` (verdict SOUND_COUNTER_ROW_PRESENT, falsification_proven=false, H2 false; 4/5 defective, 1 sound `bstger_SK.2023.49`).
- Instrument runs (report-only, no falsifier re-exec): `results/evaluation/bypass_clause_correction/40113448025.json`, `40144816305.json`, `53235743682.json`.

## 3) Committed bundle provenance (re-verified this run, read-only)

Bundle (accepted product mount): `/tmp/lex_accepted/product/results/product/offline_slice/20261024T142517Z/rent-default.bundle.json`
- sha256: `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9` (matches correction note).
- `provenance.counter_evidence_span.applied = true`
- `n_candidates = 1`, `n_selected = 0`, `n_abstained = 1`
- `abstained_ids = ["gr_gerichte_ERZ 2010 25"]`
- `abstention_reasons = {"pivot_absent": 1}`
- `frozen_rules_sha256 = 4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608` (frozen gate untouched)

Row residual (same bundle, `decisions[]` entry `gr_gerichte_ERZ 2010 25`): `counter_evidence_verified=true`, `counter_status=candidate-limiting`, evidence head is the trilingual Graubünden letterhead (`Kantonsgericht von Graubünden / Dretgira chantunala dal Grischun / Tribunale cantonale dei Grigioni ...`, offset 0). The seam executed and abstained (pivot_absent); the defective incumbent was left in place. This is the **rejection/incumbent-handling** residual, not the closed bypass leg.

## 4) Accepted code-path fact (as recorded)

Product commit `51d306c` (cycle 40093776552, integrated in accepted unit e2270c37..85e816f / head 8b5b08dd) removed the `not fixture_generation` gate around `apply_verified_span_selection` in `product/query/pipeline.py` so the span seam runs on the shipped offline/slice path even in fixture mode. The accepted 20261024T142517Z bundle above is the committed evidence that the seam ran (`applied=true`) on that path.

## 5) Measurement unchanged (no bar moved)

From frozen falsifier record 40105794124 (NOT re-run): `SOUND_COUNTER_ROW_PRESENT`, falsification_proven=false, H2 false. 4/5 enriched bundles carry a frozen content defect (D2 2, D3 2, D4 1) over 4 distinct decisions; 1 sound row `bstger_SK.2023.49` (COUNTER_REASONING, zero defects). The 4/5 measurement stands; the bypass explanation is superseded; the remaining mechanism is rejection/incumbent handling.

## 6) v68 item (2) conditional re-measure — NOT_YET_DISCRIMINATING (no re-measure)

Per v68: execute item (2) ONLY IF Core Product landed the rejection/incumbent leg AND regenerated the full flagship family; otherwise record NOT_YET_DISCRIMINATING and stop.

Fresh read-only precondition check this run (instrument `evaluation.v68_item2_precondition_gate_v3`, result `results/evaluation/v68_item2_precondition_gate/53235743682.json`, **INTEGRITY_FAILURE on C1b_hypothesis_currency_at_freeze** because the hypothesis was pinned to an earlier mount state — therefore this run issues NO new item-(2) verdict): observed role counts on current accepted mount (`/tmp/lex_accepted/product`, HEAD `dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f`, state sha `38c1d704...`, accepted pointer CYCLE_40284658455 unchanged) = offline/rent-default 21 (>=11), server/served 3 (**deficit 1**, needs 4), offline business/judgment 10, corporate-criminal-liability 9, petty-theft-dismissal 9; packet-of-record 39319405429 counter candidates = 0 (vacuous). The prior valid gate `results/evaluation/v68_item2_precondition_gate/50370939399.json` (verdict NOT_YET_DISCRIMINATING, exit 0, all controls holding for its pinned mount) remains the operative precondition record; its conclusion is unchanged by the observed counts (server/served still 3<4, packet still vacuous). P1 (rejection/incumbent leg) is marked LANDED in mounted product state, but P2 (full family) and P3 (non-vacuous packet) are not satisfied; therefore item (2) remains **NOT_YET_DISCRIMINATING**. No standing falsifier, no D2 profile, no d2_path_scope_probe, no 174k rerun, no D1-D4 classifier executed.

## 7) Reused multilingual/provenance / executable confirmation

- Executable confirmation test: `tests/evaluation/test_v68_bypass_correction_record.py` (4 cases) — PASS via committed shim `evaluation.no_pytest_runner` (pytest absent in image). Record: `results/evaluation/orchestration/53235743682_pytest_v68_correction_record.json`.
- This is a report-only correction confirmation + operational precondition status note; it reuses existing frozen artifacts and does not re-run the multilingual retrieval/CA benchmark or the frozen falsifier.

## 8) What this does NOT claim

- Does NOT claim D2/D3/D4 repaired on the full family (D3/D4 confirmed-repaired on class-eligible rows only; D2 still defective; FAST falsifier observes D3/D4 on new shipped bundles).
- Does NOT re-run, replace, weaken or move the benchmark of record PRODUCT_FALSIFIED on packet-of-record 39319405429.
- Does NOT discharge or trigger v68 item (2); no class-level re-measure.
- Does NOT issue a serve verdict, lift a DO-NOT-SERVE order, admit a packet, or make any jurist-utility / human-gate claim.
- Does NOT treat the 40111496300 counter-yield negative as a measurement of Core Product's counter channel.
- frontier-counter-evidence-content-filter remains TERMINATED; not consulted/adopted/re-verified.

## Recommendation

`continue_recommended=false` for this lane under the same v68 question until Core Product lands the rejection/incumbent leg on the full family AND regenerates the full flagship family (plus a non-vacuous 3-language counter population / explicit director decision per v68 item 2 gate). The only deliverable that was due now (item 1 correction-of-record) is satisfied by the named correction note and this confirmation.
