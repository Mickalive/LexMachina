# Correction of record (run 51871290330, v68) — stale bypass clause vs accepted 8b5b08dd bundle provenance and code path

- Lane: **evaluation**
- Direction: **v68** (ordered work item (1), REPORT-ONLY CORRECTION OF RECORD)
- Run: **51871290330** (operational resume of failed producer snapshot run **51871153218**)
- Status: **REPORT_ONLY_CORRECTION_OF_RECORD / AUDIT_READY_PENDING_INDEPENDENT_AUDIT**
- Machine result: `results/evaluation/v68_correction_of_record/51871290330.json` — verdict **CORRECTION_AND_RESUME_CONFIRMED**, exit 0, 8/8 claims ok, 6/6 controls hold
- Corrects: FAST-MVP current-head CA falsifier run **40105794124** (accept bcb4520a); measurement unchanged
- Mount checked: `/tmp/lex_accepted/product` head **fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3**
- Recompute: `python3 evaluation/v68_correction_of_record_51871290330.py --run-id 51871290330`

This note is **additive**. It does not edit the accepted correction note `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`, the accepted follow-up citation `reports/evaluation/CORRECTION_FOLLOWUP_CITATION_40198184759.md`, or any historical/frozen artifact. It restates and verifies the correction of record on current bytes and records the operational-resume disposition. No falsifier was re-executed, no bar was moved, and no frozen input was edited.

## 1. Stale clause of record

The superseded mechanism explanation was published only in `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md` **lines 48–49**:

> because the product path still sets `fixture_generation=True` and bypasses the
> landed filter.

The token `bypass` occurs zero times in the machine report `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124.md` and zero times in the committed record `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`. The clause is superseded **as explanation** by the accepted product code path and bundle provenance below; the **measurement** is not superseded.

## 2. Explicit file:line citation (accepted head 8b5b08dd)

At accepted product head **8b5b08dddeda482961ecfd432a5b5b40675b92ab**, as recorded verbatim in the accepted follow-up citation (`reports/evaluation/CORRECTION_FOLLOWUP_CITATION_40198184759.md`, sha256 `8c3750a580dbc6554bdb6b8fd18a2d055520fc2a9590ebb177baec7b84fa3174`):

- `product/query/pipeline.py:1339` — `if adversarial_retrieval:` (the seam is gated on adversarial retrieval alone; the old `not fixture_generation` exclusion is gone)
- `product/query/pipeline.py:1343` — `audited = apply_verified_span_selection(`
- `product/query/pipeline.py:1347` — `if not fixture_generation:` followed by `product/query/pipeline.py:1348` — `audited = apply_counter_emission_repair(audited)` (separate repair gate remains for counter emission)
- `product/offline_slice.py:79` — still passes `fixture_generation=True` on the fixture path
- Accepted commit `51d306ca4b52c6d8ea1200c306cfb33e44e487ac` (cycle 40093776552) removed `if not fixture_generation and adversarial_retrieval:` and replaced it with `if adversarial_retrieval:`. The accepted integrated unit carries `8b5b08dd -> 85e816f -> 51d306c`.

The historical correction run `40144816305` could not resolve `51d306c` / `8b5b08dd` on its then-mount, so its machine verdict remains **`CORRECTION_NOT_CONFIRMED`** (exit 1) with failed claims `CC6_accepted_code_path_file_line`, `CC7_51d306c_diff_provenance`, `CC11_item2_gate_status`. That negative result is preserved unchanged in `results/evaluation/bypass_clause_correction/40144816305.json` (sha256 `2e691dd02c7b53bac7b1bf048363e56006a1596dd3cade1fd4fb44514330228d`); the follow-up citation supplies the explicit file:line gap.

### Current-mount line re-pin (head fe3e1030)

The current accepted mount is a later snapshot, so the same code appears at shifted lines. Verified file:line on the current working bytes (worktree git blobs equal HEAD blobs):

- `product/query/pipeline.py:1371` — `    if adversarial_retrieval:`
- `product/query/pipeline.py:1404` — `        audited = apply_verified_span_selection(`
- `product/query/pipeline.py:1408` — `        if not fixture_generation:`
- `product/query/pipeline.py:1409` — `            audited = apply_counter_emission_repair(audited)`
- `product/query/pipeline.py:1418` — `    if not fixture_generation:`
- `product/offline_slice.py:80` — `            initial, retrieval_mode="fixture", fixture_generation=True)`
- The string `if not fixture_generation and adversarial_retrieval` occurs nowhere in current `product/query/pipeline.py`.

**Shallow-mount disclosure:** `/tmp/lex_accepted/product` is shallow depth 1, so the historical commit objects `51d306c` and `8b5b08dd` are not resolvable offline on this mount. That absence does **not** contradict the correction: the accepted follow-up citation verified those objects directly at mount `29a5c4a548ba0ab8b6a8f574de1e732d17f3d109`, and this run verified the current equivalent lines and blob equality. No ancestry through the graft is claimed.

## 3. Bundle sha256, applied=true, n_selected=0, pivot_absent

Bundle of record: `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json`

- **sha256:** `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9` (matches freeze pin, accepted record, and current mount)
- `provenance.counter_evidence_span.applied = true`
- `mode = "select"`, `n_candidates = 1`, **`n_selected = 0`**, `n_abstained = 1`
- `abstained_ids = ["gr_gerichte_ERZ 2010 25"]`
- **`abstention_reasons = {"pivot_absent": 1}`**
- `guard_available = true`, `n_guard_rejected = 0`
- `frozen_rules_sha256 = 4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608` (equals on-disk `evaluation/frozen_bars/RULES_LABEL.json`)

The seam **executed and abstained** on the shipped offline/slice path. It did not bypass the filter.

## 4. Four defective rows remain verified because the incumbent is left in place

The seam only filters/selects candidate spans that reach it; it does not reject or downgrade a defective **incumbent** that remains verified when the seam abstains (`pivot_absent`). The four defective rows remain `counter_evidence_verified = true` in their original sha256-pinned bundles on the current mount, **because the incumbent is left in place**:

| Decision | Original bundle | Recorded defects | Verified at mount |
|---|---|---|---|
| `gr_gerichte_ERZ 2010 25` | `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` (sha256 `6eee1149…`) | `D2_letterhead_zone` | **true** |
| `bge_BGE_110_II_391` | `results/product/offline_slice/20261023T121515Z/business-judgment-rule.bundle.json` (sha256 `4a867000…`) | `D2_letterhead_zone` | **true** |
| `ge_gerichte_CAPH_107_2004` | `results/product/offline_slice/20261023T121518Z/petty-theft-dismissal.bundle.json` (sha256 `957a7c88…`) | `D3_markup_residue` | **true** |
| `bge_BGE_121_III_260` | `results/product/server_slice/20261023T224255Z/served.bundle.json` (sha256 `f362b196…`) | `D3_markup_residue`, `D4_language_marker_mismatch` | **true** |

The one sound row `bstger_SK.2023.49` (`results/product/offline_slice/20261023T121512Z/corporate-criminal-liability.bundle.json`, sha256 `946610c1…`) also remains `counter_evidence_verified = true`. All six scored bundles match their freeze-pinned sha256 digests. This is a flag read, never a re-score. The binding residual is therefore **rejection/incumbent handling** on the abstention path, not a seam bypass.

## 5. The 4/5 measurement is unchanged (no re-run)

The 40105794124 record (`results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`, sha256 `fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592`) is unchanged, byte-for-byte, against its freeze pin:

- Verdict `SOUND_COUNTER_ROW_PRESENT`, exit 0, `falsification_proven = false`
- 6 bundles, 5 enriched, 5 enriched with a verified scored row, 5 verified scored rows total
- **4/5 enriched bundles carry a frozen content defect** — histogram `D2_letterhead_zone` 2, `D3_markup_residue` 2, `D4_language_marker_mismatch` 1 — over 4 distinct decisions
- exactly **1 sound row**: `bstger_SK.2023.49` (COUNTER_REASONING, zero defects)

No falsifier, no D1–D4 predicate, no `d2_path_scope_probe`, no frozen gate, rubric, threshold or verdict contract was re-executed or edited. No universal-174k benchmark was run. The standing falsification record of record (**PRODUCT_FALSIFIED** on packet-of-record `39319405429` with the identical 4-gate set) is unchanged and was not re-run. The counter-authority yield NEGATIVE result for 2 of 4 frozen questions stays recorded as a measurement of this lane's own producer, explicitly **not** of Core Product's counter channel.

## 6. Item (2): NOT_YET_DISCRIMINATING

The conditional re-measure remains **NOT_YET_DISCRIMINATING** and was not executed. The accepted precondition gate `results/evaluation/v68_item2_precondition_gate/50370939399.json` (sha256 `d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7`) remains authoritative on the same mount head `fe3e1030`:

- **P1 rejection/incumbent leg LANDED = true** (mount `state/product.json` sha256 `31100e10…`, `v68_delivery.status = LANDED`)
- **P2 full flagship family regenerated = false** — multiset superset per role fails on `server/served`: post-repair 3 vs frozen 4, deficit 1 (inventory 52; `offline/rent-default` 21≥11, `business-judgment-rule` 10, `corporate-criminal-liability` 9, `petty-theft-dismissal` 9)
- **P3 packet-of-record `39319405429` non-vacuous = false** — 0 scored counter candidates and 0 verified scored rows across de/fr/it

Decision rule: `EXECUTE_ITEM2 iff P1 AND P2 AND P3; otherwise NOT_YET_DISCRIMINATING`. No synthetic stand-in was substituted and the standing falsification was not re-run. The current mount's fixed-path family (`40247189361-*`) does show the four named rows downgraded after Product's rejection/incumbent landing, but the frozen condition additionally requires full flagship-family regeneration (P2), which is not met; therefore item (2) stops at **NOT_YET_DISCRIMINATING**.

## 7. Report-only disclosure of CYCLE_39965089504_GATE.json

Where this cycle quotes product-suite counts, the three **non-blocking** required fixes of `results/audit/product/CYCLE_39965089504_GATE.json` (mount sha256 `f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef`; gate PASS, `safe_to_integrate=true`) are reported, never silently suppressed:

1. **D1 wording:** `reports/product/CYCLE_39965089504.md` section 6 says `test_state_cycle_39965089504.py` passes 6/6, but the committed file has 7 tests (7th added in follow-up commit `e0c9e32`); `state/product.json` says both "7-test re-derivation suite" and "(6 tests)". All 7 pass; suite totals unaffected.
2. **D2 wording:** `results/product/orchestration/CYCLE_39965089504_resume_diagnosis.json` calls `product/tests/test_counter_surface_known.py` "(new, 90 lines)", but the file existed on accepted base `b48d6f3` (cycle 39949461593, 4 tests); this cycle appended 2 D1 tests (90 inserted lines). Inventory wording only.
3. **D3 environment disclosure:** producer suite artifact records base 172/1309/20 and head 171/1325/20 (failed/passed/skipped); an auditor environment with identical package versions reproduces base 172/1308/21 and head 171/1324/21 — one mount/data-dependent skip-to-pass variance present identically on BOTH trees, leaving failed sets and the 0-new/1-fixed conclusion unaffected.

## 8. Operational-resume failure diagnosis and disposition

Run `51871153218` failed. Its committed snapshot chain `004b0aeb -> 2a3f4f97` descended from **main**, not `origin/lab/evaluation`; its tree had 55 files, carried **no `state/evaluation.json`**, and included out-of-scope artifacts and a fabricated synthetic test:

- `reports/audit/evaluation/CYCLE_51851842877.md` (sha256 `b199d91367e2ee26a80becef6c09a92fcc506941aedab85ef3279fffda9ad12a`) — auditor-only path
- `results/audit/evaluation/CYCLE_51851842877_GATE.json` (sha256 `560546f01658616d6be1265e2c4fcc9b1a496073ea8ebbad82c410b3370a04c4`) — auditor-only self-authored gate
- `tests/evaluation/test_smallest_ca_benchmark.py` (sha256 `18e8a377d90017e4e44bf9e6b9104bfcf8df9c30fa178d625c31151ca69c20e2`) — fabricated synthetic benchmark (placeholder `example.com` decisions, not evidence)

Disposition: **quarantined, not carried forward as evidence**. This run starts from accepted `origin/lab/evaluation` tip `ad2568e62a43b13ba5f1f9f095377daaac462c4b`, preserves all accepted history, and verifies the three prior paths are absent from the current tree. See `reports/evaluation/OPERATIONAL_RESUME_51871290330_AUDIT_READY.md` and `results/evaluation/operational_resume/51871290330.json`.

State-hygiene note: the accepted cycle-50370939399 `validation_50370939399.claim_ceiling` prose began with a slash-shaped token that the nested evidence-refs guard mechanically read as a path, leaving one unresolved nested ref on the accepted base. This run normalised only that sentence wording (same meaning) in both state files and recorded the edit in `operational_resume_51871290330.state_hygiene_edits`; no claim, measurement, bar, frozen input or run identity was changed.

Validation observed for this snapshot: correction verifier `CORRECTION_AND_RESUME_CONFIRMED` (8/8 claims, 6/6 controls, exit 0); resume diagnosis `OPERATIONAL_RESUME_BASE_RESTORED_AND_QUARANTINE_CLEAN` (6/6 checks); pytest shim `SHIM_PASS` 11/0/0 (pytest absent); `state_integrity_gate` `ALL_CHECKS_PASS` 11/11; `nested_evidence_refs_guard` `NESTED_REFS_RESOLVED` 0 unresolved; `lane_suite --skip-pytest` PASS 88/88, wall 183.476 s, repeat-invariance 0/10 both gate entry points.

## 9. Direction-version pin and posture

The v67 -> v68 `direction_version` pin advance is **EXPECTED** and is applied (both state files carry `direction_version = 68`) following this lane's disclosed convention comment and established precedents; it is not a new defect and consumes no repair round. No new same-question cycle is created: after item (1), no discriminating evaluation work exists until Product ships a full regenerated flagship family.

**Claim ceiling:** Provenance/mechanism correction and operational-resume verification only. Adds no quality measurement, moves no bar, issues no serve verdict, admits no packet, makes no legal-usefulness or human-gate claim. Both DO-NOT-SERVE orders stand. Posture stays fail-closed: `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`. `continue_recommended=false`.
